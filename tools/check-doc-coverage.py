"""Check that every sentence of each content doc (content/docs/*.md) appears on its page.

    python tools/check-doc-coverage.py
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP = {"family": "family-dentistry", "preventive": "preventative-care-dental-check", "emergency": "emergencies", "gum": "gum-care",
       "rootcanal": "root-canal-therapy", "laser": "laser-treatment", "restorative": "restorative-treatment", "implants": "dental-implants",
       "crowns": "dental-crowns-bridges", "dentures": "dentures", "appliances": "prosthetics-and-appliances", "whitening": "teeth-whitening",
       "about": "about", "newpatients": "new-patients", "cdcp": "canadiandentalcareplan"}
# Left out on purpose (user decisions, 8 Dec 2026): "Gum Specialist" wording, and bios of staff who have left.
SKIP_TEXT = {"gum": ["Gum Specialist"],
             # Feedback QC, 12 Dec 2026: no cosmetic work besides whitening (client PDF, P2)
             "newpatients": ["dentures, and veneers"]}
DEPARTED = ["Aya Al Rafea", "Cali VanBommel", "James Stemp", "Sophie Zegers"]
# Feedback QC, 12 Dec 2026: these draft bios are replaced on /about by the client's own bios (Team Bios.doc)
SUPERSEDED = ["Steven MacHardy", "Heather Brulotte", "Myranda Deml", "Cynthia Lope", "Jessica Wilton"]


def norm(s):
    s = html.unescape(s)
    s = re.sub(r"\\(.)", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    for a, b in (("**", ""), ("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2013", "-"), ("\u2014", "-"), ("\u00a0", " ")):
        s = s.replace(a, b)
    s = re.sub(r"^\s*(#+|[*-]\s)", "", s)
    # Punctuation that only joins a label to its text ("Label: text", "Name | Role", "Button | Button")
    # can become a heading + paragraph or two buttons on the page, so it is ignored here.
    s = re.sub(r"\s*[:|]\s+|\s+\|\s*", " ", s)
    return re.sub(r"\s+", " ", s).strip(" |").lower()


def text_of(page):
    h = (ROOT / f"{page}.html").read_text(encoding="utf-8")
    h = re.search(r"<main.*?</main>", h, re.S).group(0)
    h = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", h, flags=re.S)
    h = re.sub(r"<!--.*?-->", " ", h, flags=re.S)
    return norm(re.sub(r"<[^>]+>", " ", h))


total = 0
for doc, page in MAP.items():
    text = text_of(page)
    md = (ROOT / "content" / "docs" / f"{doc}.md").read_text(encoding="utf-8")
    misses, skipping = [], False
    for line in md.splitlines():
        s = line.strip()
        if not s or re.fullmatch(r"\|?[\s:|-]+\|?", s):
            continue
        if doc == "about":
            if s.startswith("#"):
                skipping = False
            elif re.match(r"\*\*[^*]+\*\*$", s):
                skipping = any(n in s for n in DEPARTED + SUPERSEDED)
            if skipping:
                continue
        if any(k in s for k in SKIP_TEXT.get(doc, [])):
            continue
        cells = [c for c in re.split(r"(?<!\\)\|", s) if c.strip()] if s.startswith("|") else [s]
        for c in cells:
            c = re.sub(r"^\*\*Q:\s*", "", c)
            c = re.sub(r"^A:\s*", "", c)
            for part in re.split(r"(?<=[.!?])\s+", norm(c)):
                part = part.rstrip(":").strip()
                if len(part) > 2 and part not in text:
                    misses.append(part)
    total += len(misses)
    print(f"{'OK  ' if not misses else 'MISS'} {doc:14} -> {page}.html" + (f"  ({len(misses)} missing)" if misses else ""))
    for m in misses[:10]:
        print("      -", m[:130])
sys.exit(1 if total else 0)
