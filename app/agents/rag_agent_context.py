from app.db.vector_store import get_vector_store

def execute_rag_context_only(state: dict) -> dict:
    """Retrieves docs but does NOT generate final_response."""
    query = state["messages"][-1].content
    docs = get_vector_store().as_retriever(search_kwargs={"k": 2}).invoke(query)
    context = "\n\n".join([doc.page_content for doc in docs])
    return {"context": context}
