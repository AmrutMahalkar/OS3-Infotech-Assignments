import streamlit as st
from utils import create_prompt, delete_prompt, get_prompt_templates, update_prompt

st.title("🧠 Prompt Brain")
st.markdown("View, edit, and create prompt templates stored in SQLite.")

prompts, fetch_err = get_prompt_templates()
if fetch_err:
    st.error(fetch_err)
    st.stop()

with st.expander("➕ Create New Prompt Template"):
    new_name = st.text_input("Prompt name", key="new_prompt_name")
    new_type = st.text_input("Prompt type (e.g., custom, follow_up)", key="new_prompt_type")
    new_body = st.text_area(
        "Template text (supports {email_body}, {user_query}, {tone})",
        height=160,
        key="new_prompt_body",
    )
    if st.button("Create Prompt", type="primary", key="create_prompt_btn"):
        if not new_name.strip() or not new_type.strip() or not new_body.strip():
            st.warning("Please fill in name, type, and template text.")
        else:
            with st.spinner("Saving new prompt..."):
                res = create_prompt(
                    {
                        "name": new_name.strip(),
                        "type": new_type.strip().lower(),
                        "template": new_body,
                    }
                )
            if isinstance(res, dict) and "detail" in res:
                st.error(res["detail"])
            else:
                st.success(f"Created prompt '{new_name.strip()}'!")
                st.rerun()

st.markdown("---")

if not prompts:
    st.info("No prompt templates found.")
    st.stop()

for p in prompts:
    with st.container(border=True):
        st.subheader(f"{p['name']} ({p['type']})")
        edited_template = st.text_area(
            f"Template for {p['name']}",
            value=p["template"],
            height=220,
            key=f"tpl_{p['id']}",
        )
        col_save, col_del = st.columns([3, 1])
        with col_save:
            if st.button(f"💾 Save {p['name']}", key=f"save_{p['id']}", use_container_width=True):
                with st.spinner("Updating prompt..."):
                    res = update_prompt(
                        p["id"],
                        {"name": p["name"], "type": p["type"], "template": edited_template},
                    )
                if isinstance(res, dict) and "detail" in res:
                    st.error(res["detail"])
                else:
                    st.success(f"Updated '{p['name']}'!")
        with col_del:
            if st.button("🗑 Delete", key=f"del_{p['id']}", use_container_width=True):
                with st.spinner("Deleting prompt..."):
                    res = delete_prompt(p["id"])
                if isinstance(res, dict) and "detail" in res:
                    st.error(res["detail"])
                else:
                    st.success("Deleted prompt.")
                    st.rerun()
