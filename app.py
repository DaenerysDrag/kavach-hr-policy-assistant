"""
app.py - Streamlit chat UI for the Kavach HR Policy Assistant.

Run with:  streamlit run app.py

Flow:
  1. Login screen: user types an Employee ID.
     - Found in roster  -> personalised mode.
     - Not found        -> "unknown employee" mode (bot must ask for band
                           before answering band-dependent questions).
  2. Chat screen: sidebar shows the profile + "Switch employee" button.

All answering logic lives in assistant.py (no UI code there), so the
test runner exercises exactly the same pipeline as this app.
"""

import uuid

import streamlit as st

import logger
from assistant import handle_message
from roster import derived_facts, find_employee, load_roster

st.set_page_config(page_title="Kavach HR Policy Assistant", page_icon="🛡️")


@st.cache_data
def get_roster():
    """Load the roster once per server process (cached by Streamlit)."""
    return load_roster()


def start_session(employee_id: str):
    """Log a user in: look up the ID and reset the chat state."""
    roster = get_roster()
    st.session_state.employee_id = employee_id.strip().upper()
    st.session_state.employee = find_employee(roster, employee_id)  # dict or None
    st.session_state.session_id = uuid.uuid4().hex[:8]  # short id for the logs
    st.session_state.messages = []  # [{"role": "user"/"assistant", "content": str}]
    st.session_state.logged_in = True


def logout():
    """'Switch employee' button: clear everything and go back to login."""
    for key in ["logged_in", "employee_id", "employee", "session_id", "messages"]:
        st.session_state.pop(key, None)


# --------------------------------------------------------------------------
# Screen 1: login
# --------------------------------------------------------------------------
def show_login():
    st.title("🛡️ Kavach HR Policy Assistant")
    st.write("Ask about leave, attendance & WFH, travel, separation, POSH or wellbeing.")
    with st.form("login"):
        emp_id = st.text_input("Employee ID", placeholder="e.g. KV1001")
        submitted = st.form_submit_button("Start chat")
    if submitted and emp_id.strip():
        start_session(emp_id)
        st.rerun()
    st.caption("Prototype · fictional company and data · answers come only from "
               "the Kavach HR Policy Pack v3.2.")


# --------------------------------------------------------------------------
# Sidebar: who is logged in
# --------------------------------------------------------------------------
def show_sidebar():
    emp = st.session_state.employee
    with st.sidebar:
        st.subheader("Logged in as")
        if emp is None:
            st.warning(f"ID **{st.session_state.employee_id}** is not in the roster. "
                       "The assistant will ask for your band when it matters.")
        else:
            st.markdown(f"**{emp['name']}** · {emp['employee_id']}")
            st.markdown(
                f"- Band: **{emp['band']}** ({emp['grade']})\n"
                f"- Role type: **{emp['role_type']}**\n"
                f"- City: **{emp['city']}**\n"
                f"- Probation: **{emp['probation_status']}**\n"
                f"- HRBP: **{emp['hrbp_name']}**  \n  {emp['hrbp_email']}"
            )
        st.caption(f"Session: {st.session_state.session_id}")
        if st.button("Switch employee", use_container_width=True):
            logout()
            st.rerun()

        # ---- Demo / reviewer tools (a real deployment would put these behind
        # HRBP login; here they make the demo easy to follow) ----
        st.divider()
        st.caption("Demo tools")
        st.toggle("Show answer details", key="show_details",
                  help="Sections cited, topic, coverage and flag for each reply.")
        st.toggle("HRBP view: open flags", key="hrbp_view")
        with st.expander("Derived facts sent to the assistant"):
            for fact in derived_facts(emp):
                st.markdown(f"- {fact}")
        st.caption(f"Log: {logger.backend_name()}")


def show_hrbp_view():
    """List open flags grouped by HRBP (reads the open_flags log)."""
    st.title("HRBP view · open flags")
    flags = logger.read_open_flags()
    if not flags:
        st.info("No open flags yet.")
        return
    columns = ["timestamp_ist", "severity", "flag_type", "employee_id",
               "employee_name", "message", "status"]
    for hrbp in sorted({f["hrbp_name"] for f in flags}):
        mine = [f for f in flags if f["hrbp_name"] == hrbp]
        st.subheader(f"{hrbp} ({len(mine)})")
        st.dataframe([{c: f[c] for c in columns} for f in mine],
                     hide_index=True, use_container_width=True)


def details_line(meta: dict) -> str:
    """One-line summary of a bot reply, for the 'Show answer details' toggle."""
    sections = ", ".join(meta["policy_sections_cited"]) or "-"
    flag = meta["flag_type"]
    flag_text = f"{flag} ({meta['flag_severity']}, by {meta['detected_by']})" if flag != "none" else "none"
    return (f"sections: {sections} · topic: {meta['topic']} · covered: "
            f"{meta['covered']} · follow-up: {meta['needs_followup']} · flag: {flag_text}")


# --------------------------------------------------------------------------
# Screen 2: chat
# --------------------------------------------------------------------------
def show_chat():
    show_sidebar()
    if st.session_state.get("hrbp_view"):
        show_hrbp_view()
        return
    emp = st.session_state.employee
    name = emp["name"].split()[0] if emp else "there"
    st.title("🛡️ Kavach HR Policy Assistant")

    # Replay the conversation so far (Streamlit reruns the script on every input).
    if not st.session_state.messages:
        st.chat_message("assistant").write(
            f"Hi {name}! Ask me anything about Kavach HR policies.")
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            if msg.get("meta") and st.session_state.get("show_details"):
                st.caption(details_line(msg["meta"]))

    user_text = st.chat_input("Type your question…")
    if user_text:
        st.chat_message("user").write(user_text)

        # History = everything BEFORE this message (handle_message adds the new one).
        with st.spinner("Checking the policy…"):
            result = handle_message(emp, st.session_state.messages, user_text)
        reply = result["answer"]

        # Log the exchange (Google Sheets, or CSV fallback).
        logger.log_turn(st.session_state.session_id, st.session_state.employee_id,
                        emp, user_text, result)

        # "meta" is only used for the details toggle; llm.py reads role + content.
        st.session_state.messages.append({"role": "user", "content": user_text})
        st.session_state.messages.append({"role": "assistant", "content": reply,
                                          "meta": result})
        with st.chat_message("assistant"):
            st.write(reply)
            if st.session_state.get("show_details"):
                st.caption(details_line(result))


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------
if st.session_state.get("logged_in"):
    show_chat()
else:
    show_login()
