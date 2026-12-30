---
name: monday
description: The weekly run. Import last week's numbers, rebuild the board, write the Monday memo and propose keep, change or stop. Use for "Monday memo", "weekly report", "what worked", "how are we doing".
---
# Monday (writes results/ and reports/ only)

1. Collect last week, Monday to Sunday, into `results/<ISO week>.csv` (the week of 28 December 2026 is `2026-W53.csv`) with exactly these columns and one number per line:
   ```
   date_from,date_to,product,idea,channel,metric,value,source,note
   2026-12-28,2027-01-03,<product>,<id>,linkedin,visits,60,<where the number comes from>,
   2026-12-28,2027-01-03,<product>,,all,visits,140,<where the number comes from>,Visits without an ID
   ```
   Visits that carry an ID go under that idea and only the rest under no idea, so nothing counts twice. Never copy names, emails or phone numbers.
2. A salesperson decides which leads are qualified, not you.
3. `python3 me.py import results/<file>`. It refuses unknown IDs, unknown metrics and double entries.
4. `python3 me.py memo --date <Monday>`.
5. Add three short parts at the top of the memo:
   - **What changed**, in two sentences
   - **What I would do this week**: at most three things, each with the owner from `ideas/ideas.csv`, or "nobody yet"
   - **Decide**: every idea whose rule fired, with your recommendation and why
6. Recommend one of three answers:
   - **Keep:** it reached the target written down before launch
   - **Change:** people respond, but they do not take the next step. Change one thing and set a new date
   - **Stop:** the decision date came and nobody responded
7. Fewer than ten leads is a list of people to talk to, not a trend.
8. The person decides and runs `me.py decide`. A stopped idea is added to `brain/failed.md`.
