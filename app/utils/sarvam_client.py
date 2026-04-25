import os
import json
import re
from sarvamai import SarvamAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage


# ------------------ CONFIG ------------------
_MODEL = "sarvam-m"

DEFAULT_SYSTEM_PROMPT = (
    "You are a fast-response assistant. "
    "Answer directly. No reasoning. No thinking steps. Keep it concise."
)

# ------------------ HELPERS ------------------
def _strip_thinking(text: str) -> str:
    """Remove <think>...</think> blocks."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def _to_sdk_messages(messages: list) -> list:
    # Separate system messages from the rest
    system_content = DEFAULT_SYSTEM_PROMPT
    non_system = []

    for m in messages:
        if isinstance(m, SystemMessage):
            system_content += "\n" + m.content
        elif isinstance(m, HumanMessage):
            non_system.append({"role": "user", "content": m.content})
        elif isinstance(m, AIMessage):
            non_system.append({"role": "assistant", "content": m.content})
        elif isinstance(m, str):
            non_system.append({"role": "user", "content": m})
        else:
            non_system.append({"role": "user", "content": str(m)})

    # Enforce strict alternation: drop leading assistant messages,
    # then merge consecutive same-role messages
    alternating = []
    for msg in non_system:
        if alternating and alternating[-1]["role"] == msg["role"]:
            alternating[-1]["content"] += "\n" + msg["content"]
        else:
            alternating.append(dict(msg))

    # Must start with a user message
    while alternating and alternating[0]["role"] != "user":
        alternating.pop(0)

    return [{"role": "system", "content": system_content}] + alternating


# ------------------ MAIN LLM ------------------
class SarvamLLM:
    """Sarvam wrapper (SDK-compatible, no extra_body)."""

    def __init__(self, model: str = _MODEL, temperature: float = 0.2):
        self.model = model
        self.temperature = temperature
        self._client = SarvamAI(
            api_subscription_key=os.environ["SARVAM_API_KEY"]
        )

    # -------- NORMAL CALL --------
    def invoke(self, input) -> AIMessage:
        if isinstance(input, str):
            messages = [{"role": "user", "content": input}]
        elif isinstance(input, list):
            messages = _to_sdk_messages(input)
        else:
            messages = [{"role": "user", "content": str(input)}]

        resp = self._client.chat.completions(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            reasoning_effort=None
        )

        content = resp.choices[0].message.content
        return AIMessage(content=_strip_thinking(content))

    # -------- STREAMING --------
    def stream(self, input):
        if isinstance(input, str):
            messages = [{"role": "user", "content": input}]
        elif isinstance(input, list):
            messages = _to_sdk_messages(input)
        else:
            messages = [{"role": "user", "content": str(input)}]

        stream = self._client.chat.completions(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            stream=True,
            reasoning_effort=None
        )

        full_content = ""

        for chunk in stream:
            if not chunk.choices:
                continue

            delta = chunk.choices[0].delta

            if hasattr(delta, "content") and delta.content:
                token = delta.content
                full_content += token
                yield token

        return AIMessage(content=_strip_thinking(full_content))

    def bind_tools(self, tools: list) -> "SarvamLLMWithTools":
        return SarvamLLMWithTools(self, tools)


# ------------------ TOOL SUPPORT (PROMPT-BASED) ------------------
def _build_tool_prompt(tools: list) -> str:
    lines = ["You have access to the following tools:"]
    for t in tools:
        schema = t.args_schema.model_json_schema() if hasattr(t, "args_schema") and t.args_schema else {}
        params = ", ".join(
            f"{k}: {v.get('type', 'string')}"
            for k, v in schema.get("properties", {}).items()
        )
        lines.append(f"- {t.name}({params}): {t.description}")

    lines += [
        "",
        "To call a tool respond with ONLY this JSON and nothing else:",
        '{"tool": "tool_name", "args": {"param": "value"}}',
        "Use the EXACT values from the user message. Do NOT use placeholders.",
        "If no tool is needed, reply normally in plain text.",
    ]
    return "\n".join(lines)


def _parse_tool_call(content: str) -> dict | None:
    """Extract a tool call JSON from the model response, trying last match first."""
    # Find the outermost JSON object using a greedy match from first { to last }
    match = re.search(r"(\{.*\})", content, re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group(1))
            if "tool" in parsed and "args" in parsed and isinstance(parsed["args"], dict):
                # Reject if any arg value is still a placeholder
                if any(str(v).startswith("<") for v in parsed["args"].values()):
                    return None
                return parsed
        except (json.JSONDecodeError, ValueError):
            pass
    return None


class SarvamLLMWithTools:
    def __init__(self, llm: SarvamLLM, tools: list):
        self._llm = llm
        self._tool_prompt = _build_tool_prompt(tools)

    def invoke(self, messages: list) -> AIMessage:
        sdk_messages = _to_sdk_messages(messages)

        # Inject tool instructions into the first system message
        sdk_messages[0]["content"] += "\n\n" + self._tool_prompt

        resp = self._llm._client.chat.completions(
            model=self._llm.model,
            messages=sdk_messages,
            temperature=self._llm.temperature,
            reasoning_effort=None
        )

        content = _strip_thinking(resp.choices[0].message.content or "")
        tool_call_data = _parse_tool_call(content)

        result = AIMessage(content="" if tool_call_data else content)
        result.tool_calls = (
            [{"name": tool_call_data["tool"], "args": tool_call_data["args"], "id": "prompt-tc-0"}]
            if tool_call_data else []
        )
        return result