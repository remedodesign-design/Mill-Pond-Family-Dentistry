# Pre-Webflow QA report: Mill Pond Dental Care

**Date:** 8 Dec 2026
**Build tested:** branch `claude/dental-services-docs-2118cf` (PR #8), local server on port 5199.
**Scope:** all 34 sitemap pages, the 404 page and every redirect in `vercel.json`.

## What was tested

| Area | How | Result |
|---|---|---|
| Responsive | Playwright at 1920 / 1440 / 1280 / 1024 / 768 / 390 / 375 / 320 on every page; mobile menu open/close and scroll lock | 2 layout bugs, now fixed. No page scrolls sideways at any width |
| Accessibility (WCAG 2.1 AA) | axe-core on every page; W3C Nu HTML checker; keyboard and interaction tests | 4 keyboard/interaction errors and 6 contrast failures, all fixed. Nu checker: 0 errors |
| SEO and technical | Crawl of all pages: status codes, titles, metas, headings, schema, links, anchors, redirects, console and network errors | Clean crawl; FAQ schema mismatch fixed. Metadata items moved to Webflow setup (below) |
| Interactions | Hand-tested in the browser: desktop dropdowns, mobile drawer, FAQ accordions, "Open now" pill, form validation and success message, emergency note | All working after the fixes below |
| Content | `tools/check-doc-coverage.py`: client doc text present on each page | 100% on every page |

## Fixed in this round

1. **Mobile menu never opened.** `site.js` loaded twice on every page, so each tap toggled the menu twice. It now loads once, versioned.
2. **Desktop menus:**
   - Escape now closes a menu, whether it was opened by click, keyboard or hover.
   - Menus no longer open on focus alone (that left `aria-expanded` wrong and trapped Tab inside 19 links).
3. **Home "1982 / 40+ / 3" facts** overlapped on phones and touched the divider at 992–1020 px. The size is now fluid.
4. **Our Team facts:** "Komoka" overflowed its column on tablets (768–991 px).
5. **FAQ schema:** 12 service pages had 6 generic questions that weren't on the page. Each page's schema is now built from its own visible FAQs.
6. **Contrast:**
   - Dental Blue text on Light Blue was 4.2:1. It now uses the darker Dental Blue (5.8:1) on the form card, location card, hours "today" row, trust strip and nav dropdown.
   - Focus rings are now visible on navy, slate, form fields and team links.
7. **Home trust strip:** added a pause/play button (WCAG 2.2.2). It is hidden when the visitor has asked for reduced motion.
8. **Skip link** ("Skip to main content") on every page.
9. **Footer agency credit** is underlined, so it doesn't rely on colour alone.
10. **Decorative icons** are hidden from screen readers (1,374 SVGs).
11. **CDCP table** reflows at 320 px.
12. **Footer note** line length capped.

## Must do in Webflow (migration checklist)

### Blocks launch
- [ ] **Contact form backend.** The static form only shows a success message ("Design preview: nothing was sent"). Build it as a Webflow form that notifies reception@mpdental.ca, and send a real test.
- [ ] **Remove beta noindex.**
  - Do not copy `<meta name="robots" content="noindex">` into Webflow.
  - Publish the launch `robots.txt` noted in the file.
  - The `X-Robots-Tag` header in `vercel.json` is Vercel-only.
- [ ] **301 redirects.** Re-create every `vercel.json` redirect in Webflow, with wildcards as `(.*)` → `%1`. See `URL-MAP.md`.
- [ ] **Submit the sitemap** in Search Console after launch.

### SEO setup
- [ ] Global canonical URL `https://www.mpdental.ca`; Open Graph following the SEO fields; share images.
- [ ] **Dentist / LocalBusiness schema** in site-wide head code (name, address, phone, hours). It is not on any page yet.
- [ ] **FAQPage schema** generated from each service's FAQ collection items (keep it matching the visible FAQs).
- [ ] **Blog post schema:** add date published, author, image and URL from the CMS fields.
- [ ] **Meta descriptions:** the 12 service-page descriptions are cut-off first paragraphs. Write 140–155 characters each, with "Dorchester" and a call to action. Also:
  - fix the short ones (7 bios, 3 posts, privacy, accessibility);
  - shorten `/canadiandentalcareplan` (170) and `/about` (161).
- [ ] **Titles over 60 characters (16 pages).** The worst are `/preventative-care-dental-check` (80) and the 3 posts (83–88).
- [ ] **Images:**
  - host the 2 home images that load from Unsplash;
  - set width and height on content images;
  - write real alt text when the photo shoot replaces the stock images (service-page section photos have empty alt).
- [ ] Whitening post: the CTA reads "Request a consultation". Change it to "Request an Appointment".

### Accessibility to keep or redo in Webflow
- [ ] Use Webflow's native Dropdown for the menus: it handles Escape, focus and `aria-expanded`.
- [ ] Re-create the "text on Light Blue" darker blue as a combo class or variable mode, and the per-surface focus-ring colours.
- [ ] Keep the skip link, the trust-strip pause button and `aria-hidden` on icons.
- [ ] Mobile drawer: make the page behind it inert while it's open, so Tab can't leave it (WCAG 2.2 2.4.11).
- [ ] Links that open a new tab: add "(opens in a new tab)" visually-hidden text.
- [ ] Wrap the top ribbon and mobile call/request bar in landmarks.
- [ ] Re-run the responsive, WCAG and SEO audits on Webflow staging.

### Third party (dashboard, not code)
- [ ] **Elfsight Google Reviews badge.**
  - Move it so it doesn't cover content on phones.
  - Darken the review-count colour (3.6:1).
  - The close button is 20 px.

## Design calls (not defects; decide before or during the build)
- Desktop nav at 992–1100 px has only 2 px between link boxes.
- The About bio runs about 150 characters per line at 1280 px and wider.
- Some tap targets are under 44 px:
  - dropdown toggles 35 px;
  - About bio links 26–28 px;
  - home address link 25 px;
  - top-bar links 40 px;
  - footer links 42 px.

## Waiting on the client
- Team and practice photos (currently stock and placeholders), and the logo file.
- Hygienist scaling wording; who places the crown after a referred root canal.
- Veneers appear in the new-patients doc, but the 8 Dec email says no cosmetic dentistry. Confirm.

## Not covered
- Real iPhone/Android devices, Safari and Firefox (Chromium only).
- Screen-reader pass (NVDA/VoiceOver).
- Screaming Frog crawl (do it on Webflow staging).
- Google Business Profile comparison.
- `canada.ca` links on the CDCP page (they timed out from here; check by hand).
- `/contact#contact-form` jump: works in a visible browser; check it in Safari.
