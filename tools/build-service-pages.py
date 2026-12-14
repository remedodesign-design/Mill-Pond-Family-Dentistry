"""Build the service pages from the client's content docs (content/docs/*.md).

    python tools/build-service-pages.py && python tools/sync-shared.py

Every word of each doc goes on its page. The doc's sections are placed like this:
  - title line (e.g. **Root Canal Therapy**)  -> breadcrumb, tagline, nav label
  - first heading + first paragraph            -> hero H1 + lead
  - "**Step N: ...**" section                  -> "How it works" timeline band
  - "Frequently Asked Questions" section       -> FAQ band
  - closing section with the address block     -> closing call-to-action band
  - everything else, in order                  -> body rich text
The page shell (head, header, footer) comes from family-dentistry.html's layout;
header/footer/insurance/location/contact form are filled in by sync-shared.py.
Existing pages keep their hero image and quick facts (client-confirmed).
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "content" / "docs"

# slug, doc, short name (nav/breadcrumb), icon, image, image alt, card description, related slugs
PAGES = [
    ("family-dentistry", "family", "Family Dentistry", "i-family", "hero-dentist-patient.jpg", "Dentist talking with a patient before a check-up",
     "Dental care for children, teens, adults and seniors in one practice.", ["preventative-care-dental-check", "emergencies", "restorative-treatment"]),
    ("preventative-care-dental-check", "preventive", "Check-ups & Preventive Care", "i-tooth", "why-patient-smiling.jpg", "A patient smiling during a check-up",
     "Exams, professional cleanings and oral cancer screening.", ["family-dentistry", "gum-care", "dental-appliances"]),
    ("emergencies", "emergency", "Emergency Dentistry", "i-tooth-shield", "patient-in-chair.jpg", "A patient being looked after in the dental chair",
     "Prompt attention for toothaches, broken teeth and other urgent problems.", ["root-canal-therapy", "dental-crowns-bridges", "family-dentistry"]),
    ("gum-care", "gum", "Gum Care", "i-gum", "dentist-with-patient.jpg", "A dentist checking a patient's gums",
     "Gum assessments and cleanings, with referral to a specialist when needed.", ["preventative-care-dental-check", "laser-treatment", "family-dentistry"]),
    ("root-canal-therapy", "rootcanal", "Root Canal Therapy", "i-root", "treatment-room.jpg", "A treatment room at the practice",
     "Assessment here, with referral to a root canal specialist.", ["dental-crowns-bridges", "emergencies", "restorative-treatment"]),
    ("laser-treatment", "laser", "Laser Treatment", "i-sparkle", "treatment-room.jpg", "A dental treatment room",
     "Targeted laser care for selected gum and tooth procedures.", ["gum-care", "restorative-treatment", "preventative-care-dental-check"]),
    ("restorative-treatment", "restorative", "Restorative Dentistry", "i-tooth-outline", "patient-in-chair.jpg", "A patient relaxing in the dental chair",
     "Fillings, crowns, bridges and dentures to repair teeth.", ["dental-crowns-bridges", "dental-implants", "dentures"]),
    ("dental-implants", "implants", "Dental Implants", "i-implant", "service-implants.jpg", "Model of a dental implant between natural teeth",
     "A fixed replacement for one or more missing teeth.", ["dental-crowns-bridges", "dentures", "restorative-treatment"]),
    ("dental-crowns-bridges", "crowns", "Dental Crowns & Bridges", "i-crown", "patient-in-chair.jpg", "A patient in the dental chair",
     "Crowns protect damaged teeth; bridges replace missing ones.", ["same-day-crowns", "dental-implants", "restorative-treatment"]),
    ("dentures", "dentures", "Dentures", "i-denture", "dentist-with-patient.jpg", "A dentist talking with a patient",
     "Complete, partial, immediate and implant-supported dentures.", ["dental-implants", "dental-appliances", "restorative-treatment"]),
    ("dental-appliances", "appliances", "Dental Appliances & Guards", "i-moon", "dentist-with-patient.jpg", "A dentist talking with a patient",
     "Night guards, sports mouthguards and other custom appliances.", ["dentures", "preventative-care-dental-check", "family-dentistry"]),
    ("teeth-whitening", "whitening", "Teeth Whitening", "i-tooth-sparkle", "blog-whitening.jpg", "A patient smiling after a dental visit",
     "Professional whitening with custom trays.", ["preventative-care-dental-check", "dental-crowns-bridges", "same-day-crowns"]),
]
# Same-day crowns has no doc; it stays as built and is linked from related lists.
EXTRA_CARDS = {"same-day-crowns": ("Same-Day CEREC Crowns", "i-crown", "treatment-room.jpg", "A ceramic crown designed, made and fitted in one visit.")}

# Old URL kept: the appliances doc replaces /prosthetics-and-appliances
SLUG_FILE = {"dental-appliances": "prosthetics-and-appliances"}

# "Specialist" is a regulated title in Ontario (user decision, 8 Dec 2026)
REWRITES = {"gum": [("**Gum Specialist**", "**Gum Care**"),
                    ("## Gum Specialist in Dorchester, ON", "## Gum Care in Dorchester, ON"),
                    ("When Should You See a Gum Specialist in Dorchester, ON?", "When Should You Have Your Gums Checked in Dorchester, ON?")]}

# Client-confirmed (26 Nov 2026): who does which part of implant treatment
SIDEBAR_NOTE = {"dental-implants": "Your consultation and final crown or bridge are done here in Dorchester. Any extraction, the implant placement and any grafting are done by a dental specialist we work with.",
                # Client email (8 Dec 2026): gum specialist and root canal therapy are referred out; wisdom teeth go to an oral surgeon
                "gum-care": "Gum assessments and professional cleanings are done here. If you need specialist gum treatment, we refer you to a periodontist we work with.",
                "root-canal-therapy": "Your dentist here examines the tooth and explains your options. Root canal therapy itself is done by a specialist we refer you to.",
                "restorative-treatment": "Root canal therapy is done by a specialist we refer you to. For implants, the crown or bridge is made here and the surgery is done by a specialist."}

# Shown at the top of the page body, before the doc copy (client email, 8 Dec 2026)
BODY_NOTE = {"gum-care": "<strong>How gum care works at Mill Pond:</strong> your gums are checked at every visit, and our dentist and hygienists provide gum assessments and professional cleanings here. If you need specialist gum treatment, we refer you to a gum specialist (periodontist) and help coordinate your care.",
             "root-canal-therapy": "<strong>How root canal care works at Mill Pond:</strong> if a tooth is causing pain or shows signs of infection, your dentist here examines it, takes X-rays if needed and explains your options. When root canal therapy is needed, we refer you to a root canal specialist (endodontist) and help coordinate your care."}


# Pages where a visitor is likely in pain: calling is the main action, the request form comes second (design review, 8 Dec 2026)
CALL_FIRST = {"emergencies"}
REQ_BTN = '<a class="button is-icon" href="/contact#contact-form"><svg class="icon-embed-xsmall" aria-hidden="true"><use href="#i-cal"/></svg>Request an Appointment</a>'
CALL_BTN = '<a href="tel:+15192683351" class="button is-secondary is-icon"><svg class="icon-embed-xsmall" aria-hidden="true"><use href="#i-phone"/></svg>Call 519-268-3351</a>'


def call_first(page):
    head, rest = page.split("<main", 1)
    main, tail = rest.split("</main>", 1)
    pair = re.compile(re.escape(REQ_BTN) + r"(\s*)" + re.escape(CALL_BTN))
    swapped = (CALL_BTN.replace("button is-secondary is-icon", "button is-icon"), REQ_BTN.replace('class="button is-icon"', 'class="button is-secondary is-icon"'))
    main, n = pair.subn(lambda m: swapped[0] + m.group(1) + swapped[1], main)
    assert n >= 2, n
    head = head.replace("<body>", '<body class="is-call-first">', 1)
    return head + "<main" + main + "</main>" + tail


def tagline(text, heading, ind):
    """Small label above a heading, left out when it only repeats words already in the heading (design review, 8 Dec 2026)."""
    words = lambda t: set(re.findall(r"[a-z’']+", plain(t).lower()))
    if words(text) <= words(heading):
        return ""
    return " " * ind + f'<div class="text-style-tagline">{inline(text)}</div>' + "\n"


def url(slug):
    return "/" + SLUG_FILE.get(slug, slug)


# ---------------------------------------------------------------- markdown --
def inline(s):
    s = s.strip()
    s = re.sub(r"\\([.!$|#\-*_()\[\]>+])", r"\1", s)
    out, pos = [], 0
    for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", s):
        out.append(html.escape(s[pos:m.start()], quote=False))
        out.append(f'<a href="{html.escape(m.group(2))}">{html.escape(m.group(1), quote=False)}</a>')
        pos = m.end()
    out.append(html.escape(s[pos:], quote=False))
    s = "".join(out)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    s = s.replace("’", "’").replace("'", "’")
    s = re.sub(r"(?<![:>])reception@mpdental\.ca(?!</a>)", '<a href="mailto:reception@mpdental.ca">reception@mpdental.ca</a>', s)
    s = s.replace('<a href="mailto:reception@mpdental.ca"><a href="mailto:reception@mpdental.ca">reception@mpdental.ca</a></a>', '<a href="mailto:reception@mpdental.ca">reception@mpdental.ca</a>')
    s = re.sub(r"(?<![\d>-])519-268-3351(?!</a>)", '<a href="tel:+15192683351">519-268-3351</a>', s)
    return s


def plain(s):
    return re.sub(r"<[^>]+>", "", inline(s))


def bold_only(line):
    m = re.fullmatch(r"\*\*(.+?)\*\*:?\s*", line.strip())
    return m.group(1).strip() if m else None


def parse(md):
    """-> list of blocks: (kind, data). kinds: h1 h2 h3 p ul table bold"""
    lines = md.replace("\r\n", "\n").split("\n")
    blocks, para, i = [], [], 0

    def flush():
        if para:
            blocks.append(("p", para[:]))
            para.clear()

    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if not line:
            flush(); i += 1; continue
        m = re.match(r"^(#{1,3})\s+(.*)$", line)
        if m:
            flush()
            text = re.sub(r"^\*\*(.*)\*\*$", r"\1", m.group(2).strip())
            blocks.append((f"h{len(m.group(1))}", text)); i += 1; continue
        if re.match(r"^[*-]\s+", line):
            flush(); items = []
            while i < len(lines) and re.match(r"^\s*[*-]\s+", lines[i]):
                items.append(re.sub(r"^\s*[*-]\s+", "", lines[i]).rstrip()); i += 1
            blocks.append(("ul", items)); continue
        if line.startswith("|"):
            flush(); rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in re.split(r"(?<!\\)\|", lines[i].strip())[1:-1]]
                if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            blocks.append(("table", rows)); continue
        b = bold_only(line)
        if b and not raw.endswith("  ") and not para:
            blocks.append(("bold", b)); i += 1; continue
        para.append(line); i += 1
    flush()
    return blocks


# ------------------------------------------------------------------ render --
def render_p(lines):
    # Lines with a single line break between them are separate paragraphs in the docs
    return "".join(f"<p>{inline(l)}</p>" for l in lines)


def render_blocks(blocks, h2="h2", h3="h3"):
    out = []
    for kind, data in blocks:
        if kind == "h2":
            out.append(f"<{h2}>{inline(data)}</{h2}>")
        elif kind in ("h3", "bold"):
            out.append(f"<{h3}>{inline(data)}</{h3}>")
        elif kind == "p":
            out.append(render_p(data))
        elif kind == "ul":
            out.append("<ul>\n" + "\n".join(f"  <li>{inline(x)}</li>" for x in data) + "\n</ul>")
        elif kind == "table":
            head, *rows = data
            t = ['<div class="table_wrapper"><table class="table_component">', "<thead><tr>" + "".join(f'<th scope="col">{inline(c)}</th>' for c in head) + "</tr></thead><tbody>"]
            t += ["<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows]
            t.append("</tbody></table></div>")
            out.append("\n".join(t))
    return out


def indent(lines, n):
    pad = " " * n
    return "\n".join(pad + l if l else l for chunk in lines for l in chunk.split("\n"))


def split_sections(blocks):
    """-> title, list of sections [(heading, [blocks])]; section 0 heading None = before first heading"""
    title = None
    if blocks and blocks[0][0] in ("bold", "h1"):
        title = blocks[0][1]; blocks = blocks[1:]
    if blocks and blocks[0][0] == "h1" and plain(blocks[0][1]) == plain(title or ""):
        blocks = blocks[1:]
    sections, cur = [], [None, []]
    for b in blocks:
        if b[0] in ("h1", "h2"):
            if cur[0] is not None or cur[1]:
                sections.append(tuple(cur))
            cur = [b[1], []]
        else:
            cur[1].append(b)
    sections.append(tuple(cur))
    return title, sections


def is_faq(heading):
    return heading and "frequently asked questions" in heading.lower()


def is_closing(blocks):
    return any(k in ("bold", "p") and "Mill Pond Dental Care" == (d if k == "bold" else plain(d[0]).replace("<strong>", "")).strip("* ") for k, d in blocks) \
        or any(k == "p" and plain(d[0]).startswith("Mill Pond Dental Care") and len(d) > 1 for k, d in blocks)


def is_steps(blocks):
    return sum(1 for k, d in blocks if k == "bold" and re.match(r"Step \d+:", d)) >= 3


def faq_items(blocks):
    items, q, a = [], None, []
    for kind, data in blocks:
        if kind == "p" and data[0].startswith("**Q:"):
            if q: items.append((q, a))
            q = re.sub(r"^\*\*Q:\s*(.*?)\*\*$", r"\1", data[0].strip())
            a = [("p", [re.sub(r"^A:\s*", "", x) for x in data[1:]])] if len(data) > 1 else []
        elif kind == "bold":
            if q: items.append((q, a))
            q, a = re.sub(r"^\d+\\?\.\s*", "", data), []
        else:
            a.append((kind, data))
    if q: items.append((q, a))
    return items


def closing_parts(blocks):
    """split the closing section into copy blocks and the address lines"""
    copy, contact = [], []
    for kind, data in blocks:
        if kind == "bold" and data.strip() == "Mill Pond Dental Care":
            contact.append("Mill Pond Dental Care")
        elif kind == "p" and (contact or plain(data[0]).startswith("Mill Pond Dental Care") and len(data) > 1):
            contact += [re.sub(r"^\*\*Mill Pond Dental Care\*\*$", "Mill Pond Dental Care", x) for x in data]
        elif kind == "ul" and contact:
            contact += data
        else:
            copy.append((kind, data))
    return copy, contact


def contact_list(lines):
    out = []
    for l in lines:
        t = plain(l)
        if t == "Mill Pond Dental Care":
            continue
        icon = "i-phone" if "Phone" in t else "i-mail" if "Email" in t else "i-pin"
        out.append(f'<li class="info-list_item"><svg class="icon-embed-xsmall info-list_icon" aria-hidden="true"><use href="#{icon}"/></svg><span>{inline(l)}</span></li>')
    return out


# -------------------------------------------------------------------- page --
SHELL = (ROOT / "family-dentistry.html").read_text(encoding="utf-8")
HEAD, _rest = SHELL.split('  <main class="main-wrapper" id="top">', 1)
FOOT = "  </main>" + _rest.split("  </main>", 1)[1]
# Drop any FAQPage schema carried over from the shell; each page gets its own, built from its visible FAQs
FOOT = re.sub(r'\n*<!-- FAQPage schema[^\n]*-->\n<script type="application/ld\+json">.*?</script>\n?', "\n", FOOT, flags=re.S)


def faq_schema(items):
    def text(blocks):
        out = []
        for kind, data in blocks:
            out.extend(data if isinstance(data, list) else [data])
        return plain(" ".join(str(x) for x in out))
    data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": text(a)}} for q, a in items]}
    return ('<!-- FAQPage schema: built from this page\'s visible FAQs. In Webflow, generate it from the same FAQ items -->\n'
            '<script type="application/ld+json">\n' + json.dumps(data, indent=2, ensure_ascii=False) + "\n</script>\n")
INFO = {p[0]: p for p in PAGES}


def card(slug):
    if slug in EXTRA_CARDS:
        name, icon, img, desc = EXTRA_CARDS[slug]
    else:
        _, _, name, icon, img, _, desc, _ = INFO[slug]
    return f'''              <a href="{url(slug)}" class="service-card_component reveal">
                <div class="image-slot_component"><img src="/assets/stock/{img}" alt="" class="image-cover" loading="lazy"></div>
                <div class="service-card_content">
                  <span class="service-card_icon"><svg class="icon-embed-xsmall" aria-hidden="true"><use href="#{icon}"/></svg></span>
                  <h3 class="heading-style-h4">{html.escape(name)}</h3>
                  <p class="service-card_description">{html.escape(desc)}</p>
                  <span class="service-card_link">Learn more <svg class="icon-embed-xxsmall" aria-hidden="true"><use href="#i-arrow"/></svg></span>
                </div>
              </a>'''


def old_bits(file):
    """hero image + quick facts from the page as it was built before (client-confirmed facts)"""
    path = ROOT / f"{file}.html"
    if not path.exists():
        return None, None
    old = path.read_text(encoding="utf-8")
    if "<!-- built from content/docs/" in old:
        m = re.search(r"<!-- kept-facts -->\n(.*?)<!-- /kept-facts -->", old, re.S)
        img = re.search(r'service-detail-hero_image-wrapper">\s*<div class="image-slot_component"><img src="([^"]+)" alt="([^"]*)"', old)
        return (img.groups() if img else None), (m.group(1) if m else None)
    img = re.search(r'service-detail-hero_image-wrapper">\s*<div class="image-slot_component"><img src="([^"]+)" alt="([^"]*)"', old)
    facts = re.search(r"[ \t]*<ul class=\"service-detail-facts_list\".*?</ul>\n", old, re.S)
    return (img.groups() if img else None), (facts.group(0) if facts else None)


def build(slug, doc, name, icon, img, alt, desc, related):
    md = (DOCS / f"{doc}.md").read_text(encoding="utf-8")
    for a, b in REWRITES.get(doc, []):
        assert a in md, (doc, a)
        md = md.replace(a, b)
    title, sections = split_sections(parse(md))

    pre = []  # blocks before first heading (none expected) are kept in the body
    if sections[0][0] is None:
        pre = sections.pop(0)[1]
    h1, intro = sections.pop(0)
    lead, rest_intro = None, []
    for b in intro:
        if lead is None and b[0] == "p":
            lead = b
        else:
            rest_intro.append(b)

    body, steps, faq, closing = [], None, None, None
    if slug in BODY_NOTE:
        body.append(f'<p class="service-detail-body_note">{BODY_NOTE[slug]}</p>')
    body += render_blocks(pre + rest_intro)
    for heading, blocks in sections:
        if is_faq(heading):
            faq = (heading, blocks)
        elif closing is None and is_closing(blocks):
            closing = (heading, blocks)
        elif steps is None and is_steps(blocks):
            steps = (heading, blocks)
            body.append(f'<p class="service-detail-body_jump"><a href="#how-it-works">{inline(heading)}</a></p>')
        else:
            body.append(f"<h2>{inline(heading)}</h2>")
            body += render_blocks(blocks)

    file = SLUG_FILE.get(slug, slug)
    old_img, facts = old_bits(file)
    if old_img:
        img_src, alt = old_img
    else:
        img_src = f"/assets/stock/{img}"
    alt = html.escape(html.unescape(alt))

    page_title = f"{plain(h1)} | Mill Pond Dental Care"
    if "Dorchester" not in page_title:
        page_title = f"{name} in Dorchester, ON | Mill Pond Dental Care"
    lead_text = plain(" ".join(lead[1]))
    meta = lead_text if len(lead_text) <= 155 else lead_text[:152].rsplit(" ", 1)[0].rstrip(",;:") + "…"

    head = re.sub(r"<title>.*?</title>", f"<title>{html.escape(page_title, quote=False)}</title>", HEAD)
    head = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{html.escape(meta)}">', head)

    side_note = SIDEBAR_NOTE.get(slug)
    side_note_html = f'\n                  <p class="text-size-small"><strong>Who does what:</strong> {html.escape(side_note)}</p>' if side_note else ""
    others = [s for s in [p[0] for p in PAGES] if s != slug]
    other_links = "\n".join(f'                    <li><a href="{url(s)}" class="service-detail-sidebar_link">{html.escape(INFO[s][2])}<svg class="icon-embed-xxsmall" aria-hidden="true"><use href="#i-arrow"/></svg></a></li>'
                            for s in (related + [x for x in ["dental-implants", "same-day-crowns", "emergencies"] if x not in related and x != slug])[:5]
                            if s in INFO)
    if "same-day-crowns" in related or slug in ("dental-crowns-bridges", "restorative-treatment"):
        other_links += '\n                    <li><a href="/same-day-crowns" class="service-detail-sidebar_link">Same-Day CEREC Crowns<svg class="icon-embed-xxsmall" aria-hidden="true"><use href="#i-arrow"/></svg></a></li>' if "/same-day-crowns" not in other_links else ""

    kept = f"<!-- kept-facts -->\n{facts}<!-- /kept-facts -->\n" if facts else ""

    parts = [f'''  <main class="main-wrapper" id="top">
    <!-- built from content/docs/{doc}.md by tools/build-service-pages.py: edit the doc copy there, not here -->
    <!-- 01 Service hero ===================================================== -->
    <section class="section_service-detail-hero">
      <div class="padding-global">
        <div class="container-large">
          <div class="padding-section-medium">
            <nav class="breadcrumb_component" aria-label="Breadcrumb">
              <ol class="breadcrumb_list">
                <li><a href="/" class="breadcrumb_link">Home</a></li>
                <li><a href="/services" class="breadcrumb_link">Services</a></li>
                <li><span aria-current="page">{html.escape(name)}</span></li>
              </ol>
            </nav>
            <div class="service-detail-hero_component">
              <div class="service-detail-hero_content">
{tagline(title or name, h1, 16)}                <h1 class="heading-style-h1">{inline(h1)}</h1>
                {"".join(f'<p class="text-size-large text-style-muted max-width-medium">{inline(l)}</p>' for l in lead[1])}
                <div class="button-group">
                  <a class="button is-icon" href="/contact#contact-form"><svg class="icon-embed-xsmall" aria-hidden="true"><use href="#i-cal"/></svg>Request an Appointment</a>
                  <a href="tel:+15192683351" class="button is-secondary is-icon"><svg class="icon-embed-xsmall" aria-hidden="true"><use href="#i-phone"/></svg>Call 519-268-3351</a>
                </div>
              </div>
              <div class="service-detail-hero_image-wrapper">
                <div class="image-slot_component"><img src="{img_src}" alt="{alt}" class="image-cover">
                </div>
              </div>
            </div>
{kept}          </div>
        </div>
      </div>
    </section>
    <!-- 02 Body + sticky sidebar ============================================ -->
    <section class="section_service-detail-body">
      <div class="padding-global">
        <div class="container-large">
          <div class="padding-section-medium">
            <div class="service-detail-body_component">
              <div class="text-rich-text service-detail-body_rich-text">
{indent(body, 16)}
              </div>
              <aside class="service-detail-sidebar_component" aria-label="Book this service">
                <div class="service-detail-sidebar_card">
                  <h2 class="heading-style-h4">Request an appointment</h2>
                  <p class="text-size-small text-style-muted">New patients are always welcome. Send us a request and our team will help you arrange a time.</p>{side_note_html}
                  <div class="service-detail-sidebar_buttons">
                    <a class="button is-icon" href="/contact#contact-form"><svg class="icon-embed-xsmall" aria-hidden="true"><use href="#i-cal"/></svg>Request an Appointment</a>
                    <a href="tel:+15192683351" class="button is-secondary is-icon"><svg class="icon-embed-xsmall" aria-hidden="true"><use href="#i-phone"/></svg>Call 519-268-3351</a>
                  </div>
                  <ul class="info-list_component service-detail-sidebar_info">
                    <li class="info-list_item"><svg class="icon-embed-xsmall info-list_icon" aria-hidden="true"><use href="#i-clock"/></svg><span>Mon–Thu 8 a.m. – 5:30 p.m.</span></li>
                    <li class="info-list_item"><svg class="icon-embed-xsmall info-list_icon" aria-hidden="true"><use href="#i-pin"/></svg><span>4085 Hamilton Rd, Dorchester</span></li>
                  </ul>
                  <div class="badge_component"><span class="badge_icon"><svg class="icon-embed-xxsmall" aria-hidden="true"><use href="#i-check"/></svg></span>CDCP accepted</div>
                </div>
                <nav class="service-detail-sidebar_card is-secondary" aria-label="Other services">
                  <h2 class="heading-style-h6 text-style-allcaps text-style-muted">Other services</h2>
                  <ul class="service-detail-sidebar_links">
{other_links}
                  </ul>
                </nav>
              </aside>
            </div>
          </div>
        </div>
      </div>
    </section>''']

    if steps:
        heading, blocks = steps
        intro_b, items, note_b, cur = [], [], [], None
        last = max(i for i, (k, d) in enumerate(blocks) if k == "bold" and re.match(r"Step \d+:", d))
        for i, (kind, data) in enumerate(blocks):
            if kind == "bold" and re.match(r"Step \d+:", data):
                cur = [data, []]; items.append(cur)  # keep the doc's "Step N:" wording
            elif cur is None:
                intro_b.append((kind, data))
            elif i < last or not cur[1] and not note_b:
                cur[1].append((kind, data))  # last step keeps only its first block; the rest is a closing note
            else:
                note_b.append((kind, data))
        cols = " is-3col" if len(items) in (3, 5, 6) else ""
        lis = []
        for n, (t, bl) in enumerate(items, 1):
            inner = "\n".join(render_blocks(bl))
            lis.append(f'''              <li class="service-detail-steps_item reveal">
                <span class="service-detail-steps_number" aria-hidden="true">{n}</span>
                <h3 class="heading-style-h4">{inline(t)}</h3>
{indent([inner], 16)}
              </li>''')
        intro_html = indent(render_blocks(intro_b), 14) if intro_b else ""
        note_html = f'''
            <div class="spacer-medium"></div>
            <div class="text-rich-text service-detail-steps_note">
{indent(render_blocks(note_b), 14)}
            </div>''' if note_b else ""
        parts.append(f'''    <!-- 03 How it works ===================================================== -->
    <section class="section_service-detail-steps background-color-secondary" id="how-it-works">
      <div class="padding-global">
        <div class="container-large">
          <div class="padding-section-large">
            <div class="section-header_component reveal">
              <div class="text-style-tagline">Step by step</div>
              <h2 class="heading-style-h2">{inline(heading)}</h2>
              <div class="text-rich-text text-style-muted">
{intro_html}
              </div>
            </div>
            <div class="spacer-large"></div>
            <ol class="service-detail-steps_list{cols}">
{chr(10).join(lis)}
            </ol>{note_html}
          </div>
        </div>
      </div>
    </section>''')

    parts.append('''    <!-- 04 Cost & insurance ================================================= -->
<!-- shared:insurance (edit partials/insurance.html, then run tools/sync-shared.py) -->
<!-- /shared:insurance -->''')

    if faq:
        heading, blocks = faq
        items = faq_items(blocks)
        dets = []
        for n, (q, a) in enumerate(items):
            dets.append(f'''              <details class="faq_item"{" open" if n == 0 else ""}>
                <summary class="faq_question">{inline(q)}<svg class="icon-embed-xsmall faq_icon" aria-hidden="true"><use href="#i-chevron"/></svg></summary>
                <div class="text-rich-text is-small faq_answer">{"".join(render_blocks(a))}</div>
              </details>''')
        parts.append(f'''    <!-- 05 FAQs ============================================================= -->
    <section class="section_service-detail-faq background-color-secondary">
      <div class="padding-global">
        <div class="container-medium">
          <div class="padding-section-large">
            <div class="section-header_component is-center reveal">
{tagline("Questions", heading, 14)}              <h2 class="heading-style-h2">{inline(heading)}</h2>
            </div>
            <div class="spacer-large"></div>
            <div class="faq_list">
{chr(10).join(dets)}
            </div>
          </div>
        </div>
      </div>
    </section>''')

    if closing:
        heading, blocks = closing
        copy, contact = closing_parts(blocks)
        parts.append(f'''    <!-- 06 Closing call to action =========================================== -->
    <section class="section_service-detail-closing">
      <div class="padding-global">
        <div class="container-large">
          <div class="padding-section-large">
            <div class="service-detail-closing_component reveal">
              <div class="service-detail-closing_content">
                <h2 class="heading-style-h2">{inline(heading)}</h2>
                <div class="text-rich-text">
{indent(render_blocks(copy), 18)}
                </div>
                <div class="button-group">
                  <a class="button is-icon" href="/contact#contact-form"><svg class="icon-embed-xsmall" aria-hidden="true"><use href="#i-cal"/></svg>Request an Appointment</a>
                  <a href="tel:+15192683351" class="button is-secondary is-icon"><svg class="icon-embed-xsmall" aria-hidden="true"><use href="#i-phone"/></svg>Call 519-268-3351</a>
                </div>
              </div>
              <div class="service-detail-closing_card">
                <h3 class="heading-style-h5">Mill Pond Dental Care</h3>
                <ul class="info-list_component">
{indent(contact_list(contact), 18)}
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>''')

    parts.append(f'''    <!-- 07 Related services ================================================= -->
    <section class="section_service-detail-related background-color-secondary">
      <div class="padding-global">
        <div class="container-large">
          <div class="padding-section-large">
            <div class="section-header_row reveal">
              <div class="section-header_component">
                <h2 class="heading-style-h2">Related services</h2>
              </div>
              <a href="/services" class="button is-secondary is-icon">All services<svg class="icon-embed-xxsmall" aria-hidden="true"><use href="#i-arrow"/></svg></a>
            </div>
            <div class="spacer-large"></div>
            <div class="service-card_list">
{chr(10).join(card(s) for s in related)}
            </div>
          </div>
        </div>
      </div>
    </section>
<!-- shared:location (edit partials/location.html, then run tools/sync-shared.py) -->
<!-- /shared:location -->
<!-- shared:contact-form (edit partials/contact-form.html, then run tools/sync-shared.py) -->
<!-- /shared:contact-form -->
''')
    page = head + "\n".join(parts) + "\n" + FOOT
    if faq and faq_items(faq[1]):
        page = page.replace("</body>", faq_schema(faq_items(faq[1])) + "</body>", 1)
    if slug in CALL_FIRST:
        page = call_first(page)
    (ROOT / f"{file}.html").write_text(page, encoding="utf-8", newline="\n")
    print(f"built {file}.html  ({len(body)} body blocks, steps={'yes' if steps else 'no'}, faq={len(faq_items(faq[1])) if faq else 0}, closing={'yes' if closing else 'no'})")


def _last_step_done(blocks, data):
    return False


if __name__ == "__main__":
    for p in PAGES:
        build(*p)
