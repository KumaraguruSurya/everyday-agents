# Everyday Agents

Small AI helpers for everyday things people usually do the long way.

| Helper | The everyday problem | What it does |
|---|---|---|
| 🛒 **Unit Price Checker** | "3 for $5" vs "$1.79 each" vs "2 kg for $24.50": which is really cheapest? | Works out the price per 100 g, per 100 ml or per piece, and ranks the offers |
| 📋 **What to Bring** | Arriving at an appointment without a required document | Turns the letter into a checklist, counts days left, and makes a calendar reminder for the day before |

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
unit_price/
    units.py            g, kg, ml, l, pcs -> base units
    models.py           The shape of one offer (what the AI must fill in)
    pricing.py          Checks, price per unit, ranking
    graph.py            The LangGraph agent: read -> check -> retry -> compare -> explain
appointment/
    models.py           The shape of one appointment
    planner.py          Date checks, days left, reminder date, calendar file
    graph.py            The LangGraph agent: read -> check -> retry -> plan
tests/                  31 tests
docs/HOW_IT_WORKS.md    Every part explained in plain words
```

## Limits

- The AI can misread text. The checks catch impossible values, not every mistake, so the app asks you to compare with the shop label or the original letter.
- Only g, kg, ml, l and pieces are supported.
- Nothing is stored. Pasted text is sent to the AI provider only when you use "paste" mode.
