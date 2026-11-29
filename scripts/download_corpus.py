#!/usr/bin/env python3
"""Download the NIST cybersecurity corpus (55 PDFs) used by the RAG project.

Standard library only. Usage:

    python scripts/download_corpus.py --check        # probe URLs, save nothing
    python scripts/download_corpus.py                # download everything missing
    python scripts/download_corpus.py --only 800-61r3 CSF-2.0
    python scripts/download_corpus.py --group C

NIST hosts publications under different paths depending on their age
(SpecialPublications/ for recent ones, Legacy/SP/ for older ones), and older
files use a different filename style. Each document therefore lists candidate
URLs that are tried in order; the first one returning a real PDF wins.

Output:
    data/raw_pdfs/<doc_id>.pdf
    data/manifest.json   (doc_id, title, group, source url, bytes, sha256)
"""
import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request

import _bootstrap  # noqa: F401  (puts the repo root on sys.path)
from rag.config import MANIFEST_PATH as MANIFEST, RAW_PDF_DIR as PDF_DIR

BASE = "https://nvlpubs.nist.gov/nistpubs"
USER_AGENT = "Mozilla/5.0 (research; RAG-assignment corpus downloader)"
MIN_BYTES = 50_000
DELAY_S = 1.0


def sp_urls(number):
    """Candidate URLs for SP 800-xx. `number` like '800-53r5' or '800-45ver2'."""
    modern = f"NIST.SP.{number}.pdf"
    legacy = f"nistspecialpublication{number}.pdf"
    return [
        f"{BASE}/SpecialPublications/{modern}",
        f"{BASE}/SpecialPublications/{legacy}",
        f"{BASE}/Legacy/SP/{legacy}",
        f"{BASE}/Legacy/SP/{modern}",
    ]


# (doc_id, group, title, candidate urls)
DOCS = [
    # A. Frameworks and risk governance
    ("CSF-2.0", "A", "NIST Cybersecurity Framework 2.0 (CSWP 29)", [f"{BASE}/CSWP/NIST.CSWP.29.pdf"]),
    ("800-37r2", "A", "SP 800-37r2 Risk Management Framework", sp_urls("800-37r2")),
    ("800-30r1", "A", "SP 800-30r1 Guide for Conducting Risk Assessments", sp_urls("800-30r1")),
    ("800-39", "A", "SP 800-39 Managing Information Security Risk", sp_urls("800-39")),
    ("800-18r1", "A", "SP 800-18r1 Developing Security Plans", sp_urls("800-18r1")),
    ("800-100", "A", "SP 800-100 Information Security Handbook for Managers", sp_urls("800-100")),
    ("800-12r1", "A", "SP 800-12r1 Introduction to Information Security", sp_urls("800-12r1")),
    ("800-160v1r1", "A", "SP 800-160v1r1 Engineering Trustworthy Secure Systems", sp_urls("800-160v1r1")),
    ("800-218", "A", "SP 800-218 Secure Software Development Framework", sp_urls("800-218")),
    ("IR-8286", "A", "IR 8286 Integrating Cybersecurity and ERM",
     [f"{BASE}/ir/2020/NIST.IR.8286.pdf"]),

    # B. Control catalogs and assessment
    ("800-53r5", "B", "SP 800-53r5 Security and Privacy Controls", sp_urls("800-53r5")),
    ("800-53B", "B", "SP 800-53B Control Baselines", sp_urls("800-53B")),
    ("800-53Ar5", "B", "SP 800-53Ar5 Assessing Security and Privacy Controls", sp_urls("800-53Ar5")),
    ("800-171r3", "B", "SP 800-171r3 Protecting CUI", sp_urls("800-171r3")),
    ("800-172", "B", "SP 800-172 Enhanced Security Requirements for CUI", sp_urls("800-172")),

    # C. Incident response, detection, recovery
    ("800-61r2", "C", "SP 800-61r2 Computer Security Incident Handling Guide", sp_urls("800-61r2")),
    ("800-61r3", "C", "SP 800-61r3 Incident Response Recommendations", sp_urls("800-61r3")),
    ("800-86", "C", "SP 800-86 Integrating Forensic Techniques into IR", sp_urls("800-86")),
    ("800-92", "C", "SP 800-92 Guide to Computer Security Log Management", sp_urls("800-92")),
    ("800-94", "C", "SP 800-94 Guide to Intrusion Detection and Prevention", sp_urls("800-94")),
    ("800-83r1", "C", "SP 800-83r1 Malware Incident Prevention and Handling", sp_urls("800-83r1")),
    ("800-150", "C", "SP 800-150 Cyber Threat Information Sharing", sp_urls("800-150")),
    ("800-184", "C", "SP 800-184 Cybersecurity Event Recovery", sp_urls("800-184")),
    ("800-34r1", "C", "SP 800-34r1 Contingency Planning Guide", sp_urls("800-34r1")),
    ("IR-8374", "C", "IR 8374 Ransomware Risk Management Profile",
     [f"{BASE}/ir/2022/NIST.IR.8374.pdf"]),

    # D. Vulnerability, testing, configuration
    ("800-115", "D", "SP 800-115 Technical Guide to Security Testing", sp_urls("800-115")),
    ("800-40r4", "D", "SP 800-40r4 Enterprise Patch Management", sp_urls("800-40r4")),
    ("800-128", "D", "SP 800-128 Security-Focused Configuration Management", sp_urls("800-128")),
    ("800-137", "D", "SP 800-137 Information Security Continuous Monitoring", sp_urls("800-137")),
    ("800-126r3", "D", "SP 800-126r3 SCAP 1.3 Technical Specification", sp_urls("800-126r3")),
    ("800-70r4", "D", "SP 800-70r4 National Checklist Program", sp_urls("800-70r4")),
    ("800-161r1", "D", "SP 800-161r1 Cybersecurity Supply Chain Risk Management", sp_urls("800-161r1")),

    # E. Identity, crypto, network
    ("800-63-3", "E", "SP 800-63-3 Digital Identity Guidelines", sp_urls("800-63-3")),
    ("800-63-4", "E", "SP 800-63-4 Digital Identity Guidelines", sp_urls("800-63-4")),
    ("800-207", "E", "SP 800-207 Zero Trust Architecture", sp_urls("800-207")),
    ("800-41r1", "E", "SP 800-41r1 Guidelines on Firewalls and Firewall Policy", sp_urls("800-41r1")),
    ("800-77r1", "E", "SP 800-77r1 Guide to IPsec VPNs", sp_urls("800-77r1")),
    ("800-52r2", "E", "SP 800-52r2 Guidelines for TLS Implementations", sp_urls("800-52r2")),
    ("800-57p1r5", "E", "SP 800-57 Part 1 r5 Key Management", sp_urls("800-57pt1r5")),
    ("800-88r1", "E", "SP 800-88r1 Guidelines for Media Sanitization", sp_urls("800-88r1")),
    ("800-111", "E", "SP 800-111 Storage Encryption Technologies", sp_urls("800-111")),
    ("800-81-2", "E", "SP 800-81-2 Secure DNS Deployment Guide", sp_urls("800-81-2")),
    ("800-45v2", "E", "SP 800-45 v2 Guidelines on Electronic Mail Security", sp_urls("800-45ver2")),
    ("800-46r2", "E", "SP 800-46r2 Telework, Remote Access, BYOD Security", sp_urls("800-46r2")),
    ("800-122", "E", "SP 800-122 Protecting Confidentiality of PII", sp_urls("800-122")),

    # F. Cloud, mobile, OT, emerging
    ("800-144", "F", "SP 800-144 Security and Privacy in Public Cloud", sp_urls("800-144")),
    ("800-146", "F", "SP 800-146 Cloud Computing Synopsis", sp_urls("800-146")),
    ("800-190", "F", "SP 800-190 Application Container Security", sp_urls("800-190")),
    ("800-204", "F", "SP 800-204 Security for Microservices-based Apps", sp_urls("800-204")),
    ("800-124r2", "F", "SP 800-124r2 Managing Mobile Device Security", sp_urls("800-124r2")),
    ("800-82r3", "F", "SP 800-82r3 Guide to OT Security", sp_urls("800-82r3")),
    ("IR-8259", "F", "IR 8259 IoT Device Manufacturer Cybersecurity Activities",
     [f"{BASE}/ir/2020/NIST.IR.8259.pdf", f"{BASE}/ir/2020/NIST.IR.8259-draft.pdf"]),
    ("AI-100-1", "F", "AI 100-1 AI Risk Management Framework 1.0", [f"{BASE}/ai/NIST.AI.100-1.pdf"]),
    ("AI-100-2e2025", "F", "AI 100-2 E2025 Adversarial Machine Learning",
     [f"{BASE}/ai/NIST.AI.100-2e2025.pdf"]),
    ("FIPS-203", "F", "FIPS 203 ML-KEM (post-quantum key encapsulation)",
     [f"{BASE}/FIPS/NIST.FIPS.203.pdf"]),
]


def _open(url, method="GET", headers=None):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT, **(headers or {})})
    return urllib.request.urlopen(req, timeout=60)


def probe(url):
    """True if the URL serves a PDF. Reads only the first bytes."""
    try:
        with _open(url, headers={"Range": "bytes=0-7"}) as r:
            return r.read(5) == b"%PDF-"
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return False


def fetch(url):
    """Return PDF bytes or None."""
    try:
        with _open(url) as r:
            data = r.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return None
    if not data.startswith(b"%PDF-") or len(data) < MIN_BYTES:
        return None
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="probe URLs only; download nothing")
    ap.add_argument("--only", nargs="+", metavar="DOC_ID", help="restrict to these doc ids")
    ap.add_argument("--group", help="restrict to one group letter (A-F)")
    ap.add_argument("--force", action="store_true", help="re-download files that already exist")
    args = ap.parse_args()

    docs = DOCS
    if args.only:
        docs = [d for d in docs if d[0] in args.only]
    if args.group:
        docs = [d for d in docs if d[1] == args.group.upper()]
    if not docs:
        sys.exit("no documents selected")

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {}
    if MANIFEST.exists():
        manifest = {m["doc_id"]: m for m in json.loads(MANIFEST.read_text())}

    failed = []
    for doc_id, group, title, urls in docs:
        dest = PDF_DIR / f"{doc_id}.pdf"
        if dest.exists() and not args.force and not args.check:
            print(f"[skip] {doc_id} (exists)")
            continue

        hit = None
        data = None
        for url in dict.fromkeys(urls):
            if args.check:
                if probe(url):
                    hit = url
                    break
            else:
                data = fetch(url)
                if data:
                    hit = url
                    break
            time.sleep(0.3)

        if not hit:
            print(f"[FAIL] {doc_id}: no candidate URL returned a PDF")
            failed.append(doc_id)
            continue

        if args.check:
            print(f"[ ok ] {doc_id}: {hit}")
        else:
            dest.write_bytes(data)
            manifest[doc_id] = {
                "doc_id": doc_id,
                "group": group,
                "title": title,
                "url": hit,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            print(f"[done] {doc_id}: {len(data) / 1e6:.1f} MB  <- {hit}")
        time.sleep(DELAY_S)

    if not args.check:
        MANIFEST.write_text(json.dumps(sorted(manifest.values(), key=lambda m: m["doc_id"]), indent=2))

    print(f"\n{len(docs) - len(failed)}/{len(docs)} resolved; failed: {failed or 'none'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
