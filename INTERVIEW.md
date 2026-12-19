# Interview notes

**What problem does it solve?** An application can send one request to a gateway. The gateway decides whether to use a fast or advanced model and reports which one actually answered.

**How does it choose?** Regular expressions identify task types. Length, instructions and constraints add complexity points. A score of four or more triggers the advanced tier. Certain demands such as debugging also trigger it directly. This is a rule-based router. TF-IDF is used for caching.

**How does the cache work?** Exact matching checks prompt and model. For general questions, a conservative text check and cosine similarity of at least 0.90 allow small formatting differences. A changed number could change the correct answer, so the guard keeps digits and word order. Fallback answers are excluded.

**What happens on failure?** A transient error can cause a retry. If allowed, the alternate tier can then try. The response records attempts, original choice and actual provider. Both hosted tiers share one provider, so an outage can affect both.

**How did you evaluate it?** Compare automatic choices with expected tiers. On the separate 54-prompt set, the updated router agreed 47 times. Always choosing fast matched 28. The test used mock providers, so avoid claiming real savings or answer accuracy.

**What would you improve?** Collect unseen prompts, have reviewers score actual answers without seeing model IDs, and compare latency and cost for answers meeting a defined quality threshold. Add user isolation before sharing the dashboard.

## Resume wording

Built a FastAPI and Streamlit gateway with task-aware model routing, SQLite analytics, retry and fallback handling, and response caching. Evaluated five policies across 270 simulated requests and verified the project with 146 automated tests.
