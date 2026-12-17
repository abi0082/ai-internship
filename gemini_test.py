import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent"
headers = {
    "x-goog-api-key": api_key,
    "Content-Type": "application/json",
}
payload = {
    "contents": [
        {
            "parts": [
                {"text": "Say hello in one short sentence and confirm the API is working."}
            ]
        }
    ]
}

response = requests.post(url, headers=headers, json=payload, timeout=30)
print("Status code:", response.status_code)

data = response.json()
if response.status_code == 200:
    reply = data["candidates"][0]["content"]["parts"][0]["text"]
    print("Reply:", reply)
else:
    print("Error details:", data)