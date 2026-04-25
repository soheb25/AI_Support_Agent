from app.utils.sarvam_client import SarvamLLM
from langchain_core.messages import HumanMessage, AIMessage

def summarize_conversation(messages: list) -> str:
    """Summarizes the conversation history."""
    if not messages:
        return "No conversation history."
    
    history_str = ""
    for m in messages:
        role = "User" if isinstance(m, HumanMessage) else "Assistant"
        history_str += f"{role}: {m.content}\n"
    
    llm = SarvamLLM()
    prompt = f"""Summarize the following customer support conversation in one short sentence. 
Focus on the user's primary concern and the outcome.

Conversation:
{history_str}

Summary:"""
    
    response = llm.invoke(prompt)
    return response.content.strip()
