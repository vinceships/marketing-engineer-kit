import datetime as dt, json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME))
import me

TODAY = dt.date(2027, 1, 4)
FILL = " This sentence only makes the message long enough to count as a real one for the length rule in the check, nothing more than that."


def draft(product, body, **meta):
    head = {"product": product, "channel": "linkedin", **meta}
    return "---\n" + "\n".join(f"{k}: {v}" for k, v in head.items()) + "\n---\n" + body


def blocked(product, body, **meta):
    return me.check(draft(product, body, **meta), TODAY)[0]


class YourRules(unittest.TestCase):
    """Your own sentences, from rules/never-say.json, against your own rules."""

    def test_sentences_you_must_never_publish(self):
        never = me.load("never-say.json")
        for product, p in me.load("products.json").items():
            if not p.get("shared"):
                self.assertTrue(never.get(product), f"add sentences for {product} to rules/never-say.json")
        for product, lines in never.items():
            for line in lines:
                with self.subTest(product=product, line=line):
                    self.assertTrue(blocked(product, line, sources="x", facts_checked=TODAY), "no rule in rules/claims.json stops this")


class Folder(unittest.TestCase):
    """Runs on a copy with its own ideas, so tests keep passing after you replace the example."""
    PRODUCTS = {"example-app": {"prefix": "ex", "name": "Example App", "sites": ["example.com"], "kpi": "qualified_leads", "kpi_label": "Qualified leads",
                                "target": 5, "target_by": "2027-02-15"},
                "other": {"prefix": "ot", "name": "Other", "sites": ["example.net"], "kpi": None, "kpi_label": "Not defined", "target": None, "target_by": None},
                "company": {"prefix": "co", "name": "Company", "sites": ["example.org"], "shared": True, "kpi": None, "kpi_label": "Not defined",
                            "target": None, "target_by": None}}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve() / "f"
        for d in ("rules", "ideas", "results", "drafts/ex-001", "ready", "reports", "brain/quotes"):
            (self.root / d).mkdir(parents=True)
        (self.root / "rules/products.json").write_text(json.dumps(self.PRODUCTS))
        (self.root / "rules/claims.json").write_text(json.dumps({"all": [{"re": "guarantee", "why": "promises a guarantee", "level": "block"}]}))
        (self.root / "rules/decisions.json").write_text(json.dumps({"currency": "USD", "max_live_ideas": 3, "min_days_live": 14,
                                                                    "max_spend_without_result": 500, "count_targets_from": "2027-01-01"}))
        (self.root / "brain/failed.md").write_text("# What failed\n")
        self.old = me.ROOT, me.IDEAS, me.PIECES
        me.ROOT, me.IDEAS, me.PIECES = self.root, self.root / "ideas/ideas.csv", self.root / "ideas/pieces.csv"
        me.write_csv(me.PIECES, me.PIECE_COLS, [])
        base = dict.fromkeys(me.IDEA_COLS, "")
        me.write_csv(me.IDEAS, me.IDEA_COLS, [
            {**base, "id": f"ex-00{n}", "product": "example-app", "name": f"Idea {n}", "status": s, "start": "2027-01-04" if s == "live" else "",
             "decide_by": "2027-01-29", "target_metric": "qualified_leads", "target_value": "5"}
            for n, s in enumerate(("proposed", "live", "live", "proposed"), 1)])

    def tearDown(self):
        me.ROOT, me.IDEAS, me.PIECES = self.old
        self.tmp.cleanup()

    def results(self, *rows):
        p = self.root / "results/w.csv"
        p.write_text(",".join(me.RESULT_COLS) + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
        return p

    def publish(self, idea, today=TODAY, **meta):
        p = self.root / f"drafts/{idea}/post.md"
        p.parent.mkdir(exist_ok=True)
        p.write_text(draft("example-app", "Count your empty slots.", idea=idea, **meta))
        key, _ = me.queue(p, today)
        me.move_piece(key, "approved", "Sam", today=today)
        me.move_piece(key, "live", "Sam", "https://example.com/x", today)


class Claims(Folder):
    """The rules every product shares, on a made-up product, so these pass whatever you sell."""

    def setUp(self):
        super().setUp()
        shared = json.loads((HOME / "rules/claims.json").read_text(encoding="utf-8"))["all"]
        (self.root / "rules/claims.json").write_text(json.dumps({"all": shared}))

    def test_plain_claims_pass(self):
        self.assertEqual(blocked("example-app", "Count last month's empty slots before you buy anything."), [])

    def test_speaking_for_a_market_needs_a_source(self):
        line = "Most companies lose a day a week to no-shows."
        self.assertTrue(blocked("example-app", line))
        self.assertEqual(blocked("example-app", line, sources="survey, link"), [])

    def test_figures_need_source_and_fresh_check(self):
        text = "Cuts no-shows by 40%."
        self.assertEqual(len(blocked("example-app", text)), 2)
        self.assertEqual(blocked("example-app", text, sources="own count", facts_checked="2027-01-02"), [])
        self.assertTrue(blocked("example-app", text, sources="own count", facts_checked="2026-11-01"))
        self.assertTrue(blocked("example-app", "The offer ended on 31 December 2026."))

    def test_messages(self):
        ok = dict(channel="outbound")
        self.assertEqual(blocked("example-app", "Hello [Name]." + FILL, **ok), [])
        self.assertTrue(blocked("example-app", "Too short.", **ok))
        self.assertTrue(blocked("example-app", "word " * 151, **ok))
        self.assertTrue(blocked("example-app", "Hello!" + FILL, **ok))
        self.assertTrue(blocked("example-app", "Hello." + FILL, incident_date="2026-12-20", **ok))
        self.assertEqual(blocked("example-app", "Hello." + FILL, incident_date="2026-11-20", **ok), [])

    def test_header_is_required(self):
        self.assertTrue(blocked("exmaple-app", "Hello"))
        self.assertIn("header", me.check("idea: ex-001\nproduct: example-app\nHello.", TODAY)[0][0])

    def test_link_address_is_not_a_claim(self):
        self.assertEqual(blocked("example-app", "See https://example.com/blog/100%25-guaranteed"), [])


class Start(Folder):
    def setUp(self):
        super().setUp()
        (self.root / "rules/never-say.json").write_text("{}")
        for f in ("drafts/ex-001/post.md", "brain/quotes/ex-001.md", "results/w.csv", "ideas/briefs/ex-001.md", "brain/products/example-app.md"):
            (self.root / f).parent.mkdir(parents=True, exist_ok=True)
            (self.root / f).write_text("made up")

    def test_the_example_moves_aside_and_the_folder_works(self):
        key = me.start("Zürich Räder", "https://www.example.net/hire", "Sam", "hotels, hosts", "chf", "qualified_leads", "10", "2027-03-31", TODAY)
        self.assertEqual(key, "zurich-rader")
        for f in ("drafts/ex-001/post.md", "brain/quotes/ex-001.md", "results/w.csv", "ideas/ideas.csv", "brain/products/example-app.md", "rules/claims.json", "brain/failed.md"):
            self.assertTrue((self.root / "example" / f).is_file(), f)
        self.assertFalse((self.root / "drafts/ex-001").exists())
        self.assertEqual(me.load("products.json")[key]["sites"], ["example.net"])
        self.assertEqual(me.idea_new(key, "First"), "zu-001")
        self.assertIn("c=zu-001", me.make_link("zu-001", "https://example.net/", "linkedin", "social"))
        self.assertTrue(blocked(key, "Most hotels lose guests."))
        self.assertTrue(blocked(key, me.load("never-say.json")[key][0]))
        text = me.memo(me.build(), TODAY)
        self.assertIn("| Zürich Räder | Qualified leads | 10 by 2027-03-31 |", text)
        self.assertNotIn("Example App", text)
        with self.assertRaises(me.Problem):
            me.start("Again", "example.net")

    def test_no_number_yet(self):
        key = me.start("Bikes", "example.net", today=TODAY)
        self.assertIn("no number set", me.memo(me.build(), TODAY))
        self.assertIsNone(me.load("products.json")[key]["target"])

    def test_wrong_answers_change_nothing(self):
        for args in [dict(name="!!", site="example.net"), dict(name="Bikes", site="not a site"), dict(name="Bikes", site="example.net", kpi="likes"),
                     dict(name="Bikes", site="example.net", target="10"),
                     dict(name="Bikes", site="example.net", kpi="signups", target="many", target_by="2027-03-31")]:
            with self.subTest(args=args), self.assertRaises(me.Problem):
                me.start(**args)
        self.assertIn("example-app", me.load("products.json"))
        self.assertTrue((self.root / "drafts/ex-001/post.md").is_file())


class Links(Folder):
    U = "https://example.com/demo?utm_source=old&x=1"

    def test_link(self):
        self.assertEqual(me.make_link("ex-001", self.U, "LinkedIn", "social", "post-1"),
                         "https://example.com/demo?x=1&utm_source=linkedin&utm_medium=social&utm_campaign=ex-001&utm_content=post-1&c=ex-001")
        self.assertIn("c=ex-001", me.make_link("ex-001", "https://example.org/", "linkedin", "social"))  # a shared site takes any idea

    def test_refusals(self):
        for args in [("ex-999", self.U, "linkedin", "social"), ("ex-001", "https://example.net/", "linkedin", "social"),
                     ("ex-001", "https://evil-example.com/", "linkedin", "social"), ("ex-001", "http://example.com/", "linkedin", "social"),
                     ("ex-001", self.U, "website", "social"), ("ex-001", self.U, "example.org", "referral"),
                     ("ex-001", self.U, "linkedin", "blog"), ("ex-001", self.U, "my post", "social")]:
            with self.subTest(args=args), self.assertRaises(me.Problem):
                me.make_link(*args)


class Flow(Folder):
    def test_new_id_and_score(self):
        self.assertEqual(me.idea_new("example-app", "Test"), "ex-005")
        self.assertEqual(me.idea_new("other", "Test"), "ot-001")
        with self.assertRaises(me.Problem):
            me.set_score("ex-001", 5, 5, 5)
        (self.root / "brain/quotes/ex-001.md").write_text("q")
        rows = me.read_csv(me.IDEAS, me.IDEA_COLS)
        rows[0]["quote"] = "brain/quotes/ex-001.md"
        me.write_csv(me.IDEAS, me.IDEA_COLS, rows)
        self.assertEqual(me.set_score("ex-001", 5, 4, 3), 60)

    def test_set_fields(self):
        me.idea_set("ex-004", ["target_metric=signups", "target_value=20", "decide_by=2027-02-01", "owner=Sam"])
        self.assertEqual(me.get_idea("ex-004")["target_value"], "20")
        for bad in ("status=live", "target_metric=likes", "target_value=many", "quote=brain/quotes/none.md", "decide_by=soon"):
            with self.subTest(bad=bad), self.assertRaises(me.Problem):
                me.idea_set("ex-004", [bad])

    def test_only_calls_and_events_go_live_without_an_address(self):
        for channel, ok in (("sales-call", True), ("linkedin", False)):
            p = self.root / f"drafts/ex-001/{channel}.md"
            p.write_text(draft("example-app", "How many slots stayed empty last month?", idea="ex-001", channel=channel))
            key, _ = me.queue(p, TODAY)
            me.move_piece(key, "approved", "Sam", today=TODAY)
            if ok:
                me.move_piece(key, "live", "Sam", "", TODAY)
            else:
                with self.assertRaises(me.Problem):
                    me.move_piece(key, "live", "Sam", "", TODAY)

    def test_no_launch_without_a_target(self):
        me.write_csv(me.IDEAS, me.IDEA_COLS, [{**r, "target_value": "" if r["id"] == "ex-001" else r["target_value"]} for r in me.read_csv(me.IDEAS, me.IDEA_COLS)])
        with self.assertRaisesRegex(me.Problem, "no target"):
            self.publish("ex-001")
        me.idea_set("ex-001", ["target_value=5"])
        self.publish("ex-001")

    def test_draft_to_live(self):
        p = self.root / "drafts/ex-001/post.md"
        p.write_text(draft("example-app", "Guaranteed full.", idea="ex-001"))
        with self.assertRaises(me.Problem):
            me.queue(p, TODAY)
        p.write_text(draft("example-app", "Count your empty slots.", idea="ex-001", not_before="2027-01-06"))
        key, _ = me.queue(p, TODAY)
        with self.assertRaises(me.Problem):
            me.move_piece(key, "live", "Sam", "https://x", TODAY)       # nobody approved it
        with self.assertRaises(me.Problem):
            me.move_piece(key, "approved", " ", today=TODAY)            # no name
        me.move_piece(key, "approved", "Sam", today=TODAY)
        with self.assertRaises(me.Problem):
            me.move_piece(key, "live", "Sam", "https://x", TODAY)       # too early
        me.move_piece(key, "live", "Sam", "https://x", dt.date(2027, 1, 6))
        self.assertEqual((me.get_idea("ex-001")["status"], me.get_idea("ex-001")["start"]), ("live", "2027-01-06"))

    def test_a_changed_file_is_checked_again_at_approval(self):
        p = self.root / "drafts/ex-001/post.md"
        p.write_text(draft("example-app", "Count your empty slots.", idea="ex-001"))
        key, _ = me.queue(p, TODAY)
        (self.root / "ready/ex-001/post.md").write_text(draft("example-app", "Guaranteed full.", idea="ex-001"))
        with self.assertRaises(me.Problem):
            me.move_piece(key, "approved", "Sam", today=TODAY)

    def test_fourth_live_idea_waits_for_a_decision(self):
        self.publish("ex-001")
        with self.assertRaisesRegex(me.Problem, "limit is 3"):
            self.publish("ex-004")
        me.decide("ex-002", "stop", "Sam", "nobody answered", TODAY)
        self.publish("ex-004")
        self.assertEqual(me.get_idea("ex-004")["status"], "live")
        self.assertIn("ex-002 Idea 2 | nobody answered | Sam", (self.root / "brain/failed.md").read_text())

    def test_decision_needs_name_and_reason(self):
        for by, why in ((" ", "x"), ("Sam", " ")):
            with self.assertRaises(me.Problem):
                me.decide("ex-002", "keep", by, why, TODAY)


class Results(Folder):
    def test_refusals(self):
        for row in ["2027-01-04,2027-01-10,example-app,ex-999,all,visits,5,GA,", "2027-01-04,2027-01-10,other,ex-001,all,visits,5,GA,",
                    "2027-01-04,2027-01-10,example-app,,all,likes,5,GA,", "2027-01-04,2027-01-10,example-app,,all,visits,many,GA,",
                    "2027-01-04,2027-01-10,example-app,,all,visits,5,,", "2027-01-10,2027-01-04,example-app,,all,visits,5,GA,"]:
            with self.subTest(row=row), self.assertRaises(me.Problem):
                me.read_results(self.results(row))
        row = "2027-01-04,2027-01-10,example-app,,all,visits,5,GA,"
        self.results(row, row)
        with self.assertRaises(me.Problem):
            me.build()

    def test_memo_counts(self):
        self.results("2026-12-01,2026-12-29,example-app,,all,qualified_leads,9,CRM,", "2027-01-04,2027-01-10,example-app,,all,visits,30,GA,",
                     "2027-01-04,2027-01-10,example-app,ex-002,linkedin,visits,10,GA,", "2027-01-04,2027-01-10,example-app,ex-002,all,qualified_leads,3,CRM,")
        text = me.memo(me.build(), dt.date(2027, 1, 11))
        self.assertIn("| Example App | Qualified leads | 5 by 2027-02-15 | 3 | 0.4 |", text)
        self.assertIn("| Example App | 40 | 10 |", text)
        self.assertIn("Traced to an idea: 25% of visits.", text)
        self.assertIn("| Other | not tracked |", text)
        self.assertIn("| ex-002 | Idea 2 | live | – | 3 of 5 qualified leads |", text)

    def test_verdicts(self):
        self.results("2027-01-04,2027-01-10,example-app,ex-002,all,qualified_leads,5,CRM,", "2027-01-04,2027-01-10,example-app,ex-003,all,spend,900,CRM,")
        db, rules = me.build(), me.load("decisions.json")
        get = lambda i, d=TODAY: me.verdict(db, db.execute("SELECT * FROM ideas WHERE id=?", (i,)).fetchone(), rules, d)
        self.assertTrue(get("ex-002").startswith("KEEP"))
        self.assertTrue(get("ex-003").startswith("STOP SPEND"))
        self.assertTrue(get("ex-003", dt.date(2027, 1, 29)).startswith(("DECIDE NOW", "STOP")))
        self.assertEqual(get("ex-004"), "needs customer quotes")


class Guard(unittest.TestCase):
    def run_hook(self, tool, args, event="PreToolUse"):
        r = subprocess.run([sys.executable, HOME / ".claude/hooks/guard.py"], text=True, capture_output=True,
                           input=json.dumps({"hook_event_name": event, "tool_name": tool, "tool_input": args}))
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout else ("fix" if r.returncode == 2 else "pass")

    def test_connectors(self):
        cases = {"outlook_send_mail": "deny", "teams_send_channel_message": "deny", "emailer_campaigns_approve": "deny",
                 "emailer_messages_send_now": "deny", "emailer_campaigns_add_contact_ids": "deny", "outlook_trash_thread": "deny",
                 "deleteRecords": "deny", "notion-delete-pages": "deny", "create_purchase_link": "deny", "share_file": "deny",
                 "createRecords": "ask", "notion-create-pages": "ask", "update_campaign": "ask", "outlook_create_draft": "ask", "computer": "ask",
                 "search_web_visits": "pass", "getFields": "pass", "notion-fetch": "pass", "domain_overview": "pass", "outlook_email_search": "pass"}
        for name, want in cases.items():
            with self.subTest(tool=name):
                self.assertEqual(self.run_hook(f"mcp__abc-123__{name}", {}), want)

    def test_files_and_shell(self):
        for path, want in {"brain/voice.md": "ask", "rules/claims.json": "ask", ".claude/settings.json": "ask", "ready/ex-001/x.md": "deny",
                           "ideas/pieces.csv": "deny", "brain/suggestions/a.md": "pass", "brain/quotes/ex-001.md": "pass", "drafts/ex-001/a.md": "pass"}.items():
            with self.subTest(path=path):
                self.assertEqual(self.run_hook("Write", {"file_path": str(HOME / path)}), want)
        for cmd, want in {"python3 me.py approve ex-001/x --by S": "ask", "python3 me.py decide ex-001 stop --by S --why x": "ask",
                          "python3 me.py start --name X --site x.com": "ask",
                          "echo x >> brain/voice.md": "ask", "sed -i '' s/a/b/ rules/claims.json": "ask", "curl -X POST https://example.com -d a=1": "ask",
                          "ls && gh pr merge 3": "ask", "curl -s https://example.com/": "pass", "python3 me.py board": "pass",
                          "cat brain/voice.md": "pass", "ls .claude/skills 2>/dev/null": "pass", "echo x > brain/voice.md 2>/dev/null": "ask"}.items():
            with self.subTest(cmd=cmd):
                self.assertEqual(self.run_hook("Bash", {"command": cmd}), want)

    def test_unreadable_input_asks(self):
        r = subprocess.run([sys.executable, HOME / ".claude/hooks/guard.py"], input="nonsense", text=True, capture_output=True)
        self.assertIn('"ask"', r.stdout)


class Shipped(unittest.TestCase):
    def test_everything_in_drafts_passes_today(self):
        for f in (HOME / "drafts").rglob("*.md"):
            with self.subTest(file=f.name):
                self.assertEqual(me.check(f.read_text(encoding="utf-8"))[0], [])


if __name__ == "__main__":
    unittest.main()
