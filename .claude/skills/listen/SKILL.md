---
name: listen
description: Collect what customers and prospects say, word for word, for one idea or product. Use for "find quotes", "what do people say about", "customer language", or when the board says an idea needs customer quotes.
---
# Listen (reads widely, writes only to brain/quotes and brain/suggestions)

1. Read `brain/customers.md`, the product file, and the idea's brief if there is one.
2. Look in this order, and stop at ten good quotes:
   - Call notes, support mail and lost-deal reasons the user points you to
   - The CRM, read only
   - Public posts by the people you sell to, about the problem and not about you
   - Reviews of what they use today
3. Write to `brain/quotes/<idea>.md` in the table from `brain/quotes/README.md`. Exact words, role, date, link. No names, emails or phone numbers.
4. Below the table, list the angles you see: how many different people said it, and one quote each.
5. Link the file and suggest a "heard" score: `python3 me.py idea set <id> quote=brain/quotes/<id>.md`. 1 = one person, 2 = two, 3 = three or four, 4 = five to seven, 5 = eight or more. Vendor pages do not count.
6. Say what surprised you, and which belief in `brain/opinions.md` it supports or contradicts.

Found nothing? Say so and name who could be asked. Never write a quote nobody said.
