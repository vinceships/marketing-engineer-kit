#!/usr/bin/env python3
"""Marketing engineer kit. Text files are the truth; the database is rebuilt from them on every run.

  me.py start --name "Your product" --site yours.com [--owner ..] [--buyers "hotels,hosts"] [--currency CHF]
              [--kpi qualified_leads --target 10 --target-by 2027-03-31]     swaps the example for your product, once
  me.py idea new --product example-app --name "..." [--owner ..] [--decide-by 2027-02-15]
  me.py idea set ex-001 target_metric=qualified_leads target_value=5 quote=brain/quotes/ex-001.md
  me.py score ex-001 --heard 4 --provable 5 --new 3      heard needs a quote file
  me.py link ex-001 https://example.com/... --source linkedin --medium social [--piece post-1]
  me.py check drafts/ex-001/linkedin.md                  claim rules, figures, length
  me.py ready drafts/ex-001/linkedin.md                  check, then queue for a person
  me.py approve ex-001/linkedin --by "Name"              a person only
  me.py live ex-001/linkedin --url https://... --by "Name"   (calls and events need no --url)
  me.py decide ex-001 keep|change|stop --by "Name" --why "..."
  me.py import results/2026-W53.csv                      validate a results file
  me.py board [--product example-app]
  me.py memo [--date 2027-01-04]
"""
import argparse, csv, datetime as dt, json, re, shutil, sqlite3, sys, unicodedata
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

ROOT = Path(__file__).resolve().parent
IDEAS, PIECES = ROOT / "ideas/ideas.csv", ROOT / "ideas/pieces.csv"
IDEA_COLS = ["id", "product", "name", "status", "person", "quote", "proof", "offer", "landing_page", "owner",
             "heard", "provable", "new", "start", "decide_by", "target_metric", "target_value", "source", "note"]
PIECE_COLS = ["piece", "idea", "channel", "state", "file", "checked_on", "approved_by", "approved_on", "live_url", "live_on"]
RESULT_COLS = ["date_from", "date_to", "product", "idea", "channel", "metric", "value", "source", "note"]
DECISIONS = {"keep": "keep", "change": "change", "stop": "stopped"}
RUNNING = ("live", "change")  # ideas that count towards the limit
MEDIUMS = ["social", "email", "paid", "partner", "event", "referral", "community", "outbound", "press"]
OUTREACH = {"outbound", "partner-email", "linkedin-message"}  # one person writes to another: 25 to 150 words
NO_URL = {"sales-call", "event"}
SETTABLE = ["name", "person", "quote", "proof", "offer", "landing_page", "owner", "decide_by", "target_metric", "target_value", "source"]
METRICS = ["visits", "tagged_visits", "form_submits", "qualified_leads", "meetings", "opportunities", "customers",
           "revenue", "spend", "signups", "activations", "search_visits_est"]


# What /setup puts aside in example/. Nothing is deleted.
EXAMPLE = ["ideas/ideas.csv", "ideas/pieces.csv", "ideas/briefs/ex-*.md", "brain/quotes/ex-*.md", "brain/products/example-app.md",
           "drafts/ex-*", "ready/ex-*", "results/*.csv"]


class Problem(Exception):
    pass


def load(name):
    return json.loads((ROOT / "rules" / name).read_text(encoding="utf-8"))


def save(name, data):
    (ROOT / "rules" / name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def read_csv(path, cols):
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != cols:
            raise Problem(f"{path.name}: columns must be exactly {','.join(cols)}")
        return list(reader)


def write_csv(path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def day(text, what="date"):
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        raise Problem(f"{what}: '{text}' is not a date like 2027-01-04")


def get_idea(idea_id):
    for row in read_csv(IDEAS, IDEA_COLS):
        if row["id"] == idea_id:
            return row
    raise Problem(f"no idea '{idea_id}' in ideas/ideas.csv. Register it first; IDs are never guessed.")


# ---------------------------------------------------------------- first run
def start(name, site, owner="", buyers="", currency="", kpi="", target="", target_by="", today=None):
    """Swap the made-up product for a real one. The example moves to example/, so you can still look at it."""
    today, products = today or dt.date.today(), load("products.json")
    if "example-app" not in products:
        raise Problem("the example is already replaced. Add a second product in rules/products.json.")
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    key = re.sub(r"[^a-z0-9]+", "-", plain).strip("-")
    host = (urlsplit(site if "//" in site else "//" + site).hostname or "").removeprefix("www.")
    if not key or key == "example-app":
        raise Problem("give your product a name with letters or digits in it")
    if not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host):
        raise Problem(f"'{site}' is not a website like yours.com")
    if kpi and kpi not in METRICS:
        raise Problem(f"unknown metric '{kpi}'. Allowed: {', '.join(METRICS)}")
    if target or target_by:
        if not (kpi and target and target_by):
            raise Problem("a target needs all three: --kpi, --target and --target-by. Leave all three out if nobody knows yet.")
        if not re.fullmatch(r"[1-9]\d*", target):
            raise Problem(f"target '{target}' is not a whole number above zero")
        day(target_by, "target-by")
    for pattern in EXAMPLE:
        for old in sorted(ROOT.glob(pattern)):
            new = ROOT / "example" / old.relative_to(ROOT)
            new.parent.mkdir(parents=True, exist_ok=True)
            old.replace(new)
    for pattern in ("rules/*.json", "brain/*.md"):  # rewritten during setup, so keep a copy to look at
        for old in ROOT.glob(pattern):
            new = ROOT / "example" / old.relative_to(ROOT)
            new.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(old, new)
    write_csv(IDEAS, IDEA_COLS, [])
    write_csv(PIECES, PIECE_COLS, [])
    save("products.json", {key: {"prefix": key.replace("-", "")[:2], "name": name, "sites": [host], "kpi": kpi or None,
                                 "kpi_label": kpi.replace("_", " ").capitalize() or "Not defined",
                                 "target": int(target) if target else None, "target_by": target_by or None}})
    words = "|".join(re.escape(w.strip()) for w in buyers.split(",") if w.strip())
    market = [{"re": rf"\b(most|nearly all|the majority of|every)\s+(\w+\s+)?({words})\b",
               "why": "speaks for a whole market, with no source", "level": "block", "ok_with_source": True}] if words else []
    save("claims.json", {"all": load("claims.json")["all"], key: market})
    save("never-say.json", {key: ["Results are guaranteed.", "It works with every system."]})
    save("decisions.json", {**load("decisions.json"), "count_targets_from": str(today), **({"currency": currency.upper()} if currency else {})})
    page = ROOT / "brain/products" / f"{key}.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    rows = "".join(f"| {r} | not known yet |\n" for r in ("Who buys", "Problem in their words", "Offer", "Proof we have", "Never say", "Not for"))
    page.write_text(f"# {name}\n\n| | |\n|---|---|\n{rows}| Owner | {owner or 'not known yet'} |\n", encoding="utf-8")
    return key


# ---------------------------------------------------------------- ideas
def idea_new(product, name, owner="", decide_by="", source=""):
    products = load("products.json")
    if product not in products:
        raise Problem(f"unknown product '{product}': {', '.join(products)}")
    if decide_by:
        day(decide_by, "decide-by")
    rows, prefix = read_csv(IDEAS, IDEA_COLS), products[product]["prefix"]
    used = [int(r["id"].split("-")[1]) for r in rows if r["id"].startswith(prefix + "-")]
    row = dict.fromkeys(IDEA_COLS, "")
    row.update(id=f"{prefix}-{max(used, default=0) + 1:03d}", product=product, name=name, status="proposed",
               owner=owner, decide_by=decide_by, source=source)
    write_csv(IDEAS, IDEA_COLS, rows + [row])
    return row["id"]


def idea_set(idea_id, pairs):
    """Fill in the brief's fields. Status and dates of going live are not settable: they follow from live and decide."""
    rows = read_csv(IDEAS, IDEA_COLS)
    row = next((r for r in rows if r["id"] == idea_id), None)
    if not row:
        raise Problem(f"no idea '{idea_id}'")
    for pair in pairs:
        field, _, value = pair.partition("=")
        if field not in SETTABLE:
            raise Problem(f"'{field}' cannot be set. Fields: {', '.join(SETTABLE)}")
        if field == "quote" and not (ROOT / value).is_file():
            raise Problem(f"no quote file at {value}")
        if field == "target_metric" and value not in METRICS:
            raise Problem(f"unknown metric '{value}'. Allowed: {', '.join(METRICS)}")
        if field == "target_value" and not re.fullmatch(r"\d+(\.\d+)?", value):
            raise Problem(f"target_value '{value}' is not a number")
        if field == "decide_by":
            day(value, "decide_by")
        row[field] = value
    write_csv(IDEAS, IDEA_COLS, rows)


def score(row):
    try:
        return int(row["heard"]) * int(row["provable"]) * int(row["new"])
    except ValueError:
        return None


def set_score(idea_id, heard, provable, new):
    rows = read_csv(IDEAS, IDEA_COLS)
    row = next((r for r in rows if r["id"] == idea_id), None)
    if not row:
        raise Problem(f"no idea '{idea_id}'")
    for label, v in (("heard", heard), ("provable", provable), ("new", new)):
        if v is not None and not 1 <= v <= 5:
            raise Problem(f"{label} must be 1 to 5")
    if heard is not None and not (row["quote"] and (ROOT / row["quote"]).exists()):
        raise Problem(f"{idea_id} has no quote file, so 'heard' cannot be scored. Run /listen and set the quote column.")
    for label, v in (("heard", heard), ("provable", provable), ("new", new)):
        if v is not None:
            row[label] = str(v)
    write_csv(IDEAS, IDEA_COLS, rows)
    return score(row)


# ---------------------------------------------------------------- links
def make_link(idea_id, url, source, medium, piece=""):
    idea, products = get_idea(idea_id), load("products.json")
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.")
    ours = {s: k for k, p in products.items() for s in p["sites"]}
    owner = next((k for s, k in ours.items() if host == s or host.endswith("." + s)), None)
    if parts.scheme != "https" or not owner:
        raise Problem(f"'{url}' is not an https page on one of your sites ({', '.join(ours)})")
    src = source.lower().removeprefix("www.")
    if src in ("website", "blog", "internal", host) or src in ours or src in products:
        raise Problem("do not tag links between or inside your own sites: it overwrites where the visitor first came from")
    if medium not in MEDIUMS:
        raise Problem(f"medium must be one of {', '.join(MEDIUMS)}")
    for label, v in (("source", src), ("piece", piece)):
        if v and not re.fullmatch(r"[a-z0-9][a-z0-9-]*", v):
            raise Problem(f"{label} '{v}': lower-case letters, digits and hyphens only")
    if owner != idea["product"] and not products[owner].get("shared"):
        raise Problem(f"{idea_id} belongs to {idea['product']} but the page is on {host}")
    keep = [(k, v) for k, v in parse_qsl(parts.query) if not k.startswith("utm_") and k != "c"]
    tags = [("utm_source", src), ("utm_medium", medium), ("utm_campaign", idea_id)]
    if piece:
        tags.append(("utm_content", piece))
    return urlunsplit(parts._replace(query=urlencode(keep + tags + [("c", idea_id)])))


# ---------------------------------------------------------------- claim check
def parse_draft(text):
    meta, body = {}, text
    m = re.match(r"\A---\n(.*?)\n---\n?(.*)\Z", text, re.S)
    if m:
        body = m.group(2)
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    return meta, body.strip()


FIGURE = re.compile(r"\b\d{1,3}(?:[,.'’ ]\d{3})+\b\+?|\b\d+(?:[.,]\d+)?\s?(?:%|percent\b|Prozent\b|x\b|[KM]\+?(?!\w))")
DATED = re.compile(r"\b(?:\d{1,2}\.?\s+)?(?:January|February|March|April|May|June|July|August|September|October|November|December|"
                   r"Januar|Februar|März|Mai|Juni|Juli|Oktober|Dezember)\s+20\d\d\b")


def check(text, today=None, product=None, channel=None):
    """Returns (blocks, warnings). A draft with any block cannot be queued."""
    today = today or dt.date.today()
    meta, body = parse_draft(text)
    product, channel = product or meta.get("product", ""), channel or meta.get("channel", "")
    rules, products, blocks, warns = load("claims.json"), load("products.json"), [], []
    if product not in products:
        return [f"product '{product}' is missing or unknown. Start the file with a header between two '---' lines: "
                f"idea, product ({', '.join(products)}), channel. No claim was checked yet"], []
    seen = (meta.get("subject", "") + "\n" + body).strip()
    # Links are addresses, not claims.
    prose = re.sub(r"https?://\S+", " ", seen)
    for rule in rules["all"] + rules.get(product, []):
        m = re.search(rule["re"], prose, 0 if rule.get("case") else re.I)
        if m and not (rule.get("ok_with_source") and meta.get("sources")):
            (blocks if rule["level"] == "block" else warns).append(f'{rule["why"]} (found: "{m.group(0)[:50]}")')
    fig, dated = FIGURE.search(prose), DATED.search(prose)
    if fig and not meta.get("sources"):
        blocks.append(f'figure without a source in the header (found: "{fig.group(0).strip()}")')
    if fig or dated:
        checked = meta.get("facts_checked", "")
        try:
            age = (today - dt.date.fromisoformat(checked)).days
            if age > 30:
                blocks.append(f"figures or dates last checked {age} days ago: check them again")
            elif age < 0:
                blocks.append("facts_checked is in the future")
        except ValueError:
            blocks.append("states a figure or a date but has no facts_checked date in the header")
    words = len(body.split())
    if channel in OUTREACH:
        if words > 150:
            blocks.append(f"too long for a message: {words} words, limit 150")
        if words < 25:
            blocks.append(f"too short to be a real message: {words} words")
        if "!" in body:
            blocks.append("exclamation mark in a message")
    if meta.get("incident_date"):
        try:
            quiet = (today - dt.date.fromisoformat(meta["incident_date"])).days
            if channel in OUTREACH and quiet < 30:
                blocks.append(f"the organisation had a public incident {quiet} days ago: no contact for 30 days")
        except ValueError:
            blocks.append("incident_date is not a date")
    return blocks, warns


# ---------------------------------------------------------------- pieces: draft, ready, approved, live
def piece_key(path):
    return f"{path.parent.name}/{path.stem}"


def queue(path, today=None):
    path = Path(path).resolve()
    if ROOT / "drafts" not in path.parents:
        raise Problem("only files under drafts/ can be queued")
    text = path.read_text(encoding="utf-8")
    meta, _ = parse_draft(text)
    idea = get_idea(meta.get("idea", ""))
    if idea["product"] != meta.get("product"):
        raise Problem(f"header says {meta.get('product')} but {idea['id']} belongs to {idea['product']}")
    if path.parent.name != idea["id"]:
        raise Problem(f"put the draft in drafts/{idea['id']}/")
    blocks, warns = check(text, today)
    if blocks:
        raise Problem("not queued:\n  - " + "\n  - ".join(blocks))
    key, dest = piece_key(path), ROOT / "ready" / idea["id"] / path.name
    rows = [r for r in read_csv(PIECES, PIECE_COLS) if r["piece"] != key]
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, dest)
    row = dict.fromkeys(PIECE_COLS, "")
    row.update(piece=key, idea=idea["id"], channel=meta.get("channel", ""), state="ready",
               file=str(dest.relative_to(ROOT)), checked_on=str(today or dt.date.today()))
    write_csv(PIECES, PIECE_COLS, rows + [row])
    return key, warns


def move_piece(key, state, by, url="", today=None):
    if not by.strip():
        raise Problem("a named person is required")
    today, rows = today or dt.date.today(), read_csv(PIECES, PIECE_COLS)
    row = next((r for r in rows if r["piece"] == key), None)
    if not row:
        raise Problem(f"no piece '{key}'. Queue it with 'ready' first.")
    if state == "approved":
        blocks, _ = check((ROOT / row["file"]).read_text(encoding="utf-8"), today)
        if blocks:
            raise Problem("no longer passes:\n  - " + "\n  - ".join(blocks))
        row.update(state="approved", approved_by=by, approved_on=str(today))
    else:
        if row["state"] != "approved":
            raise Problem(f"'{key}' is {row['state']}, not approved")
        meta, _ = parse_draft((ROOT / row["file"]).read_text(encoding="utf-8"))
        if meta.get("not_before") and today < day(meta["not_before"], "not_before"):
            raise Problem(f"'{key}' must not go out before {meta['not_before']}")
        ideas, limit = read_csv(IDEAS, IDEA_COLS), load("decisions.json")["max_live_ideas"]
        running = [i["id"] for i in ideas if i["status"] in RUNNING]
        if row["idea"] not in running and len(running) >= limit:
            raise Problem(f"{len(running)} ideas are live and the limit is {limit}. Decide on one first: {', '.join(running)}")
        mine = next((i for i in ideas if i["id"] == row["idea"]), None)
        if mine and not (mine["target_metric"] and mine["target_value"] and mine["decide_by"]):
            raise Problem(f"{row['idea']} has no target or no decision date. Set them before launch, for example: "
                          f"me.py idea set {row['idea']} target_metric=qualified_leads target_value=5 decide_by={today + dt.timedelta(days=28)}")
        if not url and row["channel"] not in NO_URL:
            raise Problem(f"a {row['channel'] or 'piece'} that is live has an address: add --url")
        row.update(state="live", live_url=url, live_on=str(today))
        for i in ideas:
            if i["id"] == row["idea"] and i["status"] in ("proposed", "planned"):
                i["status"], i["start"] = "live", i["start"] or str(today)
        write_csv(IDEAS, IDEA_COLS, ideas)
    write_csv(PIECES, PIECE_COLS, rows)


def decide(idea_id, answer, by, why, today=None):
    """Keep, change or stop. A stopped idea is also written to brain/failed.md, so nobody repeats it by accident."""
    today, rows = today or dt.date.today(), read_csv(IDEAS, IDEA_COLS)
    row = next((r for r in rows if r["id"] == idea_id), None)
    if not row:
        raise Problem(f"no idea '{idea_id}'")
    if not by.strip() or not why.strip():
        raise Problem("a decision needs a named person and a reason")
    row["status"] = DECISIONS[answer]
    row["note"] = f"{today} {answer} ({by}): {why}" + (f" | {row['note']}" if row["note"] else "")
    write_csv(IDEAS, IDEA_COLS, rows)
    if answer == "stop":
        with (ROOT / "brain/failed.md").open("a", encoding="utf-8") as f:
            f.write(f"| {today} | {idea_id} {row['name']} | {why.replace('|', '/')} | {by} |\n")


# ---------------------------------------------------------------- results
def read_results(path):
    ids, products, out = {r["id"]: r["product"] for r in read_csv(IDEAS, IDEA_COLS)}, load("products.json"), []
    for n, r in enumerate(read_csv(path, RESULT_COLS), 2):
        where = f"{path.name} line {n}"
        a, b = day(r["date_from"], where), day(r["date_to"], where)
        if b < a:
            raise Problem(f"{where}: the period ends before it starts")
        if r["product"] not in products:
            raise Problem(f"{where}: unknown product '{r['product']}'")
        if r["metric"] not in METRICS:
            raise Problem(f"{where}: unknown metric '{r['metric']}'. Allowed: {', '.join(METRICS)}")
        idea = r["idea"] or "unknown"
        if idea != "unknown" and idea not in ids:
            raise Problem(f"{where}: idea '{idea}' is not registered. Leave it empty if you do not know.")
        if idea != "unknown" and ids[idea] != r["product"]:
            raise Problem(f"{where}: {idea} belongs to {ids[idea]}, not {r['product']}")
        if not r["source"]:
            raise Problem(f"{where}: every number needs a source")
        try:
            value = float(r["value"])
        except ValueError:
            raise Problem(f"{where}: '{r['value']}' is not a number")
        out.append({**r, "idea": idea, "value": value})
    return out


def build():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute(f"CREATE TABLE ideas ({','.join(IDEA_COLS)})")
    db.executemany(f"INSERT INTO ideas VALUES ({','.join('?' * len(IDEA_COLS))})",
                   [[r[c] for c in IDEA_COLS] for r in read_csv(IDEAS, IDEA_COLS)])
    db.execute(f"CREATE TABLE pieces ({','.join(PIECE_COLS)})")
    db.executemany(f"INSERT INTO pieces VALUES ({','.join('?' * len(PIECE_COLS))})",
                   [[r[c] for c in PIECE_COLS] for r in read_csv(PIECES, PIECE_COLS)])
    db.execute("CREATE TABLE results (date_from,date_to,product,idea,channel,metric,value REAL,source,note)")
    keys = set()
    for f in sorted((ROOT / "results").glob("*.csv")):
        for r in read_results(f):
            key = tuple(r[c] for c in RESULT_COLS[:6]) + (r["source"],)
            if key in keys:
                raise Problem(f"{f.name}: the same number is entered twice ({', '.join(map(str, key[:6]))})")
            keys.add(key)
            db.execute("INSERT INTO results VALUES (?,?,?,?,?,?,?,?,?)", [r[c] for c in RESULT_COLS])
    db.commit()
    out = ROOT / "marketing.db"
    out.unlink(missing_ok=True)
    disk = sqlite3.connect(out)
    db.backup(disk)
    disk.close()
    return db


def total(db, metric, product=None, idea=None, since=None, until=None):
    q, a = "SELECT SUM(value) FROM results WHERE metric=?", [metric]
    for clause, v in (("product=?", product), ("idea=?", idea), ("date_from>=?", since), ("date_to<=?", until)):
        if v:
            q, a = q + " AND " + clause, a + [str(v)]
    return db.execute(q, a).fetchone()[0]


def verdict(db, idea, rules, today):
    """What the written rules say about one idea. A person decides."""
    kpi = idea["target_metric"]
    got = (total(db, kpi, idea=idea["id"]) or 0) if kpi else 0
    spend = total(db, "spend", idea=idea["id"]) or 0
    cap = rules["max_spend_without_result"]
    target = float(idea["target_value"]) if idea["target_value"] else None
    if idea["status"] in ("stopped", "keep"):
        return {"stopped": "stopped", "keep": "kept"}[idea["status"]]
    if spend and not got and cap is not None and spend >= cap:
        return f"STOP SPEND: {rules['currency']} {spend:,.0f} and no {kpi or 'result'}"
    if target and got >= target:
        return f"KEEP: target reached ({got:g} of {target:g})"
    if idea["decide_by"] and day(idea["decide_by"]) <= today:
        return "DECIDE NOW: keep, change or stop"
    if not idea["quote"]:
        return "needs customer quotes"
    if idea["status"] in ("proposed", "planned"):
        return "ready to make" if idea["proof"] else "needs proof"
    if idea["start"] and (today - day(idea["start"])).days < rules["min_days_live"]:
        return f"wait: live less than {rules['min_days_live']} days"
    return "running"


def fmt(v):
    return "–" if v is None else f"{v:,.0f}"


def board(db, today, product=None):
    rules = load("decisions.json")
    lines = [f"| Idea | Name | Status | Score | Result and target | Forms sent | Spend {rules['currency']} | Decide by | The rules say |",
             "|---|---|---|---|---|---|---|---|---|"]
    for i in db.execute("SELECT * FROM ideas ORDER BY product, id"):
        if product and i["product"] != product:
            continue
        t = lambda m: fmt(total(db, m, idea=i["id"]))
        kpi = i["target_metric"]
        goal = f"{total(db, kpi, idea=i['id']) or 0:g} of {i['target_value']} {kpi.replace('_', ' ')}" if kpi and i["target_value"] else "not set"
        lines.append(f"| {i['id']} | {i['name']} | {i['status']} | {score(i) or '–'} | {goal} | {t('form_submits')} | "
                     f"{t('spend')} | {i['decide_by'] or 'not set'} | {verdict(db, i, rules, today)} |")
    return "\n".join(lines)


def memo(db, today):
    products, rules = load("products.json"), load("decisions.json")
    ideas = db.execute("SELECT * FROM ideas").fetchall()
    pieces = db.execute("SELECT * FROM pieces").fetchall()
    out = [f"# Marketing memo, {today.strftime('%A')} {today.day} {today.strftime('%B %Y')}", "", "## Goals", "",
           "| Product | What counts | Target | So far | Needed per week |", "|---|---|---|---|---|"]
    for k, p in products.items():
        since = rules["count_targets_from"]
        got = total(db, p["kpi"], product=k, since=since) if p["kpi"] else None
        need = "–"
        if p["target"]:
            weeks = max((day(p["target_by"]) - max(today, day(since))).days / 7, 0)
            left = max(p["target"] - (got or 0), 0)
            need = "reached" if not left else (f"{left / weeks:.1f}" if weeks else "date passed")
        goal = f"{p['target']} by {p['target_by']}" if p["target"] else "no number set"
        out.append(f"| {p['name']} | {p['kpi_label']} | {goal} | {'not measured' if got is None else fmt(got)} | {need} |")
    period = db.execute("SELECT date_from, date_to FROM results WHERE metric='visits' ORDER BY date_to DESC, date_from DESC LIMIT 1").fetchone()
    out += ["", "## Latest traffic", ""]
    if period:
        a, b = period["date_from"], period["date_to"]
        out += [f"Visits from {a} to {b}.", "",
                "| Product | Visits | With an idea ID | Forms sent |", "|---|---|---|---|"]
        val = lambda m, k, extra="": db.execute(
            f"SELECT SUM(value) FROM results WHERE metric=? AND product=? AND date_from=? AND date_to=? {extra}", (m, k, a, b)).fetchone()[0]
        sums = [0, 0, 0]
        for k, p in products.items():
            v = val("visits", k)
            if v is None:
                out.append(f"| {p['name']} | not tracked | – | – |")
                continue
            known, forms = val("visits", k, "AND idea<>'unknown'") or 0, val("form_submits", k) or 0
            sums = [x + y for x, y in zip(sums, (v, known, forms))]
            out.append(f"| {p['name']} | {fmt(v)} | {fmt(known)} | {fmt(forms)} |")
        out += [f"| **All** | **{fmt(sums[0])}** | **{fmt(sums[1])}** | **{fmt(sums[2])}** |", "",
                f"Traced to an idea: {sums[1] / sums[0]:.0%} of visits." if sums[0] else ""]
    else:
        out.append("No results imported yet.")
    out += ["", "## Ideas", "", board(db, today), "", "## Waiting for a person", ""]
    waiting = [p for p in pieces if p["state"] == "ready"]
    out += [f"- `{p['piece']}` ({p['channel']}) in `{p['file']}`" for p in waiting] or ["Nothing."]
    soon = [i for i in ideas if i["decide_by"] and i["status"] not in ("stopped", "keep") and (day(i["decide_by"]) - today).days <= 14]
    out += ["", "## Decisions due in 14 days", ""] + ([f"- {i['id']} {i['name']}: {i['decide_by']}" for i in soon] or ["None."])
    live, limit = [i for i in ideas if i["status"] in RUNNING], rules["max_live_ideas"]
    out += ["", "## Checks", "",
            f"- Live ideas: {len(live)} of at most {limit}." + (" **Over the limit: stop one before starting another.**" if len(live) > limit else ""),
            f"- Ideas without a customer quote: {sum(not i['quote'] for i in ideas)} of {len(ideas)}.",
            f"- Ideas without a named owner: {sum(not i['owner'] for i in ideas)} of {len(ideas)}."]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start"); s.add_argument("--name", required=True); s.add_argument("--site", required=True)
    for x in ("owner", "buyers", "currency", "kpi", "target", "target-by"):
        s.add_argument("--" + x, default="")
    s = sub.add_parser("idea").add_subparsers(dest="action", required=True)
    e = s.add_parser("set"); e.add_argument("idea"); e.add_argument("fields", nargs="+", metavar="field=value")
    s = s.add_parser("new"); s.add_argument("--product", required=True); s.add_argument("--name", required=True); s.add_argument("--owner", default=""); s.add_argument("--decide-by", default=""); s.add_argument("--source", default="")
    s = sub.add_parser("score"); s.add_argument("idea")
    for x in ("heard", "provable", "new"):
        s.add_argument("--" + x, type=int)
    s = sub.add_parser("link"); s.add_argument("idea"); s.add_argument("url"); s.add_argument("--source", required=True)
    s.add_argument("--medium", required=True); s.add_argument("--piece", default="")
    s = sub.add_parser("check"); s.add_argument("file"); s.add_argument("--product"); s.add_argument("--channel")
    s = sub.add_parser("ready"); s.add_argument("file")
    s = sub.add_parser("approve"); s.add_argument("piece"); s.add_argument("--by", required=True)
    s = sub.add_parser("live"); s.add_argument("piece"); s.add_argument("--url", default=""); s.add_argument("--by", required=True)
    s = sub.add_parser("decide"); s.add_argument("idea"); s.add_argument("answer", choices=list(DECISIONS))
    s.add_argument("--by", required=True); s.add_argument("--why", required=True)
    s = sub.add_parser("import"); s.add_argument("file")
    s = sub.add_parser("board"); s.add_argument("--product")
    s = sub.add_parser("memo"); s.add_argument("--date")
    a, today = ap.parse_args(argv), dt.date.today()
    try:
        if a.cmd == "start":
            key = start(a.name, a.site, a.owner, a.buyers, a.currency, a.kpi, a.target, a.target_by, today)
            print(f"{key} is ready. The example is in example/. Next: fill brain/products/{key}.md")
        elif a.cmd == "idea" and a.action == "set":
            idea_set(a.idea, a.fields); print(f"{a.idea} saved")
        elif a.cmd == "idea":
            print(idea_new(a.product, a.name, a.owner, a.decide_by, a.source))
        elif a.cmd == "score":
            print(set_score(a.idea, a.heard, a.provable, a.new) or "not complete yet")
        elif a.cmd == "link":
            print(make_link(a.idea, a.url, a.source, a.medium, a.piece))
        elif a.cmd == "check":
            text = sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8")
            blocks, warns = check(text, today, a.product, a.channel)
            for b in blocks:
                print("BLOCK  " + b)
            for w in warns:
                print("LOOK   " + w)
            print("fails" if blocks else "passes")
            return 1 if blocks else 0
        elif a.cmd == "ready":
            key, warns = queue(a.file, today)
            print(f"{key} is waiting for a person" + "".join(f"\nLOOK   {w}" for w in warns))
        elif a.cmd == "approve":
            move_piece(a.piece, "approved", a.by, today=today); print(f"{a.piece} approved by {a.by}")
        elif a.cmd == "live":
            move_piece(a.piece, "live", a.by, a.url, today); print(f"{a.piece} is live")
        elif a.cmd == "decide":
            decide(a.idea, a.answer, a.by, a.why, today); print(f"{a.idea}: {a.answer}, decided by {a.by}")
        elif a.cmd == "import":
            path = Path(a.file).resolve()
            if path.parent != ROOT / "results":
                raise Problem("save results files in results/")
            n = len(read_results(path)); build(); print(f"{n} numbers read from {path.name}; marketing.db rebuilt")
        elif a.cmd == "board":
            print(board(build(), today, a.product))
        elif a.cmd == "memo":
            d = day(a.date) if a.date else today
            text, path = memo(build(), d), ROOT / "reports" / f"{d}-memo.md"
            if path.exists():
                raise Problem(f"{path.name} exists already; it may hold notes. Move it or pass --date.")
            path.write_text(text, encoding="utf-8"); print(path.relative_to(ROOT))
    except (Problem, FileNotFoundError) as e:
        print(f"Stopped: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
