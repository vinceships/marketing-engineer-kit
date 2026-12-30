# Marketing engineer kit

![One lit line climbing through a grid of quiet points](banner.png)

A folder that lets you run marketing with Claude Code and still know which idea brought in the customer.

One idea gets one ID. The ID goes into every link, form and CRM record, agents write the drafts, the code refuses claims nobody checked, and a person makes the decisions. On Monday you get one page that says keep, change or stop.

It is Markdown, CSV and one Python file with no dependencies. The product inside, Example App, is made up. `/setup` replaces it with yours.

## What you get out of it

- **An answer to "which idea worked?"** Every link carries `utm_campaign=ex-001`, so a visit, a form and a customer point back to one idea. What cannot be traced says "unknown".
- **Drafts you can trust sooner.** A figure without a source, a promise nobody checked and an unfilled placeholder are stopped before you read the draft.
- **Decisions made in advance.** The target and the decision date are written down before launch. After launch everybody finds a reason to continue.
- **Failures you only pay for once.** A stopped idea is added to `brain/failed.md`, and agents read that file before they propose something.

## Ten minutes to try it

You need Python 3.9 or newer, and [Claude Code](https://claude.com/claude-code) for the skills.

```bash
git clone https://github.com/vinceships/marketing-engineer-kit.git
```

```bash
cd marketing-engineer-kit && python3 me.py board
```

Now try to publish something you cannot prove:

```bash
echo "Most clinics lose a day a week. We cut no-shows by 40%." | python3 me.py check - --product example-app
```

```text
BLOCK  speaks for a whole market, with no source (found: "Most clinics")
BLOCK  figure without a source in the header (found: "40%")
BLOCK  states a figure or a date but has no facts_checked date in the header
fails
```

Then open the folder in Claude Code and type `/setup`. It interviews you, replaces the example with your business and moves the example to `example/`. "I don't know" is a fine answer.

**Make your copy private first.** Once it holds customer quotes, targets and results, it should not sit in a public repository.

## How it works

| Layer | Question it answers | Where |
|---|---|---|
| Brain | What do we know about our customers, and what may we claim? | `brain/`, `rules/` |
| Data | Which idea does this belong to? | `ideas/`, `results/` |
| Agents | Who writes the first draft? | `.claude/skills/` |
| Channels | Where does the idea go? | `drafts/`, `ready/` |
| Measure | Keep, change or stop? | `reports/` |

A piece moves in one direction:

```text
quote  →  idea with an ID  →  draft  →  claim check  →  a person approves  →  live  →  results  →  keep, change or stop
```

## Put the ID in four places

1. **The link.** `python3 me.py link ex-001 https://example.com/empty-chair --source linkedin --medium social` writes it for you.
2. **The form.** A hidden field on the page the link opens:

   ```html
   <input type="hidden" name="first_idea" id="first_idea">
   <script>
     document.getElementById("first_idea").value =
       new URLSearchParams(location.search).get("c") || "unknown";
   </script>
   ```
3. **The CRM.** One field called "first idea". Fill it once and never overwrite it.
4. **The weekly results file.** One row per idea, and an empty idea column for what you cannot trace.

## The skills

| Skill | What it does |
|---|---|
| `/setup` | Interviews you and fills the brain |
| `/listen` | Collects what customers say, word for word |
| `/idea` | Turns a quote into an idea with an ID, a score and a one-page brief |
| `/make` | Writes the idea for each place: post, page, email, call notes |
| `/outbound` | Writes one short message from a real signal, for a person to send |
| `/search` | Improves what buyers find in Google and AI assistants |
| `/keep` | Drafts what helps new customers get value |
| `/monday` | Imports the numbers and writes the weekly memo |

## What the code refuses

| Situation | What happens |
|---|---|
| A draft states a figure without a source | It cannot be queued |
| The source was last opened more than 30 days ago | Check it again |
| A draft goes live without a named person approving it | Refused |
| An idea goes live without a target and a decision date | Refused |
| A fourth idea wants to go live | Refused until you decide on one of the three |
| A result belongs to an ID that does not exist | The import stops |
| A number is entered twice | The board stops |
| "Customers told us" without a quote file | The idea cannot be scored |
| Claude tries to send, publish, buy or delete through a connector | Denied |
| Claude wants to change the brain, the rules or a decision | You are asked |
| A sentence from your never-say list gets past the rules | The tests fail |

The rules are in `rules/claims.json` and `rules/decisions.json`. Change the numbers to fit you.

## What it cannot do

- The guard sees Claude Code's own tools and connectors. It does not see a script you run yourself or what somebody does in a browser.
- The claim check matches patterns. It finds a missing source. It cannot tell you whether the source is right.
- It does not connect to your analytics or CRM. You export a CSV, or let Claude read it through a connector you already have.
- An ID shows where a visitor came from. It does not prove that the idea caused the sale.

## Test it

```bash
python3 -m unittest discover tests
```

Add three sentences your product must never publish to `rules/never-say.json`. If one of them ever passes, you will know before your customers do.

## Credit

The five layers and the idea of a small team steering marketing agents come from [Greg Isenberg's marketing engineer post](https://x.com/gregisenberg/status/2135741839420596348). The IDs, the claim check, the limits and the Monday decision are how I made it work in a folder.

Built by [Vincent Quero](https://github.com/vinceships). More on the idea: [What is marketing engineering?](https://torke.tech/blog/what-is-marketing-engineering)

MIT licence.
