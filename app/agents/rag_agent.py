from app.db.vector_store import get_vector_store
from app.utils.sarvam_client import SarvamLLM
from langchain_core.messages import SystemMessage, HumanMessage

_llm = SarvamLLM()

def execute_rag(state: dict) -> dict:
    """Retrieves docs and generates the final response directly."""
    query = state["messages"][-1].content

    vector_store = get_vector_store()
    docs = vector_store.as_retriever(search_kwargs={"k": 2}).invoke(query)
    context = "\n\n".join([doc.page_content for doc in docs])

    result = _llm.invoke([
        SystemMessage(content=(
            "You are a helpful customer support assistant for an e-commerce store. "
            "Use the retrieved context to answer concisely. If unsure, suggest escalating.\n\n"
            f"Context:\n{context}"
        )),
        HumanMessage(content=query)
    ])

    return {"context": context, "final_response": result.content}
