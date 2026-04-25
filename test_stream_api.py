import requests
import json

url = "http://127.0.0.1:8000/chat/stream"

payload = {
    "message": "Explain AI agents in one paragraph",
    "user_id": "test_user"
}

print("Streaming from API:\n")

with requests.post(url, json=payload, stream=True) as response:
    for chunk in response.iter_content(chunk_size=1):
        if chunk:
            print(chunk.decode("utf-8"), end="", flush=True)

print("\n\nDone")