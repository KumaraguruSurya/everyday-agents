"""A simple page to key in details. Run with:  streamlit run app.py"""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from appointment import graph as appointment_agent
from appointment.models import Appointment
from appointment.planner import check_appointment, make_plan, to_ics
from appointment.scan import image_to_text, load_image, redact
from common.llm import get_llm
from common.security import ai_unlocked, app_password
from unit_price import graph as price_agent
from unit_price.models import Offer
from unit_price.pricing import check_offers, compare, plain_summary

st.set_page_config(page_title="Everyday Agents", page_icon="🧭", layout="centered")
st.title("🧭 Everyday Agents")
st.caption("Small helpers for things we usually do the long way. The AI only reads messy text; "
           "the maths and checks are plain, tested code.")

llm = get_llm()
if llm is None:
    st.info("No AI key found, so 'Paste text' is off. Typing details in still works. "
            "To turn on the AI, add a free NVIDIA_API_KEY to a .env file (or to the app's Secrets when deployed).")

# Optional password so strangers with the link can't use up the AI key. Typing details in always works.
unlocked = True
if llm is not None and app_password():
    entered = st.sidebar.text_input("Password for the AI features", type="password")
    unlocked = ai_unlocked(entered, app_password())
    st.sidebar.caption("Unlocked ✅" if unlocked else "AI features are locked. Typing details in still works.")
ai_ready = llm is not None and unlocked

price_tab, bring_tab = st.tabs(["🛒 Unit Price Checker", "📋 What to Bring"])


def show_steps(steps: list[str]) -> None:
    with st.expander("What the agent did"):
        for step in steps:
            st.write("• " + step)


# ---------------------------------------------------------------- Unit price
with price_tab:
    st.subheader("Which pack is really cheapest?")
    mode = st.radio("How do you want to enter offers?", ["Type them in", "Paste text (uses AI)"],
                    horizontal=True, key="price_mode")

    if mode == "Type them in":
        st.write("**packs** = how many you get for the price (3 for '3 for $5', 2 for 'buy 1 get 1 free').")
        starter = pd.DataFrame([
            {"name": "Milo 1.5 kg tin", "size": 1.5, "unit": "kg", "packs": 1, "price": 18.95},
            {"name": "Milo 2 kg tin", "size": 2.0, "unit": "kg", "packs": 1, "price": 24.50},
            {"name": "Milo 1 kg, 2 for $25", "size": 1.0, "unit": "kg", "packs": 2, "price": 25.00},
        ])
        table = st.data_editor(
            starter, num_rows="dynamic", width="stretch",
            column_config={"unit": st.column_config.SelectboxColumn(options=["g", "kg", "ml", "l", "pcs"], required=True)},
        )
        if st.button("Compare", type="primary"):
            try:
                offers = [Offer(**row) for row in table.dropna().to_dict("records")]
            except Exception as error:
                st.error(f"Please check the table: {error}")
                offers = []
            if offers:
                problems = check_offers(offers)
                if problems:
                    for problem in problems:
                        st.error(problem)
                else:
                    results = compare(offers)
                    st.success(plain_summary(results))
                    st.dataframe(pd.DataFrame(results)[["rank", "name", "price", "unit_price", "label", "percent_dearer"]],
                                 hide_index=True, width="stretch")
    else:
        text = st.text_area("Paste the offers, any format",
                            "Milo 1.5kg $18.95\nMilo 2kg tin $24.50\nMilo 1kg, 2 for $25", height=120)
        if st.button("Read and compare", type="primary", disabled=not ai_ready):
            with st.spinner("Reading the offers..."):
                state = price_agent.run(text, llm)
            if "results" in state:
                st.success(state["summary"])
                st.dataframe(pd.DataFrame(state["results"])[["rank", "name", "price", "unit_price", "label", "percent_dearer"]],
                             hide_index=True, width="stretch")
                st.caption("Check the names and sizes match what you see in the shop.")
            else:
                st.warning(state["summary"])
            show_steps(state["steps"])

# ---------------------------------------------------------------- What to bring
with bring_tab:
    st.subheader("Never arrive without the right documents")
    mode = st.radio("How do you want to enter the appointment?",
                    ["Type it in", "Paste the letter (uses AI)", "Scan the letter (uses AI)"],
                    horizontal=True, key="bring_mode")
    today = date.today()
    appt = None

    if mode == "Type it in":
        with st.form("appointment_form"):
            title = st.text_input("What is it?", "Passport collection")
            day = st.date_input("Date", today + timedelta(days=7))
            time_text = st.text_input("Time (HH:MM, optional)", "09:30")
            location = st.text_input("Where?", "")
            documents = st.text_area("What to bring (one per line)", "NRIC\nOld passport\nCollection letter")
            if st.form_submit_button("Make my checklist", type="primary"):
                appt = Appointment(title=title, date=day.isoformat(), time=time_text.strip(), location=location,
                                   documents=[line.strip() for line in documents.splitlines() if line.strip()])
                problems = check_appointment(appt, today)
                for problem in problems:
                    st.error(problem)
                if problems:
                    appt = None
                else:
                    st.session_state["appt"] = appt
    else:
        if mode == "Paste the letter (uses AI)":
            letter = st.text_area("Paste the letter or email", height=200,
                                  placeholder="Dear Sir/Madam, your appointment is on ... Please bring ...")
        else:
            st.caption("🔒 The photo is read on this server and never saved. Only the text, with personal "
                       "details hidden, is sent to the AI.")
            photo = st.file_uploader("Take or choose a photo of the letter", type=["jpg", "jpeg", "png"])
            letter = ""
            if photo is not None:
                try:
                    with st.spinner("Reading the photo..."):
                        letter = image_to_text(load_image(photo.getvalue()))
                except ValueError as error:
                    st.error(str(error))
                if photo is not None and not letter:
                    st.warning("No text found. Try a clearer, flatter photo in good light.")

        if letter.strip():
            safe_text, hidden = redact(letter)
            if hidden:
                st.success("Hidden before sending to the AI: " + ", ".join(f"{n} {kind}" for kind, n in hidden.items()))
            with st.expander("See exactly what the AI will receive"):
                st.text(safe_text)

        if st.button("Read the letter", type="primary", disabled=not ai_ready or not letter.strip()):
            with st.spinner("Reading the letter..."):
                state = appointment_agent.run(letter, llm, today)
            show_steps(state["steps"])
            if "plan" in state:
                st.session_state["appt"] = state["appointment"]
            else:
                st.warning(state["message"])

    saved = st.session_state.get("appt")
    if saved:
        plan = make_plan(saved, today)
        st.markdown(f"### {saved.title}")
        st.write(f"📅 **{saved.date}** {saved.time}  ·  📍 {saved.location or 'location not given'}  ·  "
                 f"⏳ **{plan['days_left']} days left**  ·  🔔 reminder on {plan['reminder_date']}")
        for warning in plan["warnings"]:
            st.warning(warning)
        if saved.notes:
            st.info(saved.notes)
        st.write("**Tick each item as you pack it:**")
        for i, item in enumerate(plan["checklist"]):
            st.checkbox(item, key=f"item_{i}_{item}")
        st.download_button("📅 Add to my calendar (with a reminder the day before)", to_ics(saved),
                           file_name="appointment.ics", mime="text/calendar")
        st.caption("Always double-check this list against your original letter.")
