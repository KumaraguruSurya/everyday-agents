# How each part works

## 1. What makes this an "agent"

A plain program always runs the same steps. An agent loops: it tries something, checks the result,
and decides what to do next. Here the loop is small and safe:

1. **read**: the AI turns messy text into structured data (an `Offer` or an `Appointment`).
2. **check**: plain code looks for impossible values (unknown unit, price of 0, a date in the past).
3. **decide**: no problems, so move on. Problems, so go back to **read** and tell the AI exactly what was wrong.
   Still wrong after 2 tries, so give up politely and ask the person to type it in.
4. **compare / plan**: plain code does the maths or the dates.
5. **explain**: the AI writes a short, friendly summary using only the numbers it is given.

## 2. LangGraph in four ideas

| Idea | In this project |
|---|---|
| **State** | A dictionary every step reads and adds to: `text`, `offers`, `problems`, `attempts`, `results`, `steps` |
| **Nodes** | Plain Python functions: `read`, `check`, `compare`, `explain`, `give_up` |
| **Edges** | Fixed arrows: `read` always goes to `check` |
| **Conditional edge** | After `check`, the `route` function picks the next node: `compare`, back to `read`, or `give_up` |

`steps` uses `Annotated[list, operator.add]`, which tells LangGraph to *add* each node's log line
to the list instead of replacing it. That gives a readable trace of what the agent did.

## 3. Structured output: how the AI fills in a form

`models.py` describes each field with Pydantic. `llm.with_structured_output(OfferList)` sends that
description to the model and gets back a real Python object, not free text. If a field is missing or the
wrong type, Pydantic raises an error instead of letting bad data through.

## 4. Why the reader is passed in (dependency injection)

`build_graph(reader, explainer)` takes the AI parts as arguments. The app passes the real AI;
the tests pass simple fake functions. That is why the tests are fast, free and always give the same
answer, and why the retry and give-up paths can be tested on purpose.

## 5. The unit price maths

- Convert every size to a base unit: kg to g (×1000), l to ml (×1000).
- Total amount = size × packs. "3 for $5, 200 g each" is 600 g for $5.
- Price per unit = price ÷ total amount × 100 (per 100 g or ml), or price ÷ count for pieces.
- Sort cheapest first, then show how much dearer each one is in percent.
- Different kinds of unit (g vs ml) can't be compared, so that is a check, not a guess.

## 6. The appointment logic

- The date must be real and not in the past; the time, if given, must be HH:MM.
- Days left = appointment date minus today.
- Reminder = the day before, but never earlier than today.
- The calendar file (.ics) contains the event and a reminder alarm one day before (`TRIGGER:-P1D`).
- `today` is passed in, so tests use a fixed date and never break as time passes.

## 7. Swapping the AI model

NVIDIA and Groq both offer the same "OpenAI-style" API, so `common/llm.py` uses one client and only
changes the web address, key and model name. Switching provider is a setting (`LLM_PROVIDER`), not a code
change. If the model replies with something unreadable, the reader returns nothing, the check fails, and
the agent retries or gives up politely instead of crashing.

## 8. Scanning and keeping personal details safe

1. **Open the photo safely:** reject anything over 5 MB or not a real image, straighten phone photos, turn them grey and shrink huge ones (`load_image`).
2. **Read the text on our server:** Tesseract OCR turns the photo into text (`image_to_text`). The photo never leaves the server and is never saved.
3. **Hide personal details:** patterns replace NRIC/FIN, phone numbers, emails and postal codes with placeholders like `[NRIC/FIN]` (`redact`). The app shows what was hidden and exactly what the AI will see.
4. **Defence in depth:** the agent's `run` hides details again, so even if a future screen forgot, the AI still never sees them. A test uses a "spy" AI to prove it.
5. **Prompt injection:** the letter is wrapped in `<letter>` tags as data, and the AI is told to ignore instructions inside it. The real protection is design: the AI has no tools and can only fill in a form that plain code checks.
6. **Password:** with `APP_PASSWORD` set, the AI features stay locked; `hmac.compare_digest` compares passwords without leaking hints through timing.

## 9. What I would add next

- Read prices from a photo of the shelf label.
- Remember regular items and alert when a deal is genuinely better than usual.
- Send the appointment reminder by message instead of a calendar file.
- An evaluation set of real letters and promos to measure how often the AI reads them correctly.
