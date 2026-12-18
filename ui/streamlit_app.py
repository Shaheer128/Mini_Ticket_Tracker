"""Streamlit UI for the Mini Ticket Tracker."""

import os
from datetime import datetime

from dotenv import load_dotenv
import httpx  # FastAPI ko HTTP requests bhejne ki library
import streamlit as st

load_dotenv()  # .env se API_URL load karo

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
STATUS_OPTIONS = ["open", "in_progress", "done"]  # ordered: open -> in_progress -> done


def format_time(iso_string: str) -> str:
    """Convert an ISO timestamp into a readable string like '18 Dec 2026, 10:30'."""
    # DB mein time ISO format mein hota hai ("2026-12-18T10:30:00+00:00"), isay insani format mein badalte hain.
    return datetime.fromisoformat(iso_string).strftime("%d %b %Y, %H:%M")


st.set_page_config(page_title="Mini Ticket Tracker", layout="centered")
st.title("Mini Ticket Tracker")

# ---------- 1. Nayi ticket banane ka form (POST /tickets) ----------
with st.form("create_ticket"):
    st.subheader("New Ticket")
    title = st.text_input("Title", placeholder="Add PATCH endpoint for ticket status")
    description = st.text_area("Description", placeholder="Optional context")
    priority = st.selectbox("Priority", options=["low", "medium", "high"], index=1)
    submitted = st.form_submit_button("Create Ticket")

    if submitted:
        try:
            resp = httpx.post(
                f"{API_URL}/tickets",
                json={"title": title, "description": description, "priority": priority},
                timeout=5.0,
            )
            if resp.status_code == 201:
                st.success("Ticket created.")
            else:
                st.error(f"Error ({resp.status_code}): {resp.text}")  # jaise empty title -> 422
        except httpx.HTTPError as exc:
            st.error(f"API request failed: {exc}")  # API band ho to yeh dikhega

# ---------- 2. Tickets ki list (GET /tickets) + filter ----------
st.subheader("All Tickets")
filter_status = st.selectbox("Filter by status", options=["all"] + STATUS_OPTIONS)
# "all" ho to koi filter nahi, warna ?status=... URL mein lag jata hai
params = {} if filter_status == "all" else {"status": filter_status}

try:
    list_resp = httpx.get(f"{API_URL}/tickets", params=params, timeout=5.0)
    list_resp.raise_for_status()
    tickets = list_resp.json()
except httpx.HTTPError as exc:
    st.warning(f"Could not load tickets from {API_URL}: {exc}")
    tickets = []

if not tickets:
    st.info("No tickets yet.")
else:
    for ticket in tickets:
        # Ticket ki basic info
        st.markdown(
            f"**#{ticket['id']} {ticket['title']}** | priority: `{ticket['priority']}` | status: `{ticket['status']}`"
        )
        if ticket["description"]:
            st.caption(ticket["description"])
        st.caption(f"Created: {format_time(ticket['created_at'])}")  # formatted timestamp

        # ---------- 3. Status update + Delete ----------
        col1, col2, col3 = st.columns([3, 1, 1])  # 3 columns: dropdown | Update | Delete

        with col1:
            # key UNIQUE honi chahiye, isliye ticket id key mein hai.
            # index = current status pehle se selected dikhaye.
            new_status = st.selectbox(
                "Status",
                options=STATUS_OPTIONS,
                index=STATUS_OPTIONS.index(ticket["status"]),
                key=f"status_{ticket['id']}",
                label_visibility="collapsed",
            )

        with col2:
            if st.button("Update", key=f"update_{ticket['id']}"):
                try:
                    r = httpx.patch(  # PATCH /tickets/{id}
                        f"{API_URL}/tickets/{ticket['id']}",
                        json={"status": new_status},
                        timeout=5.0,
                    )
                    if r.status_code == 200:
                        st.rerun()  # page reload, naya status foran dikhe
                    else:
                        st.error(f"Error ({r.status_code}): {r.text}")
                except httpx.HTTPError as exc:
                    st.error(f"API request failed: {exc}")

        with col3:
            if st.button("Delete", key=f"delete_{ticket['id']}"):
                try:
                    r = httpx.delete(f"{API_URL}/tickets/{ticket['id']}", timeout=5.0)
                    if r.status_code == 204:  # 204 = delete ho gaya, body khali
                        st.rerun()
                    else:
                        st.error(f"Error ({r.status_code}): {r.text}")
                except httpx.HTTPError as exc:
                    st.error(f"API request failed: {exc}")

        st.divider()  # tickets ke beech lakeer