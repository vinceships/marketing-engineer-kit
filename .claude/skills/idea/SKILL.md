---
name: idea
description: Turn a customer quote, signal or hunch into a registered idea with an ID, a score and a one-page brief. Use for "new campaign", "new idea", "brief for", "give this an ID".
---
# Idea (a person reads the brief before anything is made)

1. Read `brain/failed.md`, `brain/offers.md`, the product file and `ideas/ideas.csv`. If the idea exists, improve it.
2. Check the limit in `rules/decisions.json`. At the limit, name the idea you would stop.
3. Register: `python3 me.py idea new --product <p> --name "<short name>" --owner "<name>" --decide-by <date>`. Ask who owns it and when to decide. No answer? Leave out the owner, and propose a date four weeks after launch.
4. If the user gave you a customer's words, save them first in `brain/quotes/<id>.md`, exactly as said, in the table from `brain/quotes/README.md`. Link the file: `python3 me.py idea set <id> quote=brain/quotes/<id>.md`. Then write `ideas/briefs/<id>.md` from the form in `.claude/skills/idea/brief.md`.
5. Chain: quote, angle, proof, offer. If a link is missing, write "none yet" and who can supply it.
6. Set the target now, in the brief and in the register: `python3 me.py idea set <id> target_metric=qualified_leads target_value=5`. After launch it is too late to be honest about it, so `me.py live` refuses an idea without a target and a decision date. Nobody knows the number yet? Leave it empty, add the question to your reply, and go on drafting. The same command stores `person=`, `proof=`, `offer=` and `landing_page=`. If the target changes before launch, change it in both places.
7. Score from 1 to 5: `python3 me.py score <id> --heard 2 --provable 5 --new 3`. Without a quote file, leave `--heard` out: the idea stays unscored and the board says "needs customer quotes".
8. End the brief with "What would make this fail" and the cheapest way to find out this week.

One idea is one message, one kind of person and one objective. Two audiences are two ideas.
