from dotenv import load_dotenv
load_dotenv()  # Must be called before any other import that reads env vars

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.utils.sarvam_client import SarvamLLM
from app.db.supabase import supabase
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.checkpoint.memory import MemorySaver
from app.graph.workflow import build_graph, build_context_graph, build_stream_graph
import traceback
import time
from app.utils.analytics import log_analytics
from app.utils.summarizer import summarize_conversation
import json
import os
import uuid

security = HTTPBearer(auto_error=False)

graph_app = None
stream_graph_app = None
# In-memory store: user_id -> list of debug trace dicts
_debug_store: Dict[str, List[Dict[str, Any]]] = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    global graph_app, stream_graph_app
    memory = MemorySaver()
    graph_app = build_graph(checkpointer=memory)
    stream_graph_app = build_stream_graph(checkpointer=memory)
    yield
    graph_app = None
    stream_graph_app = None

app = FastAPI(title="AI Customer Support Automation System", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the UI folder as static files
ui_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ui")
if os.path.exists(ui_dir):
    app.mount("/ui", StaticFiles(directory=ui_dir), name="ui")

class AuthRequest(BaseModel):
    email: str
    password: str

class ChatRequest(BaseModel):
    message: str
    user_id: Optional[str] = "guest"
    thread_id: Optional[str] = None

class CloseSessionRequest(BaseModel):
    thread_id: str


class ChatResponse(BaseModel):
    response: str
    intent: str
    confidence: Optional[float] = None
    ticket_id: Optional[str] = None
    thread_id: Optional[str] = None
    node_executed: str
    duration_ms: int
    error: Optional[str] = None

class DebugEntry(BaseModel):
    timestamp: str
    user_message: str
    intent: Optional[str]
    confidence: Optional[float]
    node_executed: str
    response: str
    ticket_id: Optional[str]
    duration_ms: int
    error: Optional[str]

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        res = supabase.auth.get_user(credentials.credentials)
        if not res.user:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        return res.user
    except Exception as e:
        # Catch expired token or invalid signature errors from Supabase
        raise HTTPException(status_code=401, detail=f"Authentication failed: {str(e)}")

@app.post("/auth/signup")
def signup(req: AuthRequest):
    try:
        res = supabase.auth.sign_up({"email": req.email, "password": req.password})
        if not res.user:
            raise HTTPException(status_code=400, detail="Signup failed")
        return {"user_id": str(res.user.id), "email": res.user.email}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/auth/login")
def login(req: AuthRequest):
    try:
        res = supabase.auth.sign_in_with_password({"email": req.email, "password": req.password})
        if not res.user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        return {"access_token": res.session.access_token, "user_id": str(res.user.id)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

@app.get("/")
def read_root():
    # Redirect root to the UI
    ui_path = os.path.join(ui_dir, "index.html")
    if os.path.exists(ui_path):
        return FileResponse(ui_path)
    return {"message": "Welcome to the AI Customer Support System API"}

@app.get("/health")
def health_check():
    return {"status": "ok", "graph_ready": graph_app is not None}

@app.post("/chat/stream")
def chat_stream_endpoint(request: ChatRequest, user=Depends(get_current_user)):
    request.user_id = str(user.id)
    # Generate a unique thread_id if not provided (this is the "token")
    thread_id = request.thread_id or f"sess-{uuid.uuid4().hex[:12]}"
    
    if stream_graph_app is None:
        raise HTTPException(status_code=503, detail="Graph not initialized.")

    config = {"configurable": {"thread_id": thread_id}}
    initial_state = {
        "messages": [HumanMessage(content=request.message)],
        "user_id": request.user_id,
    }

    start = time.time()
    # Only runs intent + context gathering — no LLM generation yet
    result = stream_graph_app.invoke(initial_state, config)

    intent = result.get("intent") or "unknown"
    context = result.get("context") or "No additional context available."
    user_message = request.message
    node_map = {"resolution": "resolution_node", "faq": "rag_node", "escalation": "escalation_node"}
    node_executed = node_map.get(intent, "escalation_node")

    prompt = (
        f"You are a concise AI customer support agent. Reply directly to the user's message using ONLY the context below.\n"
        f"Do NOT fabricate, guess, or assume any order IDs, statuses, amounts, or dates not present in the context.\n"
        f"If the context contains an error or says 'not found', tell the user exactly that.\n"
        f"Do NOT use letter formatting, placeholders, or sign-offs. Just give a short, clear, helpful answer.\n\n"
        f"Tool Result Context:\n{context}\n\nUser Message:\n{user_message}\n\nResponse:"
    )

    def token_generator():
        full_response = ""
        try:
            for token in SarvamLLM().stream(prompt):
                full_response += token
                yield f"data: {token}\n\n"
        except Exception as e:
            yield f"data: [ERROR] {str(e)}\n\n"

        duration_ms = int((time.time() - start) * 1000)
        
        try:
            stream_graph_app.update_state(config, {"messages": [AIMessage(content=full_response)]})
        except Exception as e:
            print(f"Failed to update state: {e}")

        summary = "No summary generated"
        try:
            all_messages = result.get("messages", []) + [AIMessage(content=full_response)]
            summary = summarize_conversation(all_messages)
        except Exception as e:
            print(f"Summarization failed for thread {thread_id}: {e}")

        try:
            log_analytics(
                user_id=str(user.id),
                thread_id=thread_id,
                intent=intent,
                response_time=duration_ms,
                node=node_executed,
                summary=summary,
                is_escalated=(intent == "escalation"),
                success=True
            )
        except Exception as e:
            print(f"Analytics logging failed for thread {thread_id}: {e}")

        meta = json.dumps({
            "intent": intent,
            "confidence": result.get("confidence"),
            "node_executed": node_executed,
            "ticket_id": result.get("ticket_id"),
            "thread_id": thread_id,
            "duration_ms": duration_ms,
        })

        # Save debug trace after streaming completes
        entry = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "user_message": user_message,
            "intent": intent,
            "confidence": result.get("confidence"),
            "node_executed": node_executed,
            "response": full_response,
            "ticket_id": result.get("ticket_id"),
            "thread_id": thread_id,
            "duration_ms": duration_ms,
            "error": None,
        }
        _debug_store.setdefault(request.user_id, []).append(entry)

        yield f"data: [META]{meta}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        token_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest, user=Depends(get_current_user)):
    request.user_id = str(user.id)
    thread_id = request.thread_id or f"sess-{uuid.uuid4().hex[:12]}"

    if graph_app is None:
        raise HTTPException(status_code=503, detail="Graph not initialized. Server is starting up.")

    start = time.time()
    error_detail = None
    result = {}
    node_executed = "unknown"

    try:
        initial_state = {
            "messages": [HumanMessage(content=request.message)],
            "user_id": request.user_id
        }
        config = {"configurable": {"thread_id": thread_id}}
        result = graph_app.invoke(initial_state, config)
        
        final_response = result.get("final_response", "")
        if final_response:
            try:
                graph_app.update_state(config, {"messages": [AIMessage(content=final_response)]})
            except Exception as e:
                print(f"Failed to update state: {e}")

        intent = result.get("intent") or "unknown"
        # Map intent to the node that handled it
        node_map = {"resolution": "resolution_node", "faq": "rag_node", "escalation": "escalation_node"}
        node_executed = node_map.get(intent, "escalation_node")

    except Exception as e:
        error_detail = f"{type(e).__name__}: {str(e)}\n\n{traceback.format_exc()}"
        node_executed = "error"

    duration_ms = int((time.time() - start) * 1000)

    summary = "No summary generated"
    try:
        summary = summarize_conversation(result.get("messages", []))
    except Exception as e:
        print(f"Summarization failed for thread {thread_id}: {e}")
    
    try:
        log_analytics(
            user_id=str(user.id),
            thread_id=thread_id,
            intent=result.get("intent", "unknown"),
            response_time=duration_ms,
            node=node_executed,
            summary=summary,
            is_escalated=(result.get("intent") == "escalation"),
            success=not bool(error_detail)
        )
    except Exception as e:
        print(f"Analytics logging failed for thread {thread_id}: {e}")

    # Build debug trace entry
    entry = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "user_message": request.message,
        "intent": result.get("intent"),
        "confidence": result.get("confidence"),
        "node_executed": node_executed,
        "response": result.get("final_response", ""),
        "ticket_id": result.get("ticket_id"),
        "thread_id": thread_id,
        "duration_ms": duration_ms,
        "error": error_detail,
    }
    _debug_store.setdefault(request.user_id, []).append(entry)

    if error_detail:
        raise HTTPException(status_code=500, detail=error_detail)

    return ChatResponse(
        response=result.get("final_response", "Sorry, an error occurred."),
        intent=result.get("intent") or "unknown",
        confidence=result.get("confidence"),
        ticket_id=result.get("ticket_id"),
        thread_id=thread_id,
        node_executed=node_executed,
        duration_ms=duration_ms,
    )


@app.get("/debug/{user_id}", response_model=List[DebugEntry])
def get_debug_trace(user_id: str):
    """Returns the full debug trace for a given user session."""
    return _debug_store.get(user_id, [])

@app.delete("/debug/{user_id}")
def clear_debug_trace(user_id: str):
    """Clears the debug trace for a given user session."""
    _debug_store.pop(user_id, None)
    return {"status": "cleared"}
