from app.schemas.state_schema import GraphState
from app.utils.sarvam_client import SarvamLLM
from app.tools.order_api import get_order_details, cancel_order
from app.tools.refund_api import initiate_refund
from langchain_core.messages import SystemMessage, HumanMessage
import logging

logger = logging.getLogger(__name__)

_tools = [get_order_details, cancel_order, initiate_refund]
_tool_map = {t.name: t for t in _tools}
_llm = SarvamLLM()
_llm_with_tools = _llm.bind_tools(_tools)

_SYSTEM = (
    "You are a customer support resolution agent. You have these tools:\n"
    "- get_order_details(order_id): returns order status, ETA, amount, AND any linked refund in one call. "
    "Use this first whenever a customer mentions an order ID — it tells you everything about the order and its refund.\n"
    "- cancel_order(order_id): cancels an order that is not yet shipped or delivered.\n"
    "- initiate_refund(order_id, reason): starts a refund for a delivered order.\n\n"
    "Rules:\n"
    "- ALWAYS call get_order_details with the EXACT order ID the customer provided — never modify or guess it.\n"
    "- Only call cancel_order or initiate_refund after you know the order status from get_order_details.\n"
    "- If no order ID is provided, ask the customer for it before calling any tool.\n"
    "- Never fabricate, assume, or reuse a previous order ID. Use only what the customer explicitly states."
)


def execute_resolution(state: GraphState) -> GraphState:
    user_message = state["messages"][-1].content
    messages = [SystemMessage(content=_SYSTEM)] + state["messages"]
    response = _llm_with_tools.invoke(messages)

    if hasattr(response, 'tool_calls') and response.tool_calls:
        tool_results = []
        for tool_call in response.tool_calls:
            tool_func = _tool_map.get(tool_call["name"])
            if tool_func is None:
                logger.warning("Unknown tool call: '%s'. Skipping.", tool_call["name"])
                continue
            tool_results.append(str(tool_func.invoke(tool_call["args"])))

        context = "\n".join(tool_results)
        final = _llm.invoke([
            SystemMessage(content="You are a concise customer support agent. Reply directly using the tool result. No sign-offs."),
            HumanMessage(content=f"User asked: {user_message}\nTool result: {context}")
        ])
        return {"context": context, "final_response": final.content}
    else:
        return {"context": response.content, "final_response": response.content}
