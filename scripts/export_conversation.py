#!/usr/bin/env python3
"""Turn a Claude Code session export into the submission's AI-conversation files, with secrets removed.

    python scripts/export_conversation.py ~/Downloads/session-export-XXXX.zip

Writes ai_conversation/claude_session_transcript_redacted.zip (complete raw transcript) and
ai_conversation/conversation.md (readable rendering), redacting API-key-shaped strings (nvapi-..., sk-..., ghp_...).
Refuses to finish if anything key-shaped survives. The original export is never modified: delete it yourself afterwards,
because it may contain live keys.
"""
import argparse, json, re, shutil, sys, tempfile, zipfile
from pathlib import Path

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)
from rag.config import ROOT

OUT_DIR = ROOT / "ai_conversation"
SECRET = re.compile(r"(nvapi-[A-Za-z0-9_-]+|sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})")
SYSTEM_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)


def clip(t: str, n: int) -> str:
    t = t.strip()
    return t if len(t) <= n else t[:n].rstrip() + f" ... [truncated, {len(t) - n} more characters; full text in the raw transcript]"


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(b["text"] for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def result_text(block) -> str:
    c = block.get("content")
    if isinstance(c, str):
        return c
    return "\n".join(x.get("text", "") for x in c or [] if isinstance(x, dict) and x.get("type") == "text") or "[non-text result]"


def render(records) -> str:
    out = ["# Full AI conversation (readable rendering)\n",
           "Rendered from the redacted raw transcript, which is the authoritative copy. Harness `<system-reminder>` blocks are omitted, "
           "hidden reasoning is not included, tool results are truncated, and API keys are redacted. Failed attempts and corrections are retained.\n",
           "---\n"]
    n_user = 0
    for r in records:
        kind = r.get("type")
        content = (r.get("message") or {}).get("content")
        if kind == "user":
            if isinstance(content, list) and content and all(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
                out += [f"> **tool result:** `{clip(result_text(b).replace(chr(10), ' / '), 420)}`\n" for b in content]
                continue
            text = SYSTEM_REMINDER.sub("", text_of(content)).strip()
            if text:
                n_user += 1
                out.append(f"\n## User (message {n_user})\n\n{text}\n")
        elif kind == "assistant":
            for b in content if isinstance(content, list) else []:
                if b.get("type") == "text" and b["text"].strip():
                    out.append(f"\n## Assistant\n\n{b['text'].strip()}\n")
                elif b.get("type") == "tool_use":
                    inp = b.get("input") or {}
                    desc = inp.get("description") or inp.get("command") or inp.get("file_path") or inp.get("query") or inp.get("url") or ""
                    out.append(f"\n*[tool call: `{b.get('name')}`: {clip(str(desc).replace(chr(10), ' '), 200)}]*\n")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export_zip", type=Path)
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "x"
        with zipfile.ZipFile(args.export_zip) as z:
            z.extractall(work)
        for f in work.rglob("*"):
            if f.is_file() and f.suffix in (".json", ".jsonl", ".md", ".txt"):
                f.write_text(SECRET.sub("[REDACTED-API-KEY]", f.read_text(errors="replace")))
        leaks = [f for f in work.rglob("*") if f.is_file() and SECRET.search(f.read_text(errors="replace"))]
        if leaks:
            sys.exit(f"refusing to write: secrets survived redaction in {leaks}")
        OUT_DIR.mkdir(exist_ok=True)
        records = [json.loads(l) for l in (work / "transcript.jsonl").read_text().splitlines() if l.strip()]
        md = render(records)
        if SECRET.search(md):
            sys.exit("refusing to write: secret in rendered markdown")
        (OUT_DIR / "conversation.md").write_text(md)
        archive = shutil.make_archive(str(OUT_DIR / "claude_session_transcript_redacted"), "zip", work)
    print(f"wrote {archive} and {OUT_DIR / 'conversation.md'}; delete the original export yourself: {args.export_zip}")


if __name__ == "__main__":
    main()
