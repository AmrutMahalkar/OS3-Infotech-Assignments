import streamlit as st
from utils import get_emails, process_email

st.title("📄 Email Viewer")

emails, fetch_err = get_emails()
if fetch_err:
    st.error(fetch_err)
    st.stop()

if not emails:
    st.info("No emails loaded yet. Go to **Inbox** and click **Load Mock Inbox** first.")
    st.stop()

email_ids = [e["id"] for e in emails]
subject_map = {e["id"]: f"{e.get('subject') or '(No Subject)'} — {e.get('sender', '')}" for e in emails}

default_idx = 0
if st.session_state.get("selected_email") in email_ids:
    default_idx = email_ids.index(st.session_state["selected_email"])

chosen_id = st.selectbox(
    "Select an email to inspect",
    options=email_ids,
    index=default_idx,
    format_func=lambda eid: subject_map.get(eid, eid),
)
st.session_state["selected_email"] = chosen_id

email = next((e for e in emails if e["id"] == chosen_id), None)
if not email:
    st.error("Email not found.")
    st.stop()

st.markdown(f"## {email.get('subject') or '(No Subject)'}")
st.markdown(f"**From:** {email.get('sender', '')}  \n**To:** {email.get('recipient', '')}")

CATEGORY_COLORS = {
    "Important": "#d9534f",
    "Newsletter": "#5cb85c",
    "Spam": "#999999",
    "To-Do": "#0275d8",
    "Unknown": "#777777",
}

if email.get("category"):
    color = CATEGORY_COLORS.get(email["category"], "#444")
    st.markdown(
        f"<span style='background:{color}; padding:6px 12px; border-radius:6px; color:white;'>"
        f"{email['category']}</span>",
        unsafe_allow_html=True,
    )

st.markdown("---")
st.markdown("### 📧 Email Body")
st.write(email.get("body") or "")

st.markdown("---")
st.markdown("### 🧠 AI Processing")

if email.get("category") is not None:
    st.markdown(f"**Category:** {email.get('category')}")
    st.markdown("**Reason:**")
    reason = email.get("reason")
    if reason:
        if isinstance(reason, str) and reason.strip().startswith("{"):
            st.code(reason, language="json")
        else:
            st.write(reason)
    else:
        st.write("-")

    st.markdown("**Action items:**")
    action_items = email.get("action_items")
    if action_items:
        st.json(action_items)
    else:
        st.write("No action items extracted.")

btn_label = "🔄 Re-process Email" if email.get("category") is not None else "⚙ Process Email"
col_proc, col_agent = st.columns(2)
with col_proc:
    if st.button(btn_label, type="primary", use_container_width=True):
        with st.spinner("Running AI categorization and action-item extraction..."):
            result = process_email(chosen_id)
        if isinstance(result, dict) and "detail" in result:
            st.error(result["detail"])
        else:
            st.success("Email processed!")
            st.rerun()

with col_agent:
    if st.button("🤖 Ask AI Agent About This Email", use_container_width=True):
        st.session_state["agent_selected_email_id"] = chosen_id
        st.switch_page("pages/3_Agent_Assistant.py")


