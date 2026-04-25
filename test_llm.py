import sys
sys.stdout.reconfigure(encoding='utf-8')
from dotenv import load_dotenv
load_dotenv()
from app.utils.sarvam_client import SarvamLLM
llm = SarvamLLM()
print('model:', repr(llm.model))
print('response: ', end='', flush=True)
for chunk in llm.stream('talk about jewellery in detail'):
    print(chunk, end='', flush=True)
print()
