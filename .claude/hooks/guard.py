#!/usr/bin/env python3
"""Limits in code. Runs before every tool call (and after a draft is saved).

before: connector tools that send, publish, spend or delete are refused; other connector writes ask the person;
        changes to brain/, rules/, the hook and approvals ask the person.
after:  every saved draft goes through the claim check, and Claude is told what to fix.
Anything this script cannot read is treated as "ask", never as "go".
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
READ = re.compile(r"^(get|list|search|find|fetch|read|query|lookup|view|describe|check|match|validate|estimate|run_report|run_realtime|"
                  r"run_funnel|run_conversions|executecoql|domain|keyword|page|serp|site_audit|backlinks?|brand_(vis|cit|prompt)|competitors|"
                  r"content_ideas|google_suggestions|seo_opp|project_|traffic|user_limits|linking|anchor|guide|notion-(get|fetch|search|query|list|memory-search|view)|"
                  r"navigate|tabs_|preview_|resize_|outlook_(email|calendar)_search|outlook_find|sharepoint_(search|find|folder_search)|chat_message_search|teams_list|whoami)", re.I)
MOVE = re.compile(r"(send|publish|approve|launch|enable|activate|purchase|payment|pay_|_pay|spend|delete|remove|trash|unshare|share_file|"
                  r"forward|reply_channel|add_contact_ids|respond_to_event|create_event|calendar-create|calendar-cancel|merge|"
                  r"set_vacation|create_filter|run_now|bulk_create|autofill)", re.I)
GUARDED = ("brain", "rules", ".claude")
NET = re.compile(r"(?:^|[|;&(`]|\$\()\s*(?:sudo\s+|env\s+|xargs\s+)*(curl|wget|http|https|sendmail|mail|msmtp|gh|glab|wp|clay|wrangler|cf|n8n|osascript|ssh|scp|rsync)\s", re.M)
OWN_UI = ("mcp__ccd_", "mcp__visualize__")
NET_READ = re.compile(r"^\s*(curl|wget)\s+(?!.*(\s-X|\s--request|\s-d\b|\s--data|\s-F\b|\s--form|\s-T\b|\s--upload|\s--post|\s--json|[|;&]))", re.S)


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


def inside(path):
    try:
        return Path(path if Path(path).is_absolute() else ROOT / path).resolve().relative_to(ROOT).parts
    except ValueError:
        return ()


def before(tool, args):
    if tool.startswith("mcp__"):
        name = tool.split("__")[-1]
        if tool.startswith(OWN_UI):
            return
        if tool.startswith("mcp__claude-artifacts__publish"):
            decide("ask", "This publishes a page to your claude.ai account. New pages start private.")
        if MOVE.search(name) and not re.match(r"(get|list|search|read)[_-]", name, re.I):
            decide("deny", f"'{name}' sends, publishes, spends or deletes. In this kit a person does that. "
                           "Put the piece in the queue with 'me.py ready' and say who has to act.")
        if READ.search(name):
            return
        decide("ask", f"'{name}' may change something outside this folder.")
    if tool in ("Write", "Edit", "NotebookEdit"):
        parts = inside(args.get("file_path") or args.get("notebook_path") or "")
        if parts and parts[0] in GUARDED and parts[:2] != ("brain", "suggestions") and parts[:2] != ("brain", "quotes"):
            decide("ask", "Only a person saves changes to the brain, the rules and the limits. "
                          "Agents put proposals in brain/suggestions/.")
        if parts and (parts[0] == "ready" or parts[-1] == "pieces.csv"):
            decide("deny", "ready/ and pieces.csv are written by me.py only, so nothing skips the claim check.")
    if tool == "Bash":
        cmd = re.sub(r"\d?>+\s*/dev/null|\d>&\d", " ", args.get("command", ""))
        if re.search(r"me\.py[\"']?\s+(start|approve|live|decide)\b", cmd):
            decide("ask", "Replacing the example, approving, going live and keep, change or stop are a person's decisions.")
        if re.search(r"(>|\btee\b|\bsed\s+-i|\bmv\b|\bcp\b|\brm\b|\btouch\b|\bpython3?\s+-|\bperl\b|\btruncate\b)", cmd) and \
                re.search(r"(\bbrain/(?!suggestions|quotes)|\brules/|\.claude/|\bready/|pieces\.csv)", cmd):
            decide("ask", "This command may change the brain, the rules, the limits or the queue.")
        if NET.search(cmd) and not NET_READ.match(cmd):
            decide("ask", "This command may send something out.")


def after(tool, args):
    path = args.get("file_path", "")
    parts = inside(path)
    if tool not in ("Write", "Edit") or not parts or parts[0] != "drafts" or not path.endswith(".md"):
        return
    sys.path.insert(0, str(ROOT))
    import me
    blocks, warns = me.check(Path(path).read_text(encoding="utf-8"))
    if blocks:
        print("Claim check failed. Fix these in the draft:\n- " + "\n- ".join(blocks + warns), file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    try:
        data = json.load(sys.stdin)
        tool, args = data["tool_name"], data.get("tool_input") or {}
    except Exception:
        decide("ask", "The limits hook could not read this call.")
    if data.get("hook_event_name") == "PostToolUse":
        after(tool, args)
    else:
        try:
            before(tool, args)
        except SystemExit:
            raise
        except Exception as e:
            decide("ask", f"The limits hook failed ({type(e).__name__}).")
