import os
from pathlib import Path
import requests
import streamlit as st
from dotenv import load_dotenv
from google import genai
from rag_pipeline import ingest_pdfs, retrieve_context

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

st.set_page_config(page_title="HR Policy & PDF Assistant", page_icon="📄")
st.title("📄 HR Policy & PDF Assistant")

SYSTEM_ROLE = (
    "You are a grounded HR Policy & Document Assistant. "
    "Answer ONLY using the provided PDF context chunks. "
    "If the answer is not in the context, say 'Not found in the uploaded PDFs.' "
    "Mention the source filename and page number in your answer."
)

with st.sidebar:
    st.header("Model Settings")
    provider = st.radio("Provider", ["Gemini", "Ollama (llama3.2)"])
    ollama_url = st.text_input("Ollama URL", value="http://localhost:11434")

    st.divider()
    st.header("Upload PDFs (2–5)")
    uploaded_pdfs = st.file_uploader(
        "Choose 2 to 5 PDF files",
        type=["pdf"],
        accept_multiple_files=True,
    )
    if st.button("Index PDFs", use_container_width=True):
        try:
            count = ingest_pdfs(uploaded_pdfs or [])
            st.success(f"Indexed {count} chunks into ChromaDB.")
        except Exception as exc:
            st.error(str(exc))

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            st.caption("Sources: " + " | ".join(msg["sources"]))

prompt = st.chat_input("Ask a question about your uploaded PDFs...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    matches = retrieve_context(prompt, n_results=4)
    context_block = "\n\n".join(m["text"] for m in matches) if matches else "No indexed PDF chunks found."
    sources = sorted({f"{m['source']} (Page {m['page']})" for m in matches})

    full_prompt = f"{SYSTEM_ROLE}\n\nContext:\n{context_block}\n\nQuestion: {prompt}"

    try:
        if provider == "Gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise RuntimeError("GEMINI_API_KEY not found in .env.")
            client = genai.Client(api_key=api_key)
            resp = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=full_prompt,
            )
            answer = resp.text or "No response returned."
        else:
            resp = requests.post(
                f"{ollama_url.rstrip('/')}/api/generate",
                json={"model": "llama3.2", "prompt": full_prompt, "stream": False},
                timeout=120,
            )
            resp.raise_for_status()
            answer = resp.json().get("response", "No response returned.")
    except Exception as exc:
        answer = f"Error: {exc}"

    with st.chat_message("assistant"):
        st.markdown(answer)
        if sources:
            st.caption("Sources: " + " | ".join(sources))

    st.session_state.messages.append(
        {"role": "assistant", "content": answer, "sources": sources}
    )