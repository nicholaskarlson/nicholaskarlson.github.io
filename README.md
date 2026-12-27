# NEKpress: books by Nicholas Elliott Karlson

The source of the NEKpress site, published by GitHub at **https://nicholaskarlson.github.io/**.
That is the site's permanent address: give it to readers, print it in books, and put it on the
Amazon author page and the Zenodo community.

**Never give this repository a custom domain.** If it had one, every nicholaskarlson.github.io link
would redirect to that domain, and a lapsed domain would break them all. nekpress.ca can point
*here* from elsewhere, and if it ever lapses, nothing on this site changes. The address also
depends on the GitHub username, so don't rename the account. The most permanent pointers of all
are the Zenodo DOIs, so keep citing those in books too.

There is no WordPress, database or theme. `catalog.toml` lists every title. `build.py` (Python
standard library only) checks it, writes the pages into `_site/`, checks what it wrote, and GitHub
publishes the result.

## How nekpress.ca shows this site (since December 10, 2026)

- **What a visitor sees:** nekpress.ca shows a copy of this site, with nekpress.ca in the address
  bar. Every time the "Site" workflow publishes github.io, its last job, `mirror`, pushes the same
  pages to the `site` branch of the small repository `nicholaskarlson/nekpress-ca`. GitHub Pages
  serves that branch at nekpress.ca.
- **Addresses the site has no page for** forward to the same path here, for example a project site
  such as nekpress.ca/nekpress-history-series/. They come from the copy's `404.html`, which is taken
  from `nekpress-ca`'s `main` branch.
- **Search engines:** every page's canonical link names nicholaskarlson.github.io, so they list
  this address.
- **If nekpress.ca ever lapses,** only the copy stops; nothing on this site changes. If the mirror
  job fails, github.io is already published and nekpress.ca keeps the previous copy until the next
  run.
- **The key:** the job pushes with a deploy key.
  - Its public half is on `nekpress-ca` (Settings → Deploy keys, write access).
  - Its private half is this repository's Actions secret `NEKPRESS_CA_DEPLOY_KEY`.
  - Deploy keys don't expire. To replace one, make a new pair, add the public half to `nekpress-ca`,
    set the secret again, and delete the old key.
- **To fall back to plain forwarding:** set `nekpress-ca`'s Pages branch back to `main`. Its
  `index.html` and `404.html` forward every address to the same path here.
- **The domain:** nekpress.ca is registered at Namecheap, paid to February 22, 2030, with
  auto-renew on.
- **Its DNS** (Namecheap, Advanced DNS) points at GitHub Pages:
  - four A records for `@`: 185.199.108.153, 185.199.109.153, 185.199.110.153 and 185.199.111.153;
  - a CNAME for `www` to `nicholaskarlson.github.io`;
  - GitHub's TXT record `_github-pages-challenge-nicholaskarlson`. It keeps the domain verified on
    the account, so leave it in place.
- **The 10 December 2026 slip:** that evening the domain was set on this repository for a few
  hours, against the rule above, and moved to `nekpress-ca` the same night.

## How the links are handled

- **One entry per title.** All 56 titles on the KDP Bookshelf (November 26, 2026) and the 8 free
  records that exist only on Zenodo are in `catalog.toml`, 64 entries in all. The History Series
  entries were added later (68 entries on December 10, 2026), nine free preview lessons on
  December 13 (77 entries), and *Proof of Marriage* that evening (78 entries). The NEKpress
  Economics Series shelf came on December 22, 2026 (W4), with *Why the Fed Was Built*, its course
  guide and its evidence ledger (81 entries).
- **Every title has a shelf and a visibility.** `show = "featured"` puts it on its shelf page and
  the home page. `"listed"` (the default) puts it on its shelf page. `"hidden"` keeps it in the
  catalog as a record but leaves it off the site entirely, and the build checks that none of its
  ASINs or DOIs leak onto any page. Hidden now: the two Douay–Rheims titles, the two Ubuntu drafts,
  and the 2016 and 2023 drafts. A shelf with nothing shown gets no page and no menu entry, which is
  why there is no Religious Studies page.
- **Only identifiers are stored.** The catalog keeps ASINs and DOIs, not URLs. Every Amazon link is
  `https://<amazon>/dp/<ASIN>`, and `amazon` is set once in `[site]`. KDP gives a book the same ASIN
  in every Amazon store, so changing `www.amazon.com` to `www.amazon.ca` moves the whole site to
  the other store. Every Zenodo link is `https://doi.org/<DOI>`.
- **Free records attach to their book.** A quick-start guide, workbook, teacher's guide or preview
  lesson has `supplements = "<book id>"`. It then shows as a green link on that book's card and in
  the "Free on Zenodo" list, but its DOI is written only once.
- **Shakespeare is one row per play.** Each annotated edition and its dictionary, pronunciation and
  study guide share a row, and the plays are grouped as in the First Folio.
- **A free file kept outside Zenodo** (added December 8, 2026) has `free_url`, an `https://`
  link, and `free_label`, its link text (default "Free download"). It shows as a green link on its
  card, and a title with only a `free_url` still gets a card. The first is the worksheet from *The
  Strangers Who Made Us*, kept in the public repository `nicholaskarlson/nekpress-history-series`,
  which GitHub publishes as its own project site at
  https://nicholaskarlson.github.io/nekpress-history-series/. The History Series books are printed
  with this site's address beside NEKpress.ca, so keep both working (see above).
- **A page of this site** (added December 22, 2026) has `page`, the slug of a standalone page
  (`"fed-guide"`) or a folder kept under it (`"fed-guide/read"`), and `page_label`, its link text
  (default "More about this title"). It shows as a green link on the card, written from the site's
  root (`/fed-guide/`) so the same link works on the home page, the shelf and both addresses, and
  a title with only a `page` still gets a card. *Why the Fed Was Built* links its course guide's
  page this way, and the guide's card links its web edition.
- **No prices.** They differ from store to store and they change, so the pages link to Amazon and
  let Amazon show the price.

## Everyday changes

| To... | Do this in `catalog.toml` |
| --- | --- |
| add a book | copy a similar `[[book]]` entry, then change its id, titles and ASINs |
| hide or show a title | set `show = "hidden"`, or delete the line to list it again |
| feature a title on the home page | set `show = "featured"` |
| publish a draft | add its ASINs and delete `show = "hidden"` |
| change the Amazon store | edit `amazon` in `[site]` |
| add a shelf | add a `[[shelf]]` and point books at its slug |
| list a free file kept outside Zenodo | give the entry `free_url` (and `free_label` for the link text) |
| link a standalone page from a card | give the entry `page` (and `page_label` for the link text) |
| add or change a standalone page | edit `pages/<slug>.md` (not `catalog.toml`; see "Standalone pages" below) |
| put out a new version of the course guide's web edition | copy its HTML to `files/fed-guide/read/index.html` and put its DOI on `pages/fed-guide.md` (see "Files kept with a page") |
| sort a shelf's free list under headings | give the `[[shelf]]` `free_groups` (each a `title` and an optional `note`, in order), and each of its free records `free_group`, one of those titles. The Statistics shelf has three: Free books and courses, Companions to the books, and Preview lessons |
| show a path of free readings, in order | give the `[[shelf]]` `path` (book ids in reading order), `path_title`, an optional `path_intro`, `path_page` (a standalone page that explains the path) and, to put it in the home page's "Start here", `path_home = true`; give each book in it a `path_line`. The path shows numbered steps with free links only: Read online and About this guide for a book with a page here, and its free edition on Zenodo. A book in the path with no `group` is shown in the path only. The Statistics shelf's path is *Establishing Facts*, *Chance First* and *A Second Course*, explained on /learn-statistics/ |
| say what Zenodo is | `zenodo_note` in `[site]`: shown under "Free on Zenodo" on a shelf, and wherever a standalone page writes `@ZENODO_NOTE@` on a line of its own |
| put out a new version of *Chance First* or *A Second Course* | copy its release HTML to `files/<id>/read/index.html`, and change the version DOI and the version number everywhere on `pages/<id>.md` and `pages/learn-statistics.md`, including the direct file links (`zenodo.org/records/<number>/files/...`). `catalog.toml` keeps the concept DOI, which never changes |
| put a seasonal notice on a shelf | give the `[[shelf]]` `notice` (and `notice_title` for its heading); words between `*asterisks*` print in bold. It shows in a box on that shelf's page and on the home page; delete the two lines when the season is over |

Then run `python3 build.py`, and commit and push. On GitHub you can also edit `catalog.toml` in the
browser and commit. The workflow builds and checks the site and publishes it. If a check fails,
nothing is published and the old site stays up.

**Nine DOIs are still version DOIs** (`version_doi = true`), so each time they link to that one
version: *Establishing Facts*, the Causal open edition, and seven of the free preview lessons. (The
two jamovi workbooks got their concept DOIs on December 27, 2026, W7: Volume 1 10.5281/zenodo.22262047,
Volume 2 10.5281/zenodo.22286928.) Each record's page on Zenodo shows the concept DOI under "Cite all versions".
Paste it in and delete the `version_doi` line. The build prints a reminder until all are done.

## Standalone pages

A few addresses are printed in books and need a page of their own, outside the shelves. Each is a
file `pages/<slug>.md` and becomes `/<slug>/` on both addresses (and so at `nekpress.ca/<slug>/`
too). Standalone pages are not in the menu; they are in the sitemap.

- **`pages/fed-guide.md` → `/fed-guide/`** (added December 19, 2026). *Why the Fed Was Built*
  prints nekpress.ca/fed-guide on its front-matter page "The Course Guide", on its back cover and
  in "Using This Book in a Course". It is also the book's page for its release gate
  (`website.economics_page` in the book's `book_metadata.json`), so before the book is released it
  must link the course guide's DOI and the evidence ledger's DOI. Since December 21, 2026 (W2) it
  links the guide's web edition at `/fed-guide/read/`, version 1.0's DOI and the public repository.
  Since December 22, 2026 (W3) it also links the guide's concept DOI (all versions,
  10.5281/zenodo.25515495) and the evidence ledger's DOI (10.5281/zenodo.25538999), which the
  book's release check needs. Since December 22, 2026 (W4) its section "The book" links the
  paperback and the Kindle edition on Amazon and the Economics shelf, whose cards link back to it.
- **`pages/discuss.md` → `/discuss/`** (added December 21, 2026). "Join the Discussion": where
  readers discuss the schools of economic thought, in the GitHub repository `econ-ideas`, with
  what GitHub is and the house rules. Taken from that repository's `docs/DISCUSS_PAGE.md`.
  Since December 26, 2026 (W5) it also has a section for the two free statistics guides, whose
  discussion is the repository `stats-ideas`.
- **`pages/learn-statistics.md` → `/learn-statistics/`** (added December 26, 2026, W5). "Learn
  Statistics, Free: Three Open Readings": the free path, *Establishing Facts*, *Chance First* and
  *A Second Course*, in order, with free links only. The Statistics shelf's `path_page`.
- **`pages/chance-first.md` → `/chance-first/`** and **`pages/second-course.md` →
  `/second-course/`** (added December 26, 2026, W5). Each guide prints its page's address
  (nekpress.ca/chance-first, nekpress.ca/second-course). Each page links its web edition at
  `read/`, the PDF (and for *A Second Course* the ZIP of R scripts and data) straight from Zenodo,
  and version 1.0's DOI. Since December 27, 2026 (W6) each also gives its concept DOI for citing
  all versions: *Chance First* 10.5281/zenodo.25670136 (version 1.0, 10.5281/zenodo.25670137),
  *A Second Course* 10.5281/zenodo.25670065 (version 1.0, 10.5281/zenodo.25670066). The concept
  DOIs are also the ones in `catalog.toml`, so the cards and the path link them.

The files use a small subset of Markdown, which `build.py` checks:

- the first line is the title, `# ...`, and there is only one;
- `> ` starts the lead paragraph (also used as the page's description for search engines);
- `## ` starts a section; deeper headings are refused;
- `- ` starts a list item; any other block is a paragraph;
- `*italic*`, `**bold**` and `[text](https://...)` or `[text](../)` links, with every `*` paired
  on the same side of a link (`**[text](...)**` would print the stars, so it is refused);
- no raw HTML and no `http://` links.

A page's file name must not be a shelf's slug, `assets`, `index`, `404`, or the name of a
repository with its own Pages site (`longitudinal`, `nekpress-history-series`).

## Files kept with a page

A standalone page can keep files beside it. Everything under `files/<slug>/` is copied as it is to
`/<slug>/` on both addresses; `build.py` does not change it. The first is the course guide's web
edition (December 21, 2026): `files/fed-guide/read/index.html`, served at `/fed-guide/read/`. It
is the HTML file the guide's own build writes (`build/why-the-fed-course-guide.html` in its
repository), the same file that is uploaded to the guide's Zenodo record. It carries its own
styles and its mathematics, and needs nothing else from this site. Since December 26, 2026 (W5)
the two statistics guides keep theirs the same way: `files/chance-first/read/index.html` and
`files/second-course/read/index.html`, each the release HTML from its repository and the same
file as on its Zenodo record.

The rules, which `build.py` checks:

- a kept file sits under `files/<slug>/`, where `pages/<slug>.md` exists, and may not be
  `files/<slug>/index.html` (that is the page itself);
- only `.html` and `.pdf` files, with names in lowercase letters, digits, hyphens and dots;
- the page links each of its kept files;
- a kept HTML file's own links work and none is `http://`;
- if a kept HTML file prints a DOI on its title page (as each version of the course guide does),
  its page must link that DOI, so the page cannot name one version while serving another;
- no hidden title's ASIN or DOI appears in a kept file either.

The site's other checks (the AP® wording and the menu) apply only to pages the site builds.

To put out a new version of the guide's web edition, copy the new HTML over
`files/fed-guide/read/index.html`, change the DOI and version on `pages/fed-guide.md`, and run
`python3 build.py`; it refuses the page until both name the same DOI.

## Build and preview on your computer

```bash
python3 build.py                      # check, build _site/, check the result
python3 -m http.server -d _site 8000  # then open http://localhost:8000
python3 build.py --check              # check catalog.toml only
```

`build.py` needs Python 3.11 or newer for `tomllib`. Ubuntu 22.04 has 3.10, so there you'd run
`pip install tomli` first, or let GitHub do the building. A good build ends with a line like this:

```
SITE_OK titles=81 shown=75 hidden=6 featured=3 pages=11 kept_files=1 amazon_links=89 doi_links=40
```

## What the checks catch

- **In `catalog.toml`:**
  - an unknown field, which is usually a typo such as `paperbak`;
  - a malformed ASIN or DOI, or one used twice;
  - a shelf or group that doesn't exist;
  - a shown title with nothing to link to;
  - a `free_url` that is not `https://`, or a `free_label` without one;
  - a `page` with no `pages/<slug>.md`, or a `page_label` without a `page`;
  - a `supplements` that points nowhere;
  - two study guides for the same play.
  - a shelf's `notice_title` without a `notice`, or a `notice` with an unpaired `*`;
  - a path that names an unknown, hidden or off-shelf book, a book without a `path_line` or a free
    edition, a `path_line` outside any path, or a `path_page` with no page; a page that uses
    `@ZENODO_NOTE@` when `[site]` has no `zenodo_note`;
  - on a shelf with `free_groups`, a shown free record without a `free_group`, or one that names no
    heading of that shelf; a `free_group` without a `doi`, or on a shelf without `free_groups`.
- **In `files/`** (before building): a file outside a page's folder, of another kind than HTML or
  PDF, with an awkward name, or in the page's own place.
- **In the built site:**
  - a shown title whose links are missing from its page;
  - a free record listed twice, or not at all, in its shelf's free list, or under the wrong heading;
  - a path that appears more than once, links a store, or lacks a step's free edition;
  - a direct link to a file on Zenodo (`zenodo.org/records/<n>/files/...`) on a page that doesn't also
    link that record's DOI, 10.5281/zenodo.<n>, so a file link can't outlive its version;
  - a hidden title's ASIN or DOI on any page;
  - a relative link that leads nowhere;
  - an `http://` link;
  - "AP" without ®;
  - a page that mentions AP® without the College Board disclaimer;
  - a kept file that its page does not link, a broken or `http://` link in a kept HTML file, or a
    DOI on a kept file's title page that its page does not link.

## Publishing for the first time

1. On GitHub, create a **public**, empty repository named `nicholaskarlson.github.io`.
2. Put these files in it, then commit and push to `main`. Include the hidden `.github/` folder and
   `.gitignore`.
3. Go to the repository's **Settings → Pages → Build and deployment** and set **Source** to
   **GitHub Actions**. Then open the **Actions** tab and re-run the "Site" workflow if it ran before
   you made that change.
4. Open https://nicholaskarlson.github.io/. Also check that
   https://nicholaskarlson.github.io/longitudinal/ still loads. Project sites are not affected.

(Done November 26, 2026. If you use the API instead of Settings: `gh api -X PUT
repos/nicholaskarlson/nicholaskarlson.github.io/pages -f build_type=workflow`.)

A shelf's slug becomes a folder at the root of the site (`/statistics/`), so never give a shelf the
name of a repository that has its own Pages site, such as `longitudinal` or
`nekpress-history-series`.
