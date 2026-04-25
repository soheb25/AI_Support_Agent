from app.schemas.state_schema import GraphState
from app.utils.sarvam_client import SarvamLLM

def generate_response(state: GraphState) -> GraphState:
    llm = SarvamLLM()

    context = state.get("context") or "No additional context available."
    user_message = state["messages"][-1].content

    prompt = f"""You are a concise AI customer support agent. Reply directly to the user's message using the context below.
Do NOT use letter formatting, placeholders, or sign-offs. Just give a short, clear, helpful answer.

Context:
{context}

User Message:
{user_message}

Response:"""

    response = llm.invoke(prompt)
    return {"final_response": response.content}

def build_stream_prompt(state: GraphState) -> str:
    context = state.get("context") or "No additional context available."
    user_message = state["messages"][-1].content

    prompt = f"""You are a concise AI customer support agent. Reply directly to the user's message using the context below.
Do NOT use letter formatting, placeholders, or sign-offs. Just give a short, clear, helpful answer.

Context:
{context}

User Message:
{user_message}

Response:"""

    return prompt
