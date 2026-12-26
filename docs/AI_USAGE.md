# AI Usage Disclosure

This project was developed with the assistance of an AI coding agent (**Antigravity / Gemini**) to accelerate architecture design, implementation, testing, documentation, and packaging.

## Runtime AI Usage
- **When `GEMINI_API_KEY` is configured**: The Genie conversational agent (`agent/genie.py`) calls Google's Gemini API (`google-genai`, default model `gemini-2.5-flash`) with structured function calling bound strictly to the 8 official MCP tools.
- **When `GEMINI_API_KEY` is NOT configured**: No LLM API is called. The app displays an explicit warning banner and runs a transparent deterministic MCP tool orchestrator (`mode: "deterministic_fallback"`).

## Data Integrity
- No restaurant, dish, price, rating, allergen, or intent data was fabricated. All 120 restaurants, 3,000 dishes, and 40 evaluation intents come directly from the provided official dataset (`twiggy_genie_v1`).
- No evaluation metrics were fabricated. All numbers in `EVALUATION_REPORT.md` come from executing `scripts/run_eval.py`.
