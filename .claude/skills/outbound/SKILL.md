---
name: outbound
description: Turn a real signal (tender, job ad, new regulation, product end of life) into a short message for a person to send. Use for "write to this company", "outreach", "who should we contact".
---
# Outbound (a person sends, from their own mailbox)

1. **The one-sentence test:** "Because [what happened], they probably have [problem], and we would [first step]." If you cannot fill it from a source, stop.
2. Check before writing: not a customer, no open deal, not contacted in 30 days, not opted out, and allowed under the privacy law that applies. If a check cannot be done, say which.
3. If the company had a public incident, put `incident_date` in the header. The checker holds messages for 30 days.
4. Write 25 to 150 words, with one question at the end, channel `outbound`. Never mention that they visited your website.
5. A message belongs to an idea. Use a registered one, or register it with `/idea` first. Save it as `drafts/<id>/outbound-<sector>.md` with the header from `/make`, never with a person's or company's name. Queue it with `python3 me.py ready drafts/<id>/outbound-<sector>.md` and say who sends it. Ten a week, written well, is plenty until replies show what works.
6. "Not now" is an answer: note the reason and a date to return in `brain/suggestions/`.
