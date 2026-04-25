import sys
sys.stdout.reconfigure(encoding='utf-8')
from dotenv import load_dotenv
load_dotenv()

# Check if SarvamModelIds does any coercion
from sarvamai import SarvamModelIds
import typing
args = typing.get_args(SarvamModelIds)
print("SarvamModelIds args:", args)

# Check the pydantic model for the request
from sarvamai import SarvamAI
import os
c = SarvamAI(api_subscription_key=os.environ['SARVAM_API_KEY'])

# Directly call raw_client to see what happens
from sarvamai.chat.raw_client import RawChatClient
import inspect
src = inspect.getsource(RawChatClient.completions)
# Find the json= block
start = src.find('"model"')
print("model line:", src[start:start+100])
