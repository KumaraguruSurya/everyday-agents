"""The shape of one appointment. The AI must fill in exactly these fields."""

from pydantic import BaseModel, Field


class Appointment(BaseModel):
    title: str = Field(description="What the appointment is, e.g. 'Passport collection'")
    date: str = Field(description="Date as YYYY-MM-DD")
    time: str = Field("", description="Time as 24-hour HH:MM, or empty if not given")
    location: str = Field("", description="Where to go, or empty if not given")
    documents: list[str] = Field(default_factory=list, description="Every item the letter says to bring")
    notes: str = Field("", description="Other instructions, e.g. 'arrive 15 minutes early'")
