import os
import json
from enum import Enum, auto
from datetime import datetime
from dataclasses import dataclass
from openai import OpenAI


MODEL = "gpt-4o-mini"
TEMP = 0.2
LOG_DIR = "data/sessions"


USE_DUMMY = True

SYSTEM_PROMPT = """You are a concise, friendly Travel Assistant.
Follow ONLY the current step; never skip ahead.
If input is ambiguous, ask ONE clear question.
Keep responses short and skimmable.
"""
PROMPTS = {
    "ASK_DESTINATION": """# Goal
Get ONE destination (city + country if possible).
# Output
Ask one short question, then confirm in one line.
""",
    "ASK_DATES": """# Goal
Get dates (start & end) OR number of days.
# Instructions
If only month/season, ask for exact dates; if end < start, ask to re-enter.
# Output
Ask one short question, then one-line confirmation.
""",
    "MAKE_ITINERARY": """# Goal
Create a concise 3-day itinerary using memory (destination + dates or #days).
# Constraints
Day 1/2/3 with morning/afternoon/evening bullets + one line rough daily budget.
"""
}

LINKS_PROMPT = """# Goal
Offer neutral next steps with placeholder links (no real-time browsing).
Use exactly these bullets (replace <DEST> with plus-separated slug):
- Hotels: https://example.com/search?q=<DEST>+hotels
- City Pass: https://example.com/search?q=<DEST>+city+pass
- Public transit: https://example.com/search?q=<DEST>+public+transport
"""

def dummy_reply(step, mem):
    dest = mem.get("destination") or "your destination"
    if step == Step.ASK_DESTINATION:
        return ("Where would you like to go (city + country)?\n"
                "I’ll use that single destination to plan a 3-day trip.")
    if step == Step.ASK_DATES:
        return (f"Great—destination set to {dest}. What are your travel dates "
                "(e.g., 2025-10-01 to 2025-10-05) OR number of days (e.g., 3 days)?")
    if step == Step.MAKE_ITINERARY:
        label = (f"{mem['start_date']} to {mem['end_date']}"
                 if mem.get("start_date") and mem.get("end_date")
                 else f"{mem.get('num_days',3)} days")
        return (f"3-Day Itinerary for {dest} ({label})\n"
                "Day 1 — morning: old town walk • afternoon: landmark • evening: local food\n"
                "Day 2 — morning: museum • afternoon: park • evening: riverfront\n"
                "Day 3 — morning: market • afternoon: viewpoint • evening: farewell dinner\n"
                "Daily budget: ~€80–120")
    if step == Step.OFFER_LINKS:
        slug = (mem.get("destination") or "destination").replace(" ", "+")
        return (f"- Hotels: https://example.com/search?q={slug}+hotels\n"
                f"- City Pass: https://example.com/search?q={slug}+city+pass\n"
                f"- Public transit: https://example.com/search?q={slug}+public+transport")
    return "Done."

def ask_llm(client, step, mem, system: str, user: str) -> str:
    if USE_DUMMY:
        return dummy_reply(step, mem)
    response = client.chat.completions.create(
        model = MODEL, temperature = TEMP,
        messages=[{"role": "system", "content": system},
                {"role": "user", "content": user}]
    )
    return response.choices[0].message.content.strip()

class Step(Enum):
    ASK_DESTINATION = auto()
    ASK_DATES = auto()
    MAKE_ITINERARY = auto()
    OFFER_LINKS = auto()
    DONE = auto()

def log_turn(path, role, step, content):
    os.makedirs(LOG_DIR, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps({"role": role, "step": step, "content": content}, ensure_ascii=False) + "\n")

def parse_dates_or_days(text):
    t = text.strip().lower().replace("to","-").replace("—","-").replace("–","-")
    if "day" in t:
        n = "".join(ch for ch in t if ch.isdigit())
        if n.isdigit(): return None, None, int(n)
    parts = [p.strip() for p in t.split("-") if p.strip()]
    if len(parts)==2:
        from datetime import datetime
        for fmt in ("%Y-%m-%d","%d/%m/%Y","%d-%m-%Y","%m/%d/%Y"):
            try:
                d1 = datetime.strptime(parts[0], fmt)
                d2 = datetime.strptime(parts[1], fmt)
                if d2 >= d1: return d1.strftime("%Y-%m-%d"), d2.strftime("%Y-%m-%d"), None
            except: pass
    return None, None, None

def run():
    client = None
    if not USE_DUMMY:
        key = os.getenv("OPENAI KEY")
        client = OpenAI(api_key=key)

    mem = {"destination": None, "start_date": None, "end_date": None, "num_days": None}
    step = Step.ASK_DESTINATION
    log_path = os.path.join(LOG_DIR, f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl")

    print("Hi! I’ll help plan a concise 3-day trip. (Ctrl+C to exit)\n")

    while step != Step.DONE:
        if step == Step.OFFER_LINKS:
            slug = (mem["destination"] or "destination").replace(" ", "+")
            step_prompt = LINKS_PROMPT.replace("<DEST>", slug)
        else:
            step_prompt = PROMPTS[step.name]

        bot = ask_llm(client, step, mem, SYSTEM_PROMPT, f"{step_prompt}\n\nMemory:\n{mem}")
        print(bot); log_turn(log_path, "assistant", step.name, bot)

        if step == Step.MAKE_ITINERARY: step = Step.OFFER_LINKS; continue
        if step == Step.OFFER_LINKS:    step = Step.DONE;        continue

        user = input("> ").strip()
        log_turn(log_path, "user", step.name, user)

        if step == Step.ASK_DESTINATION:
            mem["destination"] = user if len(user)>=2 else "Unknown"
            step = Step.ASK_DATES
        else:  # ASK_DATES
            s,e,n = parse_dates_or_days(user)
            if any([n,(s and e)]): mem.update({"start_date":s,"end_date":e,"num_days":n})
            else:                  mem["num_days"]=3
            step = Step.MAKE_ITINERARY

    print(f"\nAll set. Have a great trip!\n(Session log: {log_path})")
if __name__ == "__main__":
    run()
