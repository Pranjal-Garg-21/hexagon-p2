#!/usr/bin/env python3
"""Render REPORT.md to REPORT.pdf (stdlib markdown subset + headless Chrome). Usage: python scripts/render_report.py"""
import html, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = """
@page { size: A4; margin: 16mm 17mm; }
body { font-family: 'DejaVu Sans', Arial, sans-serif; font-size: 10.2pt; line-height: 1.38; color: #111; }
h1 { font-size: 16pt; margin: 0 0 4px; } h2 { font-size: 12pt; margin: 12px 0 4px; border-bottom: 1px solid #bbb; padding-bottom: 1px; }
p { margin: 4px 0 6px; text-align: left; }
table { border-collapse: collapse; margin: 4px 0 6px; font-size: 9.2pt; width: auto; }
th, td { border: 1px solid #999; padding: 1.5px 5px; vertical-align: top; } th { background: #eee; }
code { font-family: 'DejaVu Sans Mono', monospace; font-size: 9pt; background: #f2f2f2; padding: 0 2px; }
"""

def inline(t):
    codes = []
    t = re.sub(r"`([^`]+)`", lambda m: codes.append(m.group(1)) or f"\x00{len(codes)-1}\x00", t)
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<i>\1</i>", t)
    return re.sub(r"\x00(\d+)\x00", lambda m: f"<code>{html.escape(codes[int(m.group(1))], quote=False)}</code>", t)

def convert(md):
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("#"):
            n = len(ln) - len(ln.lstrip("#")); out.append(f"<h{n}>{inline(ln[n:].strip())}</h{n}>"); i += 1
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
            out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr>" +
                       "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:]) + "</table>")
        elif ln.strip():
            buf = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|")):
                buf.append(lines[i]); i += 1
            out.append(f"<p>{inline(' '.join(buf))}</p>")
        else:
            i += 1
    return "\n".join(out)

def main():
    src = ROOT / "REPORT.md"
    page = ROOT / "eval" / "results" / "_report.html"
    page.write_text(f"<!doctype html><meta charset='utf-8'><style>{CSS}</style>{convert(src.read_text())}")
    pdf = ROOT / "REPORT.pdf"
    subprocess.run(["google-chrome", "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", f"file://{page}"], check=True, capture_output=True)
    page.unlink()
    pages = [l for l in subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout.splitlines() if l.startswith("Pages")]
    print(pdf, pages[0])

if __name__ == "__main__":
    main()
