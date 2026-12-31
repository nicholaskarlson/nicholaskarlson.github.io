#!/usr/bin/env python3
"""Build the NEKpress site from catalog.toml, using only the standard library.

    python3 build.py           check the catalog, write _site/, then check what was written
    python3 build.py --check   check the catalog only (writes nothing)

Besides the shelves, the site has a few standalone pages, such as /fed-guide/ (the course guide
printed in *Why the Fed Was Built*). Each is a file pages/<slug>.md in a small, checked subset of
Markdown; see README.md, "Standalone pages". A page may keep files beside it: files/<slug>/...
is copied as it is to /<slug>/..., for example the course guide's web edition at
/fed-guide/read/ (README.md, "Files kept with a page").

The output check confirms that every shown title's links (Amazon, DOI, free_url, page) are on its pages, that no hidden
title's ASIN or DOI appears anywhere, that every relative link resolves, and that any page
mentioning AP(R) carries the College Board disclaimer. Any problem stops the build with an
error, so GitHub never publishes a broken site.
"""

import datetime
import html
import pathlib
import re
import shutil
import sys

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # Python 3.10: pip install tomli
    try:
        import tomli as tomllib
    except ModuleNotFoundError:
        sys.exit("build.py needs Python 3.11 or newer (or `pip install tomli` on 3.10).")

ROOT = pathlib.Path(__file__).resolve().parent
CATALOG = ROOT / "catalog.toml"
ASSETS = ROOT / "assets"
PAGES = ROOT / "pages"
FILES = ROOT / "files"
OUT = ROOT / "_site"

SHOW = {"featured", "listed", "hidden"}
KINDS = {"annotated", "guide"}
BOOK_KEYS = {
    "id", "title", "subtitle", "shelf", "group", "show", "kindle", "paperback", "doi",
    "version_doi", "doi_label", "supplements", "link", "code", "number", "author", "play",
    "kind", "blurb", "status", "disclaimer", "free_url", "free_label", "page", "page_label",
    "free_group", "path_line",
}
SHELF_KEYS = {"slug", "title", "menu", "intro", "groups", "layout", "free_list", "free_groups",
              "notice_title", "notice", "path", "path_title", "path_intro", "path_page", "path_home"}
SITE_KEYS = {"title", "author", "url", "amazon", "tagline", "intro", "email", "github",
             "youtube", "zenodo", "orcid", "zenodo_note"}
SITE_REQUIRED = {"title", "author", "url", "amazon"}
RESERVED_SLUGS = {"assets", "index", "404"}
# Repositories that publish their own GitHub Pages project site: no shelf or page may take the name.
PROJECT_SITES = {"longitudinal", "nekpress-history-series"}

ASIN_RE = re.compile(r"^B0[0-9A-Z]{8}$")
DOI_RE = re.compile(r"^10\.5281/zenodo\.[0-9]+$")
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
KEPT_SUFFIXES = {".html", ".pdf"}
KEPT_NAME_RE = re.compile(r"^[a-z0-9]+([.-][a-z0-9]+)*$")


class Problems:
    def __init__(self):
        self.errors, self.notes = [], []

    def error(self, msg):
        self.errors.append(msg)

    def note(self, msg):
        self.notes.append(msg)


# ------------------------------------------------------------------ catalog checks

def load_catalog():
    with CATALOG.open("rb") as fh:
        try:
            return tomllib.load(fh)
        except tomllib.TOMLDecodeError as err:
            sys.exit(f"ERROR: catalog.toml is not valid TOML: {err}. Nothing was built.")


def check_catalog(cat):
    p = Problems()
    site = cat.get("site", {})
    shelves = cat.get("shelf", [])
    books = cat.get("book", [])

    for key in sorted(set(site) - SITE_KEYS):
        p.error(f"[site]: unknown key '{key}'")
    for key in sorted(SITE_REQUIRED - set(site)):
        p.error(f"[site]: missing '{key}'")
    if not str(site.get("url", "")).startswith("https://"):
        p.error("[site] url must start with https://")
    if str(site.get("url", "")).endswith("/"):
        p.error("[site] url must not end with /")

    slugs = {}
    for i, sh in enumerate(shelves):
        where = f"shelf #{i + 1} ({sh.get('slug', '?')})"
        for key in sorted(set(sh) - SHELF_KEYS):
            p.error(f"{where}: unknown key '{key}'")
        slug = sh.get("slug", "")
        if not ID_RE.match(slug):
            p.error(f"{where}: slug must be lowercase letters, digits and hyphens")
        if slug in RESERVED_SLUGS:
            p.error(f"{where}: slug '{slug}' is reserved")
        if slug in PROJECT_SITES:
            p.error(f"{where}: slug '{slug}' is a project site's address")
        if slug in slugs:
            p.error(f"{where}: duplicate slug")
        for key in ("title", "menu"):
            if not sh.get(key):
                p.error(f"{where}: missing '{key}'")
        if sh.get("layout") not in (None, "plays"):
            p.error(f"{where}: layout must be \"plays\" or left out")
        if sh.get("notice_title") and not sh.get("notice"):
            p.error(f"{where}: notice_title without a notice")
        if sh.get("notice") and str(sh["notice"]).count("*") % 2:
            p.error(f"{where}: notice has an unpaired * (each *title* needs two)")
        if "free_groups" in sh:
            fg = sh["free_groups"]
            if not sh.get("free_list"):
                p.error(f"{where}: free_groups without free_list = true")
            if not isinstance(fg, list) or not fg or not all(isinstance(g, dict) for g in fg):
                p.error(f"{where}: free_groups must be a list of {{ title = ..., note = ... }}")
            else:
                titles = [g.get("title") for g in fg]
                for g in fg:
                    if not g.get("title") or set(g) - {"title", "note"}:
                        p.error(f"{where}: each of free_groups needs a title, and may have a note")
                if len(set(titles)) != len(titles):
                    p.error(f"{where}: two free_groups have the same title")
        if "path" in sh:
            if not isinstance(sh["path"], list) or len(sh["path"]) < 2 or not all(isinstance(x, str) for x in sh["path"]):
                p.error(f"{where}: path must list two or more book ids, in reading order")
            elif len(set(sh["path"])) != len(sh["path"]):
                p.error(f"{where}: path names a book twice")
            for key in ("path_title", "path_page"):
                if not sh.get(key):
                    p.error(f"{where}: a path needs {key}")
        else:
            for key in ("path_title", "path_intro", "path_page", "path_home"):
                if key in sh:
                    p.error(f"{where}: {key} without a path")
        slugs[slug] = sh

    ids, asins, dois, plays = {}, {}, {}, {}
    for i, b in enumerate(books):
        bid = b.get("id", "")
        where = f"book '{bid or '#' + str(i + 1)}'"
        for key in sorted(set(b) - BOOK_KEYS):
            p.error(f"{where}: unknown key '{key}' (a typo?)")
        if not ID_RE.match(bid):
            p.error(f"{where}: id must be lowercase letters, digits and hyphens")
        if bid in ids:
            p.error(f"{where}: duplicate id")
        ids[bid] = b
        if not b.get("title"):
            p.error(f"{where}: missing title")
        shelf = slugs.get(b.get("shelf"))
        if shelf is None:
            p.error(f"{where}: shelf '{b.get('shelf')}' is not one of the [[shelf]] slugs")
        fg_titles = [g.get("title") for g in (shelf or {}).get("free_groups", []) if isinstance(g, dict)]
        if b.get("free_group"):
            if not fg_titles:
                p.error(f"{where}: free_group, but its shelf has no free_groups")
            elif b["free_group"] not in fg_titles:
                p.error(f"{where}: free_group '{b['free_group']}' is not one of its shelf's free_groups")
            if not b.get("doi"):
                p.error(f"{where}: free_group without a doi")
        elif fg_titles and b.get("doi") and b.get("show", "listed") != "hidden":
            p.error(f"{where}: its shelf groups the free list, so it needs a free_group")
        show = b.get("show", "listed")
        if show not in SHOW:
            p.error(f"{where}: show must be featured, listed or hidden")
        group = b.get("group")
        if group is not None and shelf is not None and group not in shelf.get("groups", []):
            p.error(f"{where}: group '{group}' is not in shelf '{shelf['slug']}' groups")
        for fmt in ("kindle", "paperback"):
            asin = b.get(fmt)
            if asin is None:
                continue
            if not ASIN_RE.match(asin):
                p.error(f"{where}: {fmt} ASIN '{asin}' is not 10 characters starting B0")
            if asin in asins:
                p.error(f"{where}: {fmt} ASIN {asin} is also used by '{asins[asin]}'")
            asins[asin] = bid
        doi = b.get("doi")
        if doi is not None:
            if not DOI_RE.match(doi):
                p.error(f"{where}: DOI '{doi}' should look like 10.5281/zenodo.12345")
            if doi in dois:
                p.error(f"{where}: DOI {doi} is also used by '{dois[doi]}'")
            dois[doi] = bid
            if b.get("version_doi"):
                p.note(f"{bid}: {doi} is a version DOI; swap in the concept DOI when you have it")
        elif b.get("version_doi") or b.get("doi_label"):
            p.error(f"{where}: version_doi/doi_label without a doi")
        free_url = b.get("free_url")
        if free_url is not None and not free_url.startswith("https://"):
            p.error(f"{where}: free_url must be an https:// link")
        if b.get("free_label") and not free_url:
            p.error(f"{where}: free_label without a free_url")
        page_slug = b.get("page")
        if page_slug is not None and not all(ID_RE.match(x) for x in str(page_slug).split("/")):
            p.error(f"{where}: page must be a standalone page's slug, such as \"fed-guide\", "
                    "or a folder under it, such as \"fed-guide/read\"")
        if b.get("page_label") and page_slug is None:
            p.error(f"{where}: page_label without a page")
        if show != "hidden" and not (b.get("kindle") or b.get("paperback") or doi or free_url or page_slug):
            p.error(f"{where}: shown, but has no Kindle, paperback, DOI, free_url or page to link to")
        if b.get("supplements") and not b.get("link"):
            p.error(f"{where}: 'supplements' needs a 'link' (the text on the other book's card)")
        if b.get("link") and not b.get("supplements"):
            p.error(f"{where}: 'link' without 'supplements'")
        if b.get("supplements") and not doi:
            p.error(f"{where}: 'supplements' needs a doi to link to")
        code = b.get("code")
        if code is not None and not code.startswith("https://"):
            p.error(f"{where}: code must be an https:// link")
        if (b.get("play") is None) != (b.get("kind") is None):
            p.error(f"{where}: play and kind go together")
        if b.get("play") is not None:
            if b["kind"] not in KINDS:
                p.error(f"{where}: kind must be annotated or guide")
            if shelf is not None and shelf.get("layout") != "plays":
                p.error(f"{where}: play is only used on a shelf with layout = \"plays\"")
            key = (b["play"], b["kind"])
            if key in plays:
                p.error(f"{where}: {b['play']} already has a {b['kind']} entry ('{plays[key]}')")
            plays[key] = bid
        if shelf is not None and shelf.get("layout") == "plays" and show != "hidden":
            if b.get("play") is None and not group:
                p.error(f"{where}: on the plays shelf, a non-play title needs a group")

    for sh in shelves:
        for bid in sh.get("path", []) if isinstance(sh.get("path"), list) else []:
            b = ids.get(bid)
            where = f"shelf '{sh.get('slug')}' path"
            if b is None:
                p.error(f"{where}: '{bid}' is not a book id")
                continue
            if b.get("shelf") != sh.get("slug"):
                p.error(f"{where}: '{bid}' is not on this shelf")
            if b.get("show", "listed") == "hidden":
                p.error(f"{where}: '{bid}' is hidden")
            if not b.get("path_line"):
                p.error(f"{where}: '{bid}' needs a path_line (its one line in the path)")
            if not b.get("doi"):
                p.error(f"{where}: '{bid}' needs a free edition (doi): the path is free")
    for b in books:
        if b.get("path_line") and not any(b.get("id") in (sh.get("path") or []) for sh in shelves):
            p.error(f"book '{b.get('id')}': path_line, but no shelf's path names it")

    for b in books:
        target = b.get("supplements")
        if target and target not in ids:
            p.error(f"book '{b.get('id')}': supplements '{target}', which is not an id")
        elif target and b.get("show", "listed") != "hidden" and ids[target].get("show", "listed") == "hidden":
            p.note(f"{b['id']}: supplements hidden '{target}', so it shows only in lists")
    return p


# ------------------------------------------------------------------ standalone pages

INLINE_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def load_pages():
    """{slug: markdown text} for every pages/<slug>.md, in name order."""
    if not PAGES.is_dir():
        return {}
    return {f.stem: f.read_text(encoding="utf-8") for f in sorted(PAGES.glob("*.md"))}


def link_parts(line):
    """The pieces of a line that inline_md marks up one at a time: text between links, and link texts."""
    parts, pos = [], 0
    for m in INLINE_LINK_RE.finditer(line):
        parts += [line[pos:m.start()], m.group(1)]
        pos = m.end()
    return parts + [line[pos:]]


def stray_marks(text):
    """True if a * would print as a star: inline_md's bold and italic rules leave it unmatched."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    return "*" in re.sub(r"\*(.+?)\*", r"\1", text)


def check_pages(pages, cat):
    p = Problems()
    shelf_slugs = {s.get("slug") for s in cat.get("shelf", [])}
    for s in cat.get("shelf", []):
        if s.get("path_page") and s["path_page"] not in pages:
            p.error(f"shelf '{s.get('slug')}': path_page '{s['path_page']}' has no pages/{s['path_page']}.md")
    if any("@ZENODO_NOTE@" in text for text in pages.values()) and not cat.get("site", {}).get("zenodo_note"):
        p.error("a page uses @ZENODO_NOTE@, but [site] has no zenodo_note")
    for b in cat.get("book", []):
        slug = str(b.get("page", "")).split("/")[0]
        if b.get("page") is not None and slug not in pages:
            p.error(f"book '{b.get('id')}': page '{b['page']}' has no pages/{slug}.md")
    for slug, text in pages.items():
        where = f"pages/{slug}.md"
        if not ID_RE.match(slug):
            p.error(f"{where}: the file name must be lowercase letters, digits and hyphens")
        if slug in RESERVED_SLUGS or slug in PROJECT_SITES or slug in shelf_slugs:
            p.error(f"{where}: '{slug}' is reserved, a project site's address, or a shelf's slug")
        lines = text.splitlines()
        if not lines or not lines[0].startswith("# "):
            p.error(f"{where}: the first line must be the title, '# ...'")
        if sum(1 for line in lines if line.startswith("# ")) > 1:
            p.error(f"{where}: only one '# ' title")
        for n, line in enumerate(lines, 1):
            if line.lstrip().startswith("<"):
                p.error(f"{where}:{n}: no raw HTML; use the Markdown subset (README.md)")
            if line.startswith("###"):
                p.error(f"{where}:{n}: use '## ' for headings; deeper levels are not supported")
            for _text, href in INLINE_LINK_RE.findall(line):
                if href.startswith("http://"):
                    p.error(f"{where}:{n}: insecure link {href}")
            if INLINE_LINK_RE.sub("", line).count("*") % 2:
                p.error(f"{where}:{n}: unpaired * (each *italic* or **bold** needs a closing mark)")
            elif any(stray_marks(part) for part in link_parts(line)):
                p.error(f"{where}:{n}: *italic* or **bold** must open and close on the same side of a "
                        "link, or inside its text")
    return p


# ------------------------------------------------------------------ files kept with a page

TITLE_BLOCK_RE = re.compile(r'<header id="title-block-header">(.*?)</header>', re.S)
DOI_LINK_RE = re.compile(r'href="(https://doi\.org/[^"]+)"')


def load_kept():
    """{path under _site: source file} for every file under files/ (files/<slug>/x is served at /<slug>/x)."""
    if not FILES.is_dir():
        return {}
    return {f.relative_to(FILES).as_posix(): f for f in sorted(FILES.rglob("*")) if f.is_file()}


def check_kept(kept, standalone):
    """Before building: each kept file sits under a standalone page's slug, is HTML or PDF, has a
    plain name, and does not take the place of the page itself."""
    p = Problems()
    for rel in kept:
        parts = rel.split("/")
        where = f"files/{rel}"
        if len(parts) < 2 or parts[0] not in standalone:
            p.error(f"{where}: a kept file goes under files/<slug>/, where pages/<slug>.md exists")
            continue
        if pathlib.PurePosixPath(rel).suffix not in KEPT_SUFFIXES:
            p.error(f"{where}: only .html and .pdf files can be kept with a page")
        if rel == f"{parts[0]}/index.html":
            p.error(f"{where}: would replace the page built from pages/{parts[0]}.md")
        if not all(ID_RE.match(x) for x in parts[1:-1]) or not KEPT_NAME_RE.match(parts[-1]):
            p.error(f"{where}: use lowercase letters, digits and hyphens (and dots in the file name)")
    return p


def inline_md(text):
    """Escape text, then apply [links](...), **bold** and *italic*."""
    def marks(s):
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        return re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)

    out, pos = [], 0
    for m in INLINE_LINK_RE.finditer(text):
        out.append(marks(esc(text[pos:m.start()])))
        out.append(f'<a href="{esc(m.group(2))}">{marks(esc(m.group(1)))}</a>')
        pos = m.end()
    out.append(marks(esc(text[pos:])))
    return "".join(out)


def page_body(text):
    """(title, lead, html): '# title', '> lead' paragraphs, '## ' sections, '- ' lists, paragraphs."""
    blocks, cur = [], []
    for line in text.splitlines():
        if line.strip():
            cur.append(line.rstrip())
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    title, lead, out, open_section = "", "", [], False
    for block in blocks:
        first = block[0]
        if first.startswith("# "):
            title = first[2:].strip()
            out.append(f"<h1>{inline_md(title)}</h1>")
            block = block[1:]
            if not block:
                continue
            first = block[0]
        if first.startswith("## "):
            if open_section:
                out.append("</section>")
            out.append(f'<section class="group prose"><h2>{inline_md(first[3:].strip())}</h2>')
            open_section = True
            block = block[1:]
            if not block:
                continue
            first = block[0]
        if first.startswith("> "):
            para = " ".join(line[2:].strip() for line in block)
            lead = lead or INLINE_LINK_RE.sub(r"\1", para).replace("*", "")
            out.append(f'<p class="lead">{inline_md(para)}</p>')
        elif first.startswith("- "):
            items, item = [], []
            for line in block:
                if line.startswith("- "):
                    if item:
                        items.append(" ".join(item))
                    item = [line[2:].strip()]
                else:
                    item.append(line.strip())
            items.append(" ".join(item))
            out.append("<ul>" + "".join(f"<li>{inline_md(i)}</li>" for i in items) + "</ul>")
        else:
            out.append(f"<p>{inline_md(' '.join(line.strip() for line in block))}</p>")
    if open_section:
        out.append("</section>")
    return title, lead, '<div class="prose">' + "".join(out) + "</div>"


# ------------------------------------------------------------------ helpers

def esc(text):
    return html.escape(str(text), quote=True)


def notice_html(shelf, link=None):
    """A shelf's seasonal notice: a framed box with a heading, its *titles* in bold."""
    parts = esc(shelf["notice"]).split("*")
    text = "".join(f"<strong>{t}</strong>" if i % 2 else t for i, t in enumerate(parts))
    title = ""
    if shelf.get("notice_title"):
        title = f'<p class="notice-title">{esc(shelf["notice_title"])}</p>'
    more = f'<a class="notice-link" href="{esc(link)}">See the {esc(shelf["title"])}</a>' if link else ""
    label = esc(shelf.get("notice_title") or "Notice")
    return f'<aside class="notice" aria-label="{label}">{title}<p>{text}</p>{more}</aside>'


def visible(b):
    return b.get("show", "listed") != "hidden"


def full_title(b):
    return f"{b['title']}: {b['subtitle']}" if b.get("subtitle") else b["title"]


def amazon(site, asin):
    return f"https://{site['amazon']}/dp/{asin}"


def doi_url(doi):
    return f"https://doi.org/{doi}"


def link_li(href, text, cls, label):
    return f'<li><a class="{cls}" href="{esc(href)}" aria-label="{esc(label)}">{esc(text)}</a></li>'


class Catalog:
    def __init__(self, cat):
        self.site = cat["site"]
        self.shelves = cat["shelf"]
        self.books = cat["book"]
        self.by_id = {b["id"]: b for b in self.books}
        self.extras = {}  # book id -> free records that supplement it (shown ones only)
        for b in self.books:
            if b.get("supplements") and visible(b):
                self.extras.setdefault(b["supplements"], []).append(b)

    def shown_on(self, slug):
        return [b for b in self.books if b["shelf"] == slug and visible(b)]

    def live_shelves(self):
        return [s for s in self.shelves if self.shown_on(s["slug"])]


# ------------------------------------------------------------------ rendering

def book_links(cat, b):
    """The list of links for one title, in a fixed order."""
    site, name = cat.site, full_title(b)
    items = []
    if b.get("kindle"):
        items.append(link_li(amazon(site, b["kindle"]), "Kindle", "buy", f"{name}, Kindle edition on Amazon"))
    if b.get("paperback"):
        items.append(link_li(amazon(site, b["paperback"]), "Paperback", "buy", f"{name}, paperback on Amazon"))
    if b.get("doi"):
        if b.get("kindle") or b.get("paperback"):
            text = b.get("doi_label", "Free edition")
            label = f"{name}, {text.lower()} on Zenodo"
        else:
            text = "Read free on Zenodo"
            label = f"{name}, free on Zenodo"
        items.append(link_li(doi_url(b["doi"]), text, "free", label))
    if b.get("page"):
        # A standalone page of this site, linked from the root so the same link works on every
        # page that shows the card (home, shelf) and on both addresses.
        text = b.get("page_label", "More about this title")
        items.append(link_li(f"/{b['page']}/", text, "free", f"{name}, {text.lower()}"))
    for extra in cat.extras.get(b["id"], []):
        items.append(link_li(doi_url(extra["doi"]), extra["link"], "free",
                             f"{full_title(extra)}, free on Zenodo"))
    if b.get("free_url"):
        text = b.get("free_label", "Free download")
        items.append(link_li(b["free_url"], text, "free", f"{name}, {text.lower()}"))
    if b.get("code"):
        items.append(link_li(b["code"], "Companion code", "code", f"{name}, companion code on GitHub"))
    return f'<ul class="links">{"".join(items)}</ul>'


def card(cat, b, heading="h3"):
    parts = [f'<article class="book" id="{esc(b["id"])}">']
    if b.get("number"):
        parts.append(f'<p class="label">{esc(b["number"])}</p>')
    parts.append(f'<{heading} class="title">{esc(b["title"])}</{heading}>')
    if b.get("subtitle"):
        parts.append(f'<p class="subtitle">{esc(b["subtitle"])}</p>')
    if b.get("author"):
        parts.append(f'<p class="author">by {esc(b["author"])}</p>')
    if b.get("blurb"):
        parts.append(f'<p class="blurb">{esc(b["blurb"])}</p>')
    parts.append(book_links(cat, b))
    parts.append("</article>")
    return "".join(parts)


def cards(cat, books, heading="h3"):
    return '<div class="cards">' + "".join(card(cat, b, heading) for b in books) + "</div>"


def path_html(cat, shelf, heading="h2"):
    """A shelf's path: its books as numbered steps, each with its one line and free links only."""
    steps = [cat.by_id[i] for i in shelf["path"]]
    sub_h = "h3" if heading == "h2" else "h4"
    out = [f'<section class="group path" aria-label="{esc(shelf["path_title"])}">'
           f'<{heading}>{esc(shelf["path_title"])}</{heading}>']
    if shelf.get("path_intro"):
        out.append(f'<p>{esc(shelf["path_intro"])}</p>')
    out.append('<ol class="steps">')
    for n, b in enumerate(steps, 1):
        name = full_title(b)
        links = []
        if b.get("page"):
            links.append(link_li(f"/{b['page']}/read/", "Read online", "free", f"{name}, read online on this site"))
        what = "Free PDF" if b.get("page") else "Free edition"
        links.append(link_li(doi_url(b["doi"]), f"{what} (Zenodo)", "free", f"{name}, {what.lower()} on Zenodo"))
        if b.get("page"):
            links.append(link_li(f"/{b['page']}/", "About this guide", "free", f"{name}, its page on this site"))
        out.append(f'<li class="step"><span class="step-no" aria-hidden="true">{n}</span><div>'
                   f'<{sub_h} class="title">{esc(b["title"])}</{sub_h}>'
                   + (f'<p class="subtitle">{esc(b["subtitle"])}</p>' if b.get("subtitle") else "")
                   + f'<p class="blurb">{esc(b["path_line"])}</p><ul class="links">{"".join(links)}</ul></div></li>')
    out.append("</ol>")
    count = {2: "two", 3: "three", 4: "four", 5: "five"}.get(len(steps), str(len(steps)))
    out.append(f'<p class="path-more"><a href="/{esc(shelf["path_page"])}/">How the {count} readings fit together</a></p>')
    out.append("</section>")
    return "".join(out)


def plays_table(cat, books):
    rows, order = {}, []
    for b in books:
        if b["play"] not in rows:
            rows[b["play"]] = {}
            order.append(b["play"])
        rows[b["play"]][b["kind"]] = b
    out = ['<div class="table-wrap"><table class="plays"><thead><tr><th scope="col">Play</th>'
           '<th scope="col">Annotated edition</th>'
           '<th scope="col">Dictionary, pronunciation and study guide</th></tr></thead><tbody>']
    for play in order:
        out.append(f'<tr><th scope="row">{esc(play)}</th>')
        for kind in ("annotated", "guide"):
            b = rows[play].get(kind)
            out.append(f"<td>{book_links(cat, b)}</td>" if b else '<td class="none" aria-label="Not available">–</td>')
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def shelf_body(cat, shelf):
    books = cat.shown_on(shelf["slug"])
    # Cards: titles on Amazon, free downloads kept outside Zenodo (free_url), and titles with a page here.
    sell = [b for b in books if b.get("kindle") or b.get("paperback") or b.get("free_url") or b.get("page")]
    out = [f'<h1>{esc(shelf["title"])}</h1>']
    if shelf.get("intro"):
        out.append(f'<p class="lead">{esc(shelf["intro"])}</p>')
    if shelf.get("notice"):
        out.append(notice_html(shelf))
    if shelf.get("path"):
        out.append(path_html(cat, shelf))

    groups = shelf.get("groups", [])
    # A book in the shelf's path with no group is shown in the path only, not again as a card.
    ungrouped = [b for b in sell if not b.get("group") and b["id"] not in shelf.get("path", [])]
    if ungrouped:
        out.append(cards(cat, ungrouped, "h2" if not groups else "h3"))
    for g in groups:
        members = [b for b in sell if b.get("group") == g]
        if not members:
            continue
        out.append(f'<section class="group"><h2>{esc(g)}</h2>')
        if shelf.get("layout") == "plays":
            in_play = [b for b in members if b.get("play")]
            others = [b for b in members if not b.get("play")]
            if in_play:
                out.append(plays_table(cat, in_play))
            if others:
                out.append(cards(cat, others))
        else:
            out.append(cards(cat, members))
        out.append("</section>")

    if shelf.get("free_list"):
        free = [b for b in books if b.get("doi")]
        if free:
            out.append('<section class="group"><h2>Free on Zenodo</h2>'
                       '<p>Open-access editions, quick-start guides, lessons and workbooks, each with a DOI.</p>')
            if cat.site.get("zenodo_note"):
                out.append(f'<p class="zenodo-note">{esc(cat.site["zenodo_note"])}</p>')
            # With free_groups, the list comes under those headings, in their order; otherwise one list.
            parts = [(g, [b for b in free if b.get("free_group") == g["title"]]) for g in shelf.get("free_groups", [])]
            if not parts:
                parts = [(None, free)]
            for g, members in parts:
                if not members:
                    continue
                if g:
                    out.append(f'<h3 class="free-head">{esc(g["title"])}</h3>')
                    if g.get("note"):
                        out.append(f'<p class="free-note">{esc(g["note"])}</p>')
                out.append('<ul class="free-list">')
                for b in members:
                    tail = ""
                    if b.get("kindle") or b.get("paperback"):
                        label = b.get("doi_label", "Free edition").lower()
                        tail = f' <span class="note">({esc(label)}; also on Amazon)</span>'
                    out.append(f'<li><a href="{esc(doi_url(b["doi"]))}">{esc(full_title(b))}</a>{tail}</li>')
                out.append("</ul>")
            out.append("</section>")
    return "".join(out)


def home_body(cat):
    site = cat.site
    out = [f'<h1>{esc(site.get("tagline", site["title"]))}</h1>']
    if site.get("intro"):
        out.append(f'<p class="lead">{esc(site["intro"])}</p>')
    for s in cat.live_shelves():
        if s.get("notice"):
            out.append(notice_html(s, link=f'{s["slug"]}/'))
    featured = [b for b in cat.books if b.get("show") == "featured"]
    home_paths = [s for s in cat.live_shelves() if s.get("path") and s.get("path_home")]
    if featured or home_paths:
        out.append('<section class="group"><h2>Start here</h2>')
        for s in home_paths:
            out.append(path_html(cat, s, heading="h3"))
        if featured:
            out.append(cards(cat, featured))
        out.append("</section>")
    out.append('<section class="group"><h2>Shelves</h2><div class="cards shelves">')
    for s in cat.live_shelves():
        books = cat.shown_on(s["slug"])
        on_amazon = sum(1 for b in books if b.get("kindle") or b.get("paperback"))
        free = sum(1 for b in books if b.get("doi"))
        downloads = sum(1 for b in books if b.get("free_url") and not (b.get("kindle") or b.get("paperback")))
        counts = []
        if on_amazon:
            counts.append(f"{on_amazon} on Amazon")
        if free:
            counts.append(f"{free} free on Zenodo")
        if downloads:
            counts.append(f"{downloads} free download" + ("s" if downloads > 1 else ""))
        out.append(f'<a class="shelf" href="{esc(s["slug"])}/"><span class="title">{esc(s["title"])}</span>'
                   f'<span class="intro">{esc(s.get("intro", ""))}</span>'
                   f'<span class="count">{esc(" · ".join(counts))}</span></a>')
    out.append("</div></section>")
    return "".join(out)


def disclaimers_for(cat, books):
    seen = []
    for b in books:
        for x in [b] + cat.extras.get(b["id"], []):
            d = x.get("disclaimer")
            if d and d not in seen:
                seen.append(d)
    return seen


def page(cat, *, title, body, depth, current, disclaimers, canonical, prefix=None, description=None):
    """depth: how many folders below the site root the page lives; prefix overrides it
    (the 404 page is served at any path, so it uses root-absolute links)."""
    site = cat.site
    up = prefix if prefix is not None else "../" * depth
    nav = []
    for s in cat.live_shelves():
        attr = ' aria-current="page"' if s["slug"] == current else ""
        nav.append(f'<li><a href="{up}{esc(s["slug"])}/"{attr}>{esc(s["menu"])}</a></li>')
    contact = []
    contact.append(f'<li><a href="{up}three-checks/">Three Checks app</a></li>')
    if site.get("email"):
        contact.append(f'<li><a href="mailto:{esc(site["email"])}">{esc(site["email"])}</a></li>')
    for key, text in (("github", "GitHub"), ("youtube", "YouTube"), ("zenodo", "Zenodo")):
        if site.get(key):
            contact.append(f'<li><a href="{esc(site[key])}">{text}</a></li>')
    if site.get("orcid"):
        contact.append(f'<li><a href="https://orcid.org/{esc(site["orcid"])}">ORCID {esc(site["orcid"])}</a></li>')
    notes = "".join(f'<p class="disclaimer">{esc(d)}</p>' for d in disclaimers)
    year = datetime.date.today().year
    full = title if title == site["title"] else f"{title} | {site['title']}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full)}</title>
<meta name="description" content="{esc(description or site.get('intro', ''))}">
<link rel="canonical" href="{esc(canonical)}">
<link rel="stylesheet" href="{up}assets/style.css">
<link rel="icon" href="{up}assets/favicon.svg" type="image/svg+xml">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site">
<div class="wrap">
<a class="brand" href="{up or './'}">{esc(site['title'])}</a>
<nav aria-label="Shelves"><ul>{"".join(nav)}</ul></nav>
</div>
</header>
<main id="main" class="wrap">
{body}
</main>
<footer class="site">
<div class="wrap">
<ul class="contact">{"".join(contact)}</ul>
<p>© {year} {esc(site['author'])}. Books are sold on Amazon; free editions are on Zenodo.</p>
{notes}
</div>
</footer>
</body>
</html>
"""


def build(cat, standalone=None, kept=None):
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for f in ASSETS.iterdir():
        if f.is_file():
            shutil.copy2(f, OUT / "assets" / f.name)
    site = cat.site
    pages = {}

    featured = [b for b in cat.books if b.get("show") == "featured"]
    pages["index.html"] = page(cat, title=site["title"], body=home_body(cat), depth=0, current=None,
                               disclaimers=disclaimers_for(cat, featured), canonical=site["url"] + "/")
    for s in cat.live_shelves():
        books = cat.shown_on(s["slug"])
        pages[f"{s['slug']}/index.html"] = page(
            cat, title=s["title"], body=shelf_body(cat, s), depth=1, current=s["slug"],
            disclaimers=disclaimers_for(cat, books), canonical=f"{site['url']}/{s['slug']}/")
    extra_urls = []
    for slug, text in (standalone or {}).items():
        title, lead, body = page_body(text.replace("@ZENODO_NOTE@", site.get("zenodo_note", "")))
        url = f"{site['url']}/{slug}/"
        pages[f"{slug}/index.html"] = page(cat, title=title, body=body, depth=1, current=None,
                                           disclaimers=[], canonical=url, description=lead or None)
        extra_urls.append(url)
    pages["404.html"] = page(
        cat, title="Page not found",
        body='<h1>Page not found</h1><p class="lead">That page is not here. '
             f'<a href="{esc(site["url"])}/">Go to the home page</a>.</p>',
        depth=0, current=None, disclaimers=[], canonical=site["url"] + "/", prefix="/")

    for rel, text in pages.items():
        path = OUT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for rel, src in (kept or {}).items():
        path = OUT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, path)
        if rel.endswith(".html"):
            extra_urls.append(f"{site['url']}/{rel.removesuffix('index.html')}")

    urls = [site["url"] + "/"] + [f"{site['url']}/{s['slug']}/" for s in cat.live_shelves()] + extra_urls
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{esc(u)}</loc></url>\n" for u in urls)
        + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site['url']}/sitemap.xml\n",
                                    encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    return pages


# ------------------------------------------------------------------ output checks

HREF_RE = re.compile(r'href="([^"]+)"')
TAG_RE = re.compile(r"<[^>]+>")


def link_target(rel, href):
    """The file in _site/ that a relative or root-absolute link on page `rel` opens."""
    if href.startswith("/"):
        target = OUT / href.lstrip("/")
    else:
        target = (OUT / rel).parent / href
    if href.endswith("/") or href in ("./", ""):
        target = target / "index.html"
    return target.resolve()


def check_kept_output(kept, text_all):
    """After building: each kept file is linked from its page; a kept HTML file's own links work, and
    any DOI in its title block (a release's DOI) is linked from its page, so the two cannot drift apart."""
    p = Problems()
    for rel in kept:
        page_rel = f"{rel.split('/')[0]}/index.html"
        page_text = text_all.get(page_rel, "")
        local = [h for h in HREF_RE.findall(page_text) if not h.startswith(("https://", "mailto:", "#"))]
        opened = {link_target(page_rel, h) for h in local}
        if (OUT / rel).resolve() not in opened:
            p.error(f"files/{rel} is not linked from {page_rel}")
        if not rel.endswith(".html"):
            continue
        text = (OUT / rel).read_text(encoding="utf-8")
        for href in HREF_RE.findall(text):
            if href.startswith(("https://", "mailto:", "#")):
                continue
            if href.startswith("http://"):
                p.error(f"files/{rel}: insecure link {href}")
            elif not link_target(rel, href).exists():
                p.error(f"files/{rel}: link '{href}' does not resolve")
        block = TITLE_BLOCK_RE.search(text)
        for doi in DOI_LINK_RE.findall(block.group(1) if block else ""):
            if f'href="{doi}"' not in page_text:
                p.error(f"{page_rel} does not link {doi}, the DOI on the title page of files/{rel}")
    return p


def check_output(cat, pages, kept=None):
    p = Problems()
    text_all = {rel: (OUT / rel).read_text(encoding="utf-8") for rel in pages}
    kept = kept or {}
    kept_html = [(OUT / rel).read_text(encoding="utf-8") for rel in kept if rel.endswith(".html")]
    blob = "".join(list(text_all.values()) + kept_html)
    counts = {"amazon": 0, "doi": 0}

    for b in cat.books:
        targets = [f"/dp/{b[f]}" for f in ("kindle", "paperback") if b.get(f)]
        if b.get("doi"):
            targets.append(doi_url(b["doi"]))
        if not visible(b):
            for t in targets:
                if t in blob:
                    p.error(f"hidden '{b['id']}' leaked: {t} appears in the site")
            continue
        if b.get("free_url"):
            targets.append(b["free_url"])
        if b.get("page"):
            targets.append(f'href="/{b["page"]}/"')
        homes = [f"{b['shelf']}/index.html"]
        if b.get("show") == "featured":
            homes.append("index.html")
        for rel in homes:
            for t in targets:
                if t not in text_all.get(rel, ""):
                    p.error(f"'{b['id']}': {t} is missing from {rel}")
        if b.get("supplements") and visible(cat.by_id[b["supplements"]]):
            rel = f"{cat.by_id[b['supplements']]['shelf']}/index.html"
            if f'{doi_url(b["doi"])}" aria-label' not in text_all[rel]:
                p.error(f"'{b['id']}' is not on the card of '{b['supplements']}'")

    for s in cat.live_shelves():
        if not s.get("free_list"):
            continue
        text = text_all.get(f"{s['slug']}/index.html", "")
        section = text.split("<h2>Free on Zenodo</h2>", 1)[-1].split("</section>", 1)[0]
        heads = [g["title"] for g in s.get("free_groups", [])]
        for b in cat.shown_on(s["slug"]):
            if not b.get("doi"):
                continue
            link = f'<a href="{doi_url(b["doi"])}">'
            if section.count(link) != 1:
                p.error(f"'{b['id']}' should be listed once in the free list of {s['slug']}/")
            elif heads:
                before = section.split(link, 1)[0]
                last = max(heads, key=lambda h: before.rfind(f'>{esc(h)}</h3>'))
                if before.rfind(f'>{esc(last)}</h3>') < 0 or last != b.get("free_group"):
                    p.error(f"'{b['id']}' is not under '{b.get('free_group')}' in the free list of {s['slug']}/")

    for s in cat.live_shelves():
        if not s.get("path"):
            continue
        for rel in [f"{s['slug']}/index.html"] + (["index.html"] if s.get("path_home") else []):
            text = text_all.get(rel, "")
            bands = re.findall(r'<section class="group path".*?</section>', text, re.S)
            if len(bands) != 1:
                p.error(f"{rel}: the path of '{s['slug']}' should appear once")
                continue
            if "/dp/" in bands[0]:
                p.error(f"{rel}: the path of '{s['slug']}' must not link a store")
            for bid in s["path"]:
                if doi_url(cat.by_id[bid]["doi"]) not in bands[0]:
                    p.error(f"{rel}: the path of '{s['slug']}' lacks the free edition of '{bid}'")

    # A direct link to a file on Zenodo (zenodo.org/records/<n>/files/...) must belong to a DOI that
    # the same page links, so the two can't drift apart when a new version comes out.
    for rel, text in text_all.items():
        linked = {d.rsplit(".", 1)[-1] for d in re.findall(r'href="https://doi\.org/10\.5281/(zenodo\.\d+)"', text)}
        for rec in re.findall(r'href="https://zenodo\.org/records/(\d+)/files/[^"]+"', text):
            if rec not in linked:
                p.error(f"{rel}: a file link to Zenodo record {rec}, but the page doesn't link DOI 10.5281/zenodo.{rec}")

    disclaimers = {b["disclaimer"] for b in cat.books if b.get("disclaimer")}
    for rel, text in text_all.items():
        counts["amazon"] += text.count(f"https://{cat.site['amazon']}/dp/")
        counts["doi"] += text.count("https://doi.org/")
        words = html.unescape(TAG_RE.sub(" ", text))
        if re.search(r"\bAP\b(?!®)", words):
            p.error(f"{rel}: 'AP' without ® (the College Board's marks are never abbreviated or bare)")
        if "AP®" in words and not any(d in words for d in disclaimers):
            p.error(f"{rel}: mentions AP® but has no College Board disclaimer")
        for href in HREF_RE.findall(text):
            if href.startswith(("https://", "mailto:", "#")):
                continue
            if href.startswith("http://"):
                p.error(f"{rel}: insecure link {href}")
                continue
            if not link_target(rel, href).exists():
                p.error(f"{rel}: link '{href}' does not resolve")
    kp = check_kept_output(kept, text_all)
    p.errors += kp.errors
    return p, counts


# ------------------------------------------------------------------ main

def report(p):
    for n in p.notes:
        print(f"note: {n}")
    for e in p.errors:
        print(f"ERROR: {e}", file=sys.stderr)
    return not p.errors


def main(argv):
    raw = load_catalog()
    if not report(check_catalog(raw)):
        sys.exit("catalog.toml has problems; nothing was built.")
    standalone = load_pages()
    if not report(check_pages(standalone, raw)):
        sys.exit("pages/ has problems; nothing was built.")
    kept = load_kept()
    if not report(check_kept(kept, standalone)):
        sys.exit("files/ has problems; nothing was built.")
    cat = Catalog(raw)
    shown = sum(1 for b in cat.books if visible(b))
    summary = (f"titles={len(cat.books)} shown={shown} hidden={len(cat.books) - shown} "
               f"featured={sum(1 for b in cat.books if b.get('show') == 'featured')}")
    if "--check" in argv:
        print(f"CATALOG_OK {summary} standalone={len(standalone)} kept_files={len(kept)}")
        return
    pages = build(cat, standalone, kept)
    problems, counts = check_output(cat, pages, kept)
    if not report(problems):
        sys.exit("The built site failed its checks; do not publish it.")
    print(f"SITE_OK {summary} pages={len(pages)} kept_files={len(kept)} "
          f"amazon_links={counts['amazon']} doi_links={counts['doi']}")
    print(f"Built {OUT.relative_to(ROOT)}/. Preview: python3 -m http.server -d _site 8000")


if __name__ == "__main__":
    main(sys.argv[1:])
