---
name: make
description: Write one registered idea for the places its brief names (post, page, email, call notes, video script, event), each checked against the claim rules. Use for "write the posts", "make the kit", "landing page for ex-001".
---
# Make (a person reads every piece before it goes out)

1. Take one idea from `ideas/ideas.csv`; the user picks it. Read the brief, `brain/voice.md`, the product file and the idea's quotes.
2. No quote yet? Say so, and make at most two pieces as a test.
3. Save each piece as `drafts/<id>/<place>.md` with this header, without comments behind the values:
   ```
   ---
   idea: <id>
   product: <product, as in rules/products.json>
   channel: linkedin
   facts_checked: 2026-12-30
   sources: what backs every figure and date
   ---
   ```
   - `channel`: linkedin, landing-page, partner-email, outbound, email, sales-call, blog, community, video, event, onboarding or ad
   - `facts_checked`: the day you opened the sources. Leave it and `sources` out if the text states no figure and no date.
   - `not_before: 2027-01-04`: add it only if the text is true from that date on
4. Links only from `python3 me.py link <id> <url> --source <where> --medium <kind> --piece <place>`.
   Links from one of your own pages to another stay untagged, or you lose where the visitor first came from.
5. The claim check runs on every save. Fix the sentence; never work around a rule.
6. Write each piece for its place: an email asks one question, a landing page has one button, a call opens with a question. The button leads to a form on the same page, and the form keeps the ID in a hidden field (the snippet is in `README.md`). No form yet? Say so instead of inventing an address.
7. When a piece is finished: `python3 me.py ready drafts/<id>/<place>.md`. Then say **who** has to approve and publish it. Say in which order: the page and its form go live first, then the post or email that links to them. Call notes go through the same check, and need no address when they are in use.

Ads: prepare text only, and only once `max_spend_without_result` has a number. A person launches the campaign.
