import json
from app.utils.sarvam_client import SarvamLLM
from app.schemas.state_schema import GraphState

VALID_INTENTS = {"resolution", "faq", "escalation"}

def classify_intent(state: GraphState) -> GraphState:
    llm = SarvamLLM()

    last_message = state["messages"][-1].content

    prompt = f"""Analyze the user's message and return ONLY a JSON object with two keys:
- "intent": one of "resolution", "faq", or "escalation"
- "confidence": a float between 0.0 and 1.0

Rules:
- "resolution" → asking about order status, cancel order, refund status, or initiate refund, OR general greetings like "hi", "hello".
- "faq" → asking about policies, shipping times, business hours, or general questions
- "escalation" → requesting a human agent, expressing anger/frustration, or highly ambiguous non-greeting messages

Respond with ONLY valid JSON, no explanation.

User Message: '{last_message}'"""

    response = llm.invoke(prompt)
    raw = response.content.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        parsed = json.loads(raw)
        intent = parsed.get("intent", "escalation")
        confidence = float(parsed.get("confidence", 0.5))
        if intent not in VALID_INTENTS:
            intent = "escalation"
    except (json.JSONDecodeError, ValueError):
        intent = "escalation"
        confidence = 0.5

    return {"intent": intent, "confidence": confidence}
