import re
import json

def _parse_tool_call(content: str) -> dict | None:
    """Extract a tool call JSON from the model response, trying last match first."""
    # Try to find the outermost JSON object
    match = re.search(r"(\{.*\})", content, re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group(1))
            if "tool" in parsed and "args" in parsed and isinstance(parsed["args"], dict):
                return parsed
        except (json.JSONDecodeError, ValueError):
            pass
    return None

content = '{"tool": "get_order_details", "args": {"order_id": "ORD-1"}}'
print(f"Parsed: {_parse_tool_call(content)}")
