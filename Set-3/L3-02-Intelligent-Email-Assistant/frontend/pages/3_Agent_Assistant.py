import streamlit as st
from utils import agent_query, get_emails

st.title("🤖 AI Agent Assistant")

emails, fetch_err = get_emails()
if fetch_err:
    st.error(fetch_err)
    st.stop()

email_options = ["__inbox__"] + [e["id"] for e in emails]
label_map = {"__inbox__": "-- Entire Inbox --"}
for e in emails:
    label_map[e["id"]] = f"{e.get('subject') or '(No Subject)'} ({e.get('sender', '')})"

default_idx = 0
preselected = st.session_state.pop("agent_selected_email_id", None) or st.session_state.get("selected_email")
if preselected in email_options:
    default_idx = email_options.index(preselected)

email_id = st.selectbox(
    "Select scope",
    options=email_options,
    index=default_idx,
    format_func=lambda eid: label_map.get(eid, eid),
)

action = st.radio("Action", ["Summarize", "Tasks", "Draft Reply", "Custom"], horizontal=True)

if "last_action" not in st.session_state:
    st.session_state.last_action = action

if st.session_state.last_action != action:
    st.session_state["instr"] = ""
    st.session_state.pop("agent_result", None)
    st.session_state.last_action = action

default_instructions = {
    "Summarize": "Summarize the email in 2-3 clear sentences.",
    "Tasks": "Extract the key tasks from this email.",
    "Draft Reply": "Create a polite reply and include a clear subject.",
    "Custom": "",
}
if st.session_state.get("instr", "") == "":
    st.session_state["instr"] = default_instructions[action]

instr = st.text_area("Instruction", key="instr")

tone = "professional"
save_draft = False
if action in ("Draft Reply", "Custom"):
    col_tone, col_save = st.columns(2)
    with col_tone:
        tone = st.selectbox("Tone", ["professional", "friendly", "concise", "formal"])
    with col_save:
        if action == "Draft Reply":
            save_draft = st.checkbox("Auto-save reply to Draft Manager", value=True)

if st.button("▶ Run Agent", type="primary"):
    if not instr.strip():
        st.warning("Please enter an instruction for the AI agent.")
    else:
        mapped_type = action.lower().replace(" ", "")
        if mapped_type == "draftreply":
            mapped_type = "reply"
        payload = {
            "email_id": email_id,
            "prompt_type": mapped_type,
            "user_query": instr,
            "tone": tone,
            "save_draft": save_draft,
        }
        with st.spinner("Running AI Agent..."):
            result = agent_query(payload)
        st.session_state["agent_result"] = result

if "agent_result" in st.session_state:
    res = st.session_state["agent_result"]
    st.markdown("---")
    if "detail" in res:
        st.error(res["detail"])
    else:
        st.markdown("### Result")
        if action == "Summarize":
            st.write(res.get("result_text", ""))
        elif action == "Tasks":
            parsed = res.get("parsed_json")
            if isinstance(parsed, list) and parsed:
                for idx, item in enumerate(parsed):
                    label = item.get("task", str(item)) if isinstance(item, dict) else str(item)
                    st.checkbox(label, key=f"task_{idx}_{label[:30]}")
            else:
                st.write(res.get("result_text", ""))
        elif action == "Draft Reply":
            parsed = res.get("parsed_json")
            if isinstance(parsed, list) and parsed:
                parsed = parsed[0]

            if isinstance(parsed, dict):
                st.markdown(f"**Subject:** {parsed.get('subject', '(No subject)')}")
                st.write(parsed.get("body", "(No body)"))
                if res.get("draft_id"):
                    st.success(f"Draft saved (ID: {res.get('draft_id')}). Open **Draft Manager** to edit.")
            else:
                st.warning("Model returned non-JSON format. Showing raw output:")
                st.write(res.get("result_text", ""))
        else:
            st.write(res.get("result_text", ""))

