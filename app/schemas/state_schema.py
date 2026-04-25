from typing import TypedDict, Annotated, List, Optional
from langchain_core.messages import BaseMessage
import operator

class GraphState(TypedDict):
    """
    Represents the state of our customer support graph.
    Only 'messages' and 'user_id' are required at graph start.
    All other fields are populated progressively by each node.
    """
    messages: Annotated[List[BaseMessage], operator.add]
    user_id: str
    intent: Optional[str]
    confidence: Optional[float]
    context: Optional[str]
    final_response: Optional[str]
    ticket_id: Optional[str]
