---
name: setup
description: First run. Interview the user and replace the example with their own business. Use for "set this up", "start", "make this mine", or when brain/ still talks about Example App.
---
# Setup (a person approves every change to the brain)

1. Say first: this copy will hold customer quotes and targets, so it should be a **private** repository.
2. Ask one question at a time, in this order. "I don't know" is a fine answer: write it to `brain/open-questions.md` with who could answer it.
   - What is your product called, what is its website, and who approves what goes out?
   - Who buys it, and what does a good customer look like?
   - What did your last three customers say before they bought? Their words, not a summary.
   - What can a stranger say yes to today, and what proof can you show them?
   - What do you believe that a competitor would not say?
   - Which three pieces of your own writing do you like? Paste them.
   - What may never be claimed about your product, and who decides that?
   - What have you tried that failed?
   - Which one number should go up, to what, by when? And which currency do you spend in?
3. Swap the example for their product, with the answers you have:
   ```
   python3 me.py start --name "<product>" --site <website> --owner "<name>" --buyers "<hotels,hosts>" --currency <CHF> --kpi <metric> --target <n> --target-by <date>
   ```
   `--buyers` is the plural words for the people they sell to: "most hotels" then needs a source. Metrics are the names in `METRICS` in `me.py`. No number yet? Leave out `--kpi`, `--target` and `--target-by`. The example moves to `example/`, with a copy of the old rules and brain; nothing is deleted.
4. Fill these from the answers, and show each one before you save it. Never invent a customer, a quote or a figure; write "not known yet".
   - `brain/products/<product>.md` and the two tables in `brain/start-here.md` (take out the line about Example App)
   - `brain/customers.md`, `brain/offers.md`, `brain/opinions.md`, `brain/voice.md`: replace the made-up text
   - `brain/failed.md`: one line for each thing they tried that failed
5. Add three sentences this product must never publish to the two already in `rules/never-say.json`, and a rule for each in `rules/claims.json` under the product's name (copy the form of the rules under `all`). Then run `python3 -m unittest discover tests`: it fails if a sentence gets through.
6. Finish with one real idea through `/idea`, starting from something a customer said in the interview.
