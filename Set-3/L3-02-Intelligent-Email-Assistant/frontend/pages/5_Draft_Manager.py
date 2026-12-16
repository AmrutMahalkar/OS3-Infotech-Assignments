import streamlit as st
from utils import create_draft, delete_draft, get_drafts, update_draft

st.title("✉ Draft Manager")
st.markdown("Create, edit, save, and delete email drafts stored in SQLite.")

with st.expander("➕ Create New Draft"):
    new_subject = st.text_input("Subject", key="new_draft_subject")
    new_body = st.text_area("Body", height=180, key="new_draft_body")
    if st.button("Create Draft", type="primary", key="create_draft_btn"):
        if not new_subject.strip() and not new_body.strip():
            st.warning("Enter a subject or body before creating a draft.")
        else:
            with st.spinner("Saving draft..."):
                res = create_draft(
                    {
                        "email_id": None,
                        "subject": new_subject.strip() or "(No Subject)",
                        "body": new_body,
                        "draft_metadata": {"created_by": "user"},
                    }
                )
            if isinstance(res, dict) and "detail" in res:
                st.error(res["detail"])
            else:
                st.success("Draft created!")
                st.rerun()

st.markdown("---")

drafts, fetch_err = get_drafts()
if fetch_err:
    st.error(fetch_err)
    st.stop()

if not drafts:
    st.info("No drafts saved yet. Generate a reply in **Agent Assistant** or create one above.")
    st.stop()

for d in drafts:
    with st.container(border=True):
        st.caption(f"Draft ID: `{d['id']}`" + (f" • Reply to: `{d['email_id']}`" if d.get("email_id") else ""))
        edited_subject = st.text_input(
            "Subject",
            value=d.get("subject") or "",
            key=f"subj_{d['id']}",
        )
        edited_body = st.text_area(
            "Body",
            value=d.get("body") or "",
            height=200,
            key=f"body_{d['id']}",
        )
        col_save, col_del = st.columns([3, 1])
        with col_save:
            if st.button("💾 Save Changes", key=f"save_draft_{d['id']}", use_container_width=True):
                with st.spinner("Saving draft changes..."):
                    res = update_draft(
                        d["id"],
                        {"subject": edited_subject, "body": edited_body},
                    )
                if isinstance(res, dict) and "detail" in res:
                    st.error(res["detail"])
                else:
                    st.success("Draft saved!")
        with col_del:
            if st.button("🗑 Delete", key=f"del_draft_{d['id']}", use_container_width=True):
                with st.spinner("Deleting draft..."):
                    res = delete_draft(d["id"])
                if isinstance(res, dict) and "detail" in res:
                    st.error(res["detail"])
                else:
                    st.success("Draft deleted.")
                    st.rerun()
