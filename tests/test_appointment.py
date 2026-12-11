from datetime import date

from appointment.graph import build_graph
from appointment.models import Appointment
from appointment.planner import check_appointment, make_plan, to_ics

TODAY = date(2026, 12, 11)

GOOD = Appointment(title="Passport collection", date="2026-12-18", time="09:30",
                   location="ICA Building", documents=["NRIC", "Old passport", "Collection letter"])


# ---------- checks ----------

def test_good_appointment_has_no_problems():
    assert check_appointment(GOOD, TODAY) == []


def test_past_date_is_a_problem():
    past = GOOD.model_copy(update={"date": "2026-12-01"})
    assert check_appointment(past, TODAY) == ["The date 2026-12-01 is in the past"]


def test_impossible_date_is_a_problem():
    wrong = GOOD.model_copy(update={"date": "2026-02-30"})
    assert "not a real date" in check_appointment(wrong, TODAY)[0]


def test_bad_time_is_a_problem():
    wrong = GOOD.model_copy(update={"time": "9.30am"})
    assert "not a time" in check_appointment(wrong, TODAY)[0]


def test_empty_time_is_allowed():
    no_time = GOOD.model_copy(update={"time": ""})
    assert check_appointment(no_time, TODAY) == []


# ---------- planning ----------

def test_plan_counts_days_and_reminds_the_day_before():
    plan = make_plan(GOOD, TODAY)
    assert plan["days_left"] == 7
    assert plan["reminder_date"] == "2026-12-17"
    assert plan["checklist"] == ["NRIC", "Old passport", "Collection letter"]
    assert plan["warnings"] == []


def test_reminder_is_never_in_the_past():
    today_appt = GOOD.model_copy(update={"date": "2026-12-11"})
    assert make_plan(today_appt, TODAY)["reminder_date"] == "2026-12-11"


def test_missing_documents_gives_a_warning():
    empty = GOOD.model_copy(update={"documents": []})
    assert "No documents were found" in make_plan(empty, TODAY)["warnings"][0]


def test_calendar_file_has_event_and_reminder():
    ics = to_ics(GOOD)
    assert "DTSTART:20261218T093000" in ics
    assert "TRIGGER:-P1D" in ics
    assert "- NRIC" in ics


def test_calendar_file_without_time_is_all_day():
    assert "DTSTART;VALUE=DATE:20261218" in to_ics(GOOD.model_copy(update={"time": ""}))


# ---------- the agent graph, with a fake AI ----------

def test_graph_happy_path():
    state = build_graph(reader=lambda text, problems: GOOD).invoke({"text": "letter", "today": TODAY})
    assert state["plan"]["days_left"] == 7
    assert state["attempts"] == 1


def test_graph_retries_after_a_wrong_year():
    calls = []

    def reader(text, problems):
        calls.append(problems)
        return GOOD.model_copy(update={"date": "2025-12-18"}) if len(calls) == 1 else GOOD

    state = build_graph(reader=reader).invoke({"text": "letter", "today": TODAY})
    assert state["attempts"] == 2
    assert "in the past" in calls[1][0]
    assert state["plan"]["reminder_date"] == "2026-12-17"


def test_graph_gives_up_after_max_attempts():
    bad = GOOD.model_copy(update={"date": "not a date"})
    state = build_graph(reader=lambda text, problems: bad).invoke({"text": "letter", "today": TODAY})
    assert "plan" not in state
    assert state["message"].startswith("Sorry")
