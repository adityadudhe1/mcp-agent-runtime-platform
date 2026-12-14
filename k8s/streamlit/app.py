import os
import uuid
import requests
import streamlit as st

AGENT_URL = os.getenv("AGENT_URL", "http://cluster.local")

st.set_page_config(page_title="AKS SRE Agent", page_icon="☸️", layout="wide")
st.title("☸️ AKS SRE Troubleshooting Agent")

if "session_id" not in st.session_state:
    st.session_state.session_id = f"sre-rca-{uuid.uuid4().hex[:6]}"
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Session Controls")
    user_id = st.text_input("User ID", value="aditya")
    st.caption(f"Session ID: `{st.session_state.session_id}`")
    if st.button("New Session"):
        st.session_state.session_id = f"sre-rca-{uuid.uuid4().hex[:6]}"
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.subheader("Quick Scenarios")
    presets = {
        "CrashLoopBackOff (demo)": "Investigate why crash-app is failing in namespace demo. Check pod status, container logs and Kubernetes events. Identify the root cause and recommend a fix.",
        "List Pods in demo": "List all pods and recent warning events in namespace demo."
    }
    for label, prompt_text in presets.items():
        if st.button(label, use_container_width=True):
            st.session_state.preset_prompt = prompt_text

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Ask about a pod, deployment, or namespace...")
if "preset_prompt" in st.session_state:
    prompt = st.session_state.pop("preset_prompt")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Investigating cluster via MCP..."):
            try:
                resp = requests.post(
                    AGENT_URL,
                    json={
                        "message": prompt,
                        "session_id": st.session_state.session_id,
                        "user_id": user_id,
                    },
                    timeout=120,
                )
                resp.raise_for_status()
                answer = resp.json().get("response", "No response returned.")
            except Exception as e:
                answer = f"**Error contacting SRE Agent:** `{e}`"
            st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
