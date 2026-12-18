import json
import uuid

import streamlit as st

import db
import backend


st.set_page_config(page_title="Project ECHO", page_icon="🪞", layout="wide")


def secret_value(name: str):
    try:
        return st.secrets.get(name)
    except Exception:
        return None


if "session_id" not in st.session_state:
    st.session_state.session_id = uuid.uuid4().hex

db.init_db()
st.title("PROJECT ECHO")
st.caption("Build your own approved personal digital twin")

page = st.sidebar.radio(
    "Navigation",
    ["Home Dashboard", "My Digital Twin", "Document Upload", "AI Chat Assistant",
     "Chat History", "Digital Twin Analysis"],
)

profile = db.get_profile() or {}

if page == "Home Dashboard":
    st.subheader("Welcome to ECHO")
    st.write("A personal knowledge assistant grounded in approved profile and document information.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Digital twin", profile.get("name") or "Not created")
    c2.metric("Documents", len(db.list_documents()))
    c3.metric("Conversations", len(db.get_chat_history()))
    st.info("Open My Digital Twin to create or update your approved information.")

elif page == "My Digital Twin":
    st.subheader("My Digital Twin")
    fields = {
        "name": "Full name",
        "education": "Education",
        "college": "College",
        "department": "Department",
        "skills": "Technical skills",
        "programming_languages": "Programming languages",
        "interests": "Interests",
        "projects": "Projects",
        "achievements": "Achievements",
        "work_experience": "Work experience",
        "career_goals": "Career goals",
    }
    with st.form("profile_form"):
        values = {}
        for key, label in fields.items():
            height = 100 if key in {"projects", "achievements", "work_experience"} else None
            kwargs = {"height": height} if height else {}
            values[key] = st.text_area(label, value=profile.get(key) or "", **kwargs)
        if st.form_submit_button("Save profile"):
            values["goals"] = values["career_goals"]
            if profile:
                db.update_profile(profile["id"], values)
                st.success("Profile updated.")
            else:
                db.insert_profile(values)
                st.success("Profile created.")
            st.rerun()
    saved = db.get_profile() or {}
    st.divider()
    st.subheader("Saved information")
    if saved:
        for key, label in fields.items():
            if saved.get(key):
                st.markdown(f"**{label}:** {saved[key]}")
    required = [key for key in fields if saved.get(key)]
    st.progress(len(required) / len(fields), text=f"Profile completion: {len(required)} of {len(fields)} fields")

elif page == "Document Upload":
    st.subheader("Document Upload")
    uploaded = st.file_uploader("Upload approved TXT, PDF or DOCX", type=["txt", "pdf", "docx"])
    if uploaded:
        if st.button("Process document"):
            try:
                result = backend.ingest_document(
                    uploaded.name,
                    uploaded.type or uploaded.name.rsplit(".", 1)[-1],
                    uploaded.getvalue(),
                )
                st.success(f"Stored {result['filename']} ({result['chunks']} chunks).")
            except Exception as exc:
                st.error(str(exc))
    documents = db.list_documents()
    if documents:
        st.subheader("Uploaded documents")
        for document in documents:
            c1, c2 = st.columns([4, 1])
            c1.write(f"{document['filename']} — {document['content_type']} — {document['uploaded_at']}")
            if c2.button("Delete", key=f"delete-doc-{document['id']}"):
                db.delete_document(document["id"])
                st.rerun()
    else:
        st.info("No documents uploaded.")

elif page == "AI Chat Assistant":
    st.subheader("AI Chat Assistant")
    question = st.text_input("Ask about your digital twin")
    col1, col2 = st.columns([1, 5])
    send = col1.button("Send")
    retry = col2.button("Retry")
    if (send or retry) and question.strip():
        with st.spinner("ECHO is answering..."):
            try:
                api_key = secret_value("GEMINI_API_KEY") or secret_value("GOOGLE_API_KEY")
                result = backend.answer_question(
                    question.strip(),
                    st.session_state.session_id,
                    api_key=api_key,
                    streamlit_secrets=st.secrets,
                )
                st.markdown("### Answer")
                st.write(result["answer"])
                st.markdown("### Supporting evidence")
                if result["evidence"]:
                    for item in result["evidence"]:
                        with st.expander(f"{item['type']} — {item['name']}"):
                            st.write(item["text"])
                else:
                    st.info("No supporting source was found.")
            except Exception as exc:
                st.error(f"Unable to answer: {exc}")
    elif (send or retry):
        st.error("Enter a question.")

elif page == "Chat History":
    st.subheader("Chat History")
    history = db.get_chat_history()
    if not history:
        st.info("No conversations saved.")
    else:
        for row in history:
            with st.expander(f"{row['created_at']} — {row['question'][:80]}"):
                st.markdown(f"**Question:** {row['question']}")
                st.markdown(f"**Answer:** {row['answer']}")
                st.markdown(f"**Sources:** {row['sources'] or 'None'}")
                st.caption(f"Session: {row['session_id']}")
    st.divider()
    if st.checkbox("Confirm clearing all chat history"):
        if st.button("Clear chat history"):
            db.delete_chat_history()
            st.success("Chat history cleared.")
            st.rerun()

elif page == "Digital Twin Analysis":
    st.subheader("Digital Twin Analysis")
    analysis_type = st.selectbox(
        "Analysis",
        ["skills_summary", "project_summary", "sensor_analysis"],
    )
    sensor_data = None
    if analysis_type == "sensor_analysis":
        temperature = st.number_input("Temperature", value=70.0)
        vibration = st.number_input("Vibration", value=5.0)
        pressure = st.number_input("Pressure", value=100.0)
        sensor_data = {"temperature": temperature, "vibration": vibration, "pressure": pressure}
    if st.button("Run analysis"):
        result = backend.analyze_digital_twin(profile, analysis_type, sensor_data)
        st.json(result)
