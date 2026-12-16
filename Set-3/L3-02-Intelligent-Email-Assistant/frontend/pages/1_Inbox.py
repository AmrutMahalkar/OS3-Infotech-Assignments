from datetime import datetime

import streamlit as st
from utils import get_emails, load_mock_inbox, process_email

st.title("📥 Inbox")
st.markdown("Load mock emails, run AI categorization, and inspect individual messages.")

col_load, col_process = st.columns(2)
with col_load:
    if st.button("📩 Load Mock Inbox", use_container_width=True):
        with st.spinner("Loading mock inbox..."):
            ok, msg = load_mock_inbox()
        if ok:
            st.success(msg)
            st.rerun()
        else:
            st.error(msg)

emails, fetch_err = get_emails()
if fetch_err:
    st.error(fetch_err)
    st.stop()

if not emails:
    st.info("No emails in the database yet. Click **Load Mock Inbox** above to seed sample emails.")
    st.stop()

with col_process:
    if st.button("⚙ Process All Emails", type="primary", use_container_width=True):
        progress = st.progress(0)
        status = st.empty()
        total = len(emails)
        failures: list[str] = []

        for i, email in enumerate(emails):
            status.write(f"Processing ({i + 1}/{total}): {email['subject']}")
            res = process_email(email["id"])
            if isinstance(res, dict) and "detail" in res:
                failures.append(f"{email['subject']}: {res['detail']}")
            progress.progress((i + 1) / total)

        status.empty()
        if failures:
            st.error(f"Processing finished with {len(failures)} error(s). First error: {failures[0]}")
        else:
            st.success(f"Processed all {total} emails successfully!")
            st.rerun()

st.markdown("---")

filter_col, search_col = st.columns([1, 2])
with filter_col:
    category_filter = st.selectbox(
        "Filter by category",
        ["All", "Important", "To-Do", "Newsletter", "Spam", "Unprocessed", "Unknown"],
    )
with search_col:
    search_query = st.text_input("Search subject, sender, or body", placeholder="Type to filter...")

filtered_emails = []
for email in emails:
    cat = email.get("category") or "Unprocessed"
    if category_filter != "All" and cat.lower() != category_filter.lower():
        continue
    if search_query.strip():
        q = search_query.strip().lower()
        haystack = f"{email.get('subject', '')} {email.get('sender', '')} {email.get('body', '')}".lower()
        if q not in haystack:
            continue
    filtered_emails.append(email)

st.caption(f"Showing {len(filtered_emails)} of {len(emails)} email(s)")

CATEGORY_COLORS = {
    "Important": "#ff4d4d",
    "Newsletter": "#4CAF50",
    "Spam": "#9E9E9E",
    "To-Do": "#2196F3",
    "Unknown": "#BDBDBD",
}

for email in filtered_emails:
    with st.container(border=True):
        st.markdown(f"#### {email.get('subject') or '(No Subject)'}")
        st.markdown(f"**From:** {email.get('sender', '')}")

        ts = email.get("timestamp")
        if ts:
            try:
                dt = datetime.fromisoformat(str(ts))
                st.caption(dt.strftime("%b %d, %Y %I:%M %p"))
            except ValueError:
                st.caption(str(ts))

        body = email.get("body") or ""
        preview = body[:180] + ("..." if len(body) > 180 else "")
        st.write(preview)

        cat = email.get("category")
        color = CATEGORY_COLORS.get(cat, "#555") if cat else "#555"
        label = cat or "Not processed"
        st.markdown(
            f"<span style='background:{color}; padding:4px 10px; "
            f"border-radius:8px; color:white; font-size:0.85rem;'>{label}</span>",
            unsafe_allow_html=True,
        )

        st.write("")
        if st.button("View Details", key=f"view_{email['id']}", use_container_width=True):
            st.session_state["selected_email"] = email["id"]
            st.switch_page("pages/2_Email_Viewer.py")

