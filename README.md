# 🧳 Multi-Step Chatbot (Travel Assistant)

A simple **multi-step chatbot** built with Python and OpenAI, showcasing **prompt engineering, prompt chaining, logic flow, and observability** — the key learnings from **Month 1** of my 6-Month Generative AI Developer Roadmap.

---

## ✨ Features
- Step-by-step dialogue flow:
  - Destination → Dates → Itinerary → Helpful Links
- **Prompt engineering**: short, clear, role-specific instructions
- **Prompt chaining**: output from one step feeds the next
- **Logic flow**: controlled with a simple state machine
- **Observability**: every turn is logged in JSONL format (`data/sessions/`)

