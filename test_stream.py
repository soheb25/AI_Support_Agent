from app.utils.sarvam_client import SarvamLLM
from dotenv import load_dotenv
load_dotenv()

llm = SarvamLLM()

print("Streaming output:\n")

for token in llm.stream("Explain AI agents in one paragraph"):
    print(token, end="", flush=True)

print("\n\nDone")