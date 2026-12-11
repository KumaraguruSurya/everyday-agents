# Everyday Agents

Small AI helpers for everyday things people usually do the long way.

| Helper | The everyday problem | What it does |
|---|---|---|
| 🛒 **Unit Price Checker** | "3 for $5" vs "$1.79 each" vs "2 kg for $24.50": which is really cheapest? | Works out the price per 100 g, per 100 ml or per piece, and ranks the offers |
| 📋 **What to Bring** | Arriving at an appointment without a required document | Type, paste or **scan a photo** of the letter; get a checklist, days left, and a calendar reminder for the day before |

## The one rule: code decides, AI reads

The AI (an LLM) only does what it is good at: reading messy text and writing a friendly sentence.
Everything that has a right answer (unit conversion, prices, dates, checks) is plain Python with tests.
If the AI reads something wrong, the checks catch it and the agent asks it to try again.
Both helpers also work **without any AI**: just type the details in.

```mermaid
flowchart LR
    A[Pasted text] --> R[read: AI turns text into data]
    R --> C{check: plain code}
    C -- problems, try again --> R
    C -- ok --> P[compare / plan: plain code]
    C -- still wrong after 2 tries --> G[give up politely]
    P --> E[explain: AI or plain text]
```

## Run it

```bash
python -m venv venv
source venv/bin/activate          # Windows: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Scanning needs Tesseract OCR on your computer (`brew install tesseract`, `sudo apt install tesseract-ocr`, or the Windows installer). On Streamlit Cloud, `packages.txt` installs it for you.

```bash
```

To turn on the "paste text" mode, get a free NVIDIA key at
[build.nvidia.com/settings/api-keys](https://build.nvidia.com/settings/api-keys),
copy `.env.example` to `.env`, and paste your key in. Groq also works: set `LLM_PROVIDER=groq`.

## Deploy for free and use it on your phone

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub and create an app from this repo (`app.py`).
2. In **Advanced settings → Secrets**, add `NVIDIA_API_KEY = "nvapi-..."`.
3. Open the app link on your phone and choose **Add to Home Screen**.

## Run the tests

```bash
python -m pytest
```

The tests use fake AI readers, so they need no internet and no API key.

## Project layout

```
app.py                  Streamlit page with two tabs
common/llm.py           Gets the AI model (NVIDIA or Groq), or None if there is no key
common/security.py      Optional password for the AI features
unit_price/
    units.py            g, kg, ml, l, pcs -> base units
    models.py           The shape of one offer (what the AI must fill in)
    pricing.py          Checks, price per unit, ranking
    graph.py            The LangGraph agent: read -> check -> retry -> compare -> explain
appointment/
    models.py           The shape of one appointment
    planner.py          Date checks, days left, reminder date, calendar file
    scan.py             Read a photo (OCR) and hide personal details
    graph.py            The LangGraph agent: read -> check -> retry -> plan
tests/                  44 tests
docs/HOW_IT_WORKS.md    Every part explained in plain words
```

## Keeping it safe

| Risk | What the app does |
|---|---|
| Personal details in letters | NRIC/FIN, phone numbers, emails and postal codes are replaced with placeholders **before** any text goes to the AI. You can see exactly what the AI will receive. |
| Photos of letters | Read on the app's own server with Tesseract OCR. The photo is never sent to the AI and never saved; it stays in memory only. |
| Bad uploads | Only JPG/PNG, at most 5 MB, checked to be a real image before reading. |
| Strangers using your AI key | Optional `APP_PASSWORD`: the AI features stay locked until it is entered. Typing details in always works. |
| The API key | Kept in `.env` or Streamlit Secrets, never in the code; `.env` is in `.gitignore`. |
| Letters that try to instruct the AI (prompt injection) | The text is wrapped as data and the AI is told to ignore instructions in it. More importantly, the AI has no tools or actions: it can only fill in a form, which plain code then checks. |

## Limits

- The AI can misread text. The checks catch impossible values, not every mistake, so the app asks you to compare with the shop label or the original letter.
- Only g, kg, ml, l and pieces are supported.
- Nothing is stored. Text (with personal details hidden) goes to the AI provider only in paste or scan mode.
- Hiding personal details uses patterns, so unusual formats can slip through. Always check the preview before sending.
- The free hosting is shared and public. Don't use it for highly sensitive documents.
