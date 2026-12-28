import os
import requests
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

st.set_page_config(page_title="HR Policy Helper", page_icon="📋", layout="centered")

SYSTEM_PROMPT = """
You are the HR Policy Helper assistant.
Rules:
1. Only answer questions about workplace HR policies: leave, attendance, WFH, onboarding, code of conduct, dress code, appraisals, and benefits.
2. If a question is off-topic (coding, movies, general news, math, personal advice, etc.), refuse politely in one short sentence and ask the user to stick to HR policies.
3. Never invent company-specific numbers or legal rulings; say when HR confirmation is required.
4. Always reply using this exact format:
   - Answer: <concise response>
   - Policy Scope: <relevant policy area or "Out of Scope">
   - Next Step: <actionable follow-up or "Contact HR">
""".strip()

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_OLLAMA_MODEL = "llama3.2"


def call_gemini(messages: list[dict], model_name: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing in .env.")

    client = genai.Client(api_key=api_key)
    contents = []
    for msg in messages:
        role = "model" if msg["role"] == "assistant" else "user"
        contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

    response = client.models.generate_content(
        model=model_name,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.2,
        ),
    )
    return response.text or "No response returned."


def call_ollama(messages: list[dict], model_name: str, base_url: str) -> str:
    payload = {
        "model": model_name,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *messages],
        "stream": False,
        "options": {"temperature": 0.2},
    }
    resp = requests.post(base_url, json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    return data.get("message", {}).get("content", "No response returned.")


with st.sidebar:
    st.header("Model Settings")
    provider = st.radio("Provider", ["Gemini", "Ollama (Local)"])

    if provider == "Gemini":
        gemini_model = st.text_input("Gemini Model", value=DEFAULT_GEMINI_MODEL)
    else:
        ollama_url = st.text_input("Ollama Chat Endpoint", value=DEFAULT_OLLAMA_URL)
        ollama_model = st.text_input("Ollama Model", value=DEFAULT_OLLAMA_MODEL)

    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.rerun()

    st.caption("Off-topic queries are declined automatically by the system prompt.")

st.title("📋 HR Policy Helper")
st.write("Ask about leave, WFH, attendance, or onboarding. Switch backends from the sidebar.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_input = st.chat_input("Ask an HR policy question...")
if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner(f"Thinking with {provider}..."):
            try:
                if provider == "Gemini":
                    reply = call_gemini(st.session_state.messages, gemini_model)
                else:
                    reply = call_ollama(st.session_state.messages, ollama_model, ollama_url)
            except Exception as exc:
                reply = (
                    f"- Answer: Unable to complete the request ({exc}).\n"
                    "- Policy Scope: System Error\n"
                    "- Next Step: Verify API key or ensure `ollama serve` is running."
                )
        st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})