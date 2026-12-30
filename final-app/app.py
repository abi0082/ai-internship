import os
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

from rag_pipeline import retrieve_context
from tasks_tools import add_task, list_tasks, mark_task_done

# Load GEMINI_API_KEY from parent repo's .env (works locally & on cloud secrets)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

SYSTEM_ROLE = (
    "You are an HR Policy & Task Assistant. "
    "Use the provided HR policy context to answer policy questions accurately and cite the source PDF/page when available. "
    "If the user asks to add, list, or complete a task, call the appropriate tool (`add_task`, `list_tasks`, `mark_task_done`). "
    "Keep answers clear, concise, and helpful."
)

st.set_page_config(page_title="HR Policy & Task Assistant", page_icon="🤖")
st.title("🤖 HR Policy & Task Assistant")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Ask an HR policy question or manage your tasks...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        api_key = st.secrets.get("GEMINI_API_KEY") if hasattr(st, "secrets") else None
        api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY not found. Check your .env file or cloud secrets.")

        # Retrieve HR policy context from RAG
        matches = retrieve_context(prompt, n_results=4)
        context_block = (
            "\n\n".join(m["text"] for m in matches)
            if matches
            else "No indexed PDF chunks found."
        )
        sources = sorted({f"{m['source']} (Page {m['page']})" for m in matches}) if matches else []

        full_prompt = f"HR Policy Context:\n{context_block}\n\nUser Message: {prompt}"

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=full_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_ROLE,
                tools=[add_task, list_tasks, mark_task_done],
            ),
        )
        task_keywords = ("add task", "add a task", "list my tasks", "list tasks", "show tasks", "mark task", "task ")
        is_task_prompt = any(k in prompt.lower() for k in task_keywords)

        answer = response.text or "Action completed."
        if sources and not is_task_prompt:
            answer += "\n\n**Sources:** " + ", ".join(sources)

    except Exception as e:
        answer = f"⚠️ Error: {e}"

    st.session_state.messages.append({"role": "assistant", "content": answer})
    with st.chat_message("assistant"):
        st.markdown(answer)