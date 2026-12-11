"""Plain date logic: check the appointment, count days left, pick a reminder date,
and make a calendar file. No AI here. `today` is passed in so tests always give the same answer."""

from datetime import date, datetime, timedelta

from .models import Appointment


def parse_date(text: str) -> date:
    return datetime.strptime(text.strip(), "%Y-%m-%d").date()


def check_appointment(appt: Appointment, today: date) -> list[str]:
    """Return a list of problems. An empty list means we can plan."""
    problems = []
    try:
        day = parse_date(appt.date)
        if day < today:
            problems.append(f"The date {appt.date} is in the past")
    except ValueError:
        problems.append(f"'{appt.date}' is not a real date in YYYY-MM-DD form")

    if appt.time:
        try:
            datetime.strptime(appt.time.strip(), "%H:%M")
        except ValueError:
            problems.append(f"'{appt.time}' is not a time in HH:MM form")
    return problems


def make_plan(appt: Appointment, today: date) -> dict:
    """Days left, when to be reminded, and the checklist."""
    day = parse_date(appt.date)
    days_left = (day - today).days
    reminder = max(day - timedelta(days=1), today)  # the day before, but never in the past

    warnings = []
    if not appt.documents:
        warnings.append("No documents were found. Check the original letter carefully.")
    if not appt.location:
        warnings.append("No location was found.")

    return {
        "days_left": days_left,
        "reminder_date": reminder.isoformat(),
        "checklist": list(appt.documents),
        "warnings": warnings,
    }


def to_ics(appt: Appointment) -> str:
    """A calendar file (.ics) with a reminder 1 day before. Works in Google, Apple and Outlook calendars."""
    day = parse_date(appt.date)
    if appt.time:
        start = datetime.combine(day, datetime.strptime(appt.time, "%H:%M").time())
        when = f"DTSTART:{start:%Y%m%dT%H%M%S}\nDTEND:{start + timedelta(hours=1):%Y%m%dT%H%M%S}"
    else:
        when = f"DTSTART;VALUE=DATE:{day:%Y%m%d}\nDTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}"

    bring = "\\n".join(f"- {item}" for item in appt.documents) or "Check the original letter"
    return "\n".join([
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//everyday-agents//what-to-bring//EN",
        "BEGIN:VEVENT",
        f"UID:{day:%Y%m%d}-{abs(hash(appt.title))}@everyday-agents",
        f"DTSTAMP:{datetime.now():%Y%m%dT%H%M%S}",
        when,
        f"SUMMARY:{appt.title}",
        f"LOCATION:{appt.location}",
        f"DESCRIPTION:Bring:\\n{bring}",
        "BEGIN:VALARM",
        "TRIGGER:-P1D",
        "ACTION:DISPLAY",
        f"DESCRIPTION:Tomorrow: {appt.title}. Pack your documents tonight.",
        "END:VALARM",
        "END:VEVENT",
        "END:VCALENDAR",
    ])
