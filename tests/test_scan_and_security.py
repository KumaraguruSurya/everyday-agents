import io
import shutil
from datetime import date

import pytest
from PIL import Image, ImageDraw, ImageFont

from appointment import graph as appointment_agent
from appointment.models import Appointment
from appointment.scan import MAX_BYTES, image_to_text, load_image, redact
from common.security import ai_unlocked


# ---------- hiding personal details ----------

def test_nric_and_fin_are_hidden():
    text, hidden = redact("NRIC: S1234567D, FIN g7654321x")
    assert "S1234567D" not in text and "g7654321x" not in text
    assert hidden == {"NRIC/FIN": 2}


def test_singapore_phone_numbers_are_hidden():
    text, hidden = redact("Call 9123 4567 or +65 6123-4567")
    assert "[PHONE]" in text and "9123" not in text and "6123" not in text
    assert hidden["PHONE"] == 2


def test_email_is_hidden():
    text, _ = redact("Reply to tan.ah.kow@example.com.sg")
    assert text == "Reply to [EMAIL]"


def test_postal_code_is_hidden_but_the_word_singapore_stays():
    text, _ = redact("10 Kallang Road, Singapore 208718")
    assert text == "10 Kallang Road, Singapore [POSTAL CODE]"


def test_dates_and_times_are_not_hidden():
    text, hidden = redact("Appointment on 18/12/2026 at 09:30, counter 12")
    assert text == "Appointment on 18/12/2026 at 09:30, counter 12"
    assert hidden == {}


# ---------- opening photos safely ----------

def png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_too_large_upload_is_rejected():
    with pytest.raises(ValueError, match="too large"):
        load_image(b"0" * (MAX_BYTES + 1))


def test_non_image_upload_is_rejected():
    with pytest.raises(ValueError, match="isn't a photo"):
        load_image(b"this is not an image")


def test_photo_is_turned_greyscale_and_shrunk():
    image = load_image(png_bytes(Image.new("RGB", (5000, 3000), "white")))
    assert image.mode == "L"
    assert max(image.size) <= 2500


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract OCR is not installed")
def test_ocr_reads_a_printed_letter():
    image = Image.new("RGB", (1400, 400), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=48)
    draw.text((40, 60), "Appointment: 18 December 2026", fill="black", font=font)
    draw.text((40, 180), "Please bring your NRIC", fill="black", font=font)
    text = image_to_text(load_image(png_bytes(image)))
    assert "December" in text and "NRIC" in text


# ---------- the AI never sees personal details ----------

def test_agent_hides_personal_details_before_the_ai_sees_them():
    seen = []

    class SpyLLM:
        """Pretends to be the AI and records exactly what it was sent."""
        def with_structured_output(self, schema, method=None):
            return self

        def invoke(self, messages):
            seen.append(messages[-1][1])
            return Appointment(title="Passport collection", date="2026-12-18", documents=["NRIC"])

    letter = "Dear S1234567D, collect your passport on 18 Dec 2026. Call 9123 4567. Bring your NRIC."
    state = appointment_agent.run(letter, SpyLLM(), date(2026, 12, 11))
    assert "plan" in state
    assert "S1234567D" not in seen[0] and "9123 4567" not in seen[0]
    assert "[NRIC/FIN]" in seen[0] and "<letter>" in seen[0]


# ---------- optional password ----------

def test_no_password_means_open():
    assert ai_unlocked("", None)


def test_correct_password_unlocks():
    assert ai_unlocked("secret-pass", "secret-pass")


def test_wrong_password_stays_locked():
    assert not ai_unlocked("guess", "secret-pass")
