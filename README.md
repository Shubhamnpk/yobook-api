<div align="center">

<img src="assets/yobook-logo-sunrise.svg" alt="YoBook logo" width="116" />

# YoBook API

**Discover Nepal's educational resources. Build with an open educational catalog.**

School textbooks · Teacher guides · Curriculum · Question papers · Research · Audio

[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](.github/workflows/ci.yml)
[![Flask 3.1](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)](requirements.txt)
[![JavaScript](https://img.shields.io/badge/JavaScript-ES_Modules-F7DF1E?logo=javascript&logoColor=black)](cloudflare-worker.js)
[![Vercel](https://img.shields.io/badge/Vercel-Primary-000000?logo=vercel&logoColor=white)](DEPLOYMENT.md)
[![Cloudflare](https://img.shields.io/badge/Cloudflare-Backup-F38020?logo=cloudflare&logoColor=white)](DEPLOYMENT.md)
[![CI on main](https://github.com/Shubhamnpk/yobook-api/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Shubhamnpk/yobook-api/actions/workflows/ci.yml)
[![MIT License](https://img.shields.io/badge/License-MIT-22863A)](LICENSE)

[Explore the library](https://yobook-api.vercel.app/) · [API playground](https://yobook-api.vercel.app/playground.html) · [API reference](openapi.json) · [Contribute](CONTRIBUTING.md)

</div>

---

YoBook is an open-source educational catalog, web library and REST API for Nepal. It organizes publicly available learning resources into searchable, developer-friendly records with original source attribution. Official CEHRD learning materials are prioritized; complementary collections provide greater breadth across grades, subjects, examination authorities and historical editions.

**One catalog. Multiple ways to learn and build.** No database or API key is required for public discovery.

## Catalog at a glance

| Catalog records | Research works | Individual paper links | Paper collections |
| :---: | :---: | :---: | :---: |
| **12,918** | **25,005** | **1,174** | **122** |
| Books and education resources | Thesis and report records | Past, model and other exam resources | Original grouped catalog entries |

> [!NOTE]
> These are the counts for the catalog expansion under review on the `catalog/verified-refresh-2026-12-28` branch, not a claim about the live deployment. Papers are linked resources; a single document may contain multiple exam papers. The research catalog is separate from the book count. Check the relevant deployment's [catalog statistics](https://yobook-api.vercel.app/api/stats) and [sources](https://yobook-api.vercel.app/api/sources) for its current inventory.

## Explore what YoBook offers

| For learners and educators | For developers |
| --- | --- |
| **School books:** find resources by grade, subject, source and language. | **REST API:** compact, paginated lists and full detail responses. |
| **Teacher materials:** discover curricula, teaching guides, assessment resources and older editions. | **Stable links:** original book IDs and legacy CEHRD aliases remain supported. |
| **Exam papers:** browse individual papers by authority, subject, year and resource type, or open their original collections. | **OpenAPI and playground:** explore routes, filters and response formats before integrating. |
| **Research and audio:** discover thesis/report records and grade-wise chapter audio. | **File access:** restricted catalog-only PDF, download and audio streaming. |
| **Browser reader:** open available PDF resources and real book-cover thumbnails. | **Portable catalog:** local JSON data, Python loaders and a Cloudflare compatibility build. |

The current review branch introduces the dedicated **Papers** view and improved grade matching. The website starts with CEHRD Learning selected; switch to **All Sources** to discover the complete catalog.

## Built with YoBook

| Application | How it uses the API |
| --- | --- |
| [**BitLibrary**](https://bitlibrary.bitnepal.net/) | Nepal-focused digital library that consumes YoBook's book catalog, detail records and research sources for resource discovery. |

Building another learning tool with YoBook? Share the project in a pull request to add it to this list.

## Start developing

Use Python 3.11 (the version tested in CI). Node.js is required for the browser-script and Cloudflare compatibility tests.

```bash
git clone https://github.com/Shubhamnpk/yobook-api.git
cd yobook-api
python -m venv .venv
```

Activate the environment:

- macOS/Linux: `source .venv/bin/activate`
- Windows PowerShell: `.venv\Scripts\Activate.ps1`

```bash
python -m pip install -r requirements.txt
python api.py --host 127.0.0.1
```

| Local destination | Use it to |
| --- | --- |
| [Library](http://127.0.0.1:5000/) | Search and browse the book catalog |
| [Papers](http://127.0.0.1:5000/?view=papers) | Search individual exam resources on the review branch |
| [Playground](http://127.0.0.1:5000/playground.html) | Make API requests interactively |
| [Swagger UI](http://127.0.0.1:5000/docs) | Explore the documented API |
| [Health](http://127.0.0.1:5000/api/health) | Confirm the service is up |

The website and playground use the same-origin API, so they work in local and preview deployments without changing client URLs.

## API overview

Base URL: `https://yobook-api.vercel.app`. For unreleased features such as Papers, use the review branch locally or its authorized preview until deployed.

### Discover and browse

| Route | Purpose |
| --- | --- |
| `GET /api` | API information and endpoint list |
| `GET /api/books` | Paginated catalog |
| `GET /api/books/<id>` | Full book or grouped collection |
| `GET /api/search?q=mathematics` | Keyword search |
| `GET /api/textbooks` | Textbook records |
| `GET /api/course-materials` | Course materials |
| `GET /api/teacher-guides` | Official teacher-guide records |
| `GET /api/curriculum` | Official curriculum records |
| `GET /api/ncert` | NCERT resources |
| `GET /api/papers` | Individual exam resources (review branch) |
| `GET /api/research` · `GET /api/research/<id>` | TU theses and reports |
| `GET /api/theses` · `GET /api/theses/<id>` | Thesis-focused lists and details |
| `GET /api/gradewise-audio` | Audio by grade, subject and chapter |
| `GET /api/sources` · `GET /api/stats` · `GET /api/health` | Inventory, statistics and service health |
| `GET /openapi.json` · `GET /docs` | OpenAPI schema and Swagger UI |

Example: use the local server to try the review branch.

```bash
curl "http://127.0.0.1:5000/api/books?source=cehrd-learning&grade=5&limit=5"
curl "http://127.0.0.1:5000/api/teacher-guides?grade=4"
curl "http://127.0.0.1:5000/api/research?q=education&limit=5"
curl "http://127.0.0.1:5000/api/gradewise-audio?grade=4&subject=English"
```

### Book filters and response shape

All specialized book lists share the following query options:

| Parameter | Example value | Description |
| --- | --- | --- |
| `q` | `mathematics` | Keyword search |
| `source` | `cehrd-learning` | Exact source identifier; see `/api/sources` |
| `grade` | `10` | Grade (also accepts `Grade 10`, `Class 10`) |
| `subject` | `Science` | Subject search |
| `language` | `ne` | Language code |
| `category` | `Textbook` | Category filter |
| `page` | `2` | Page number, starting at 1 |
| `limit` | `20` | Page size; default 50, maximum 200 |
| `full` | `true` | Return full rather than compact records |

Compact lists return `{ success, data, meta }`, with `meta.page`, `limit`, `total`, `pages`, `endpoint`, and `detail` (`compact` or `full`). Each item carries an ID and detail URL.

Example excerpt:

```json
{
  "id": "cehrd-learning-g1-mathematics-40",
  "title": "Mathematics - Grade 1",
  "grade": 1,
  "subject": "Mathematics",
  "language": "en",
  "source": "cehrd-learning",
  "detailUrl": "/api/books/cehrd-g1-mathematics"
}
```

The short CEHRD detail alias and original canonical ID both resolve the same record. The API hides specifically identified Pustakalaya duplicates of official CEHRD/CDC resources. Historical editions with distinct IDs are preserved. Some Pustakalaya resources belong to multiple raw collection files; the API returns one canonical record per ID.

On the review branch, grade matching normalizes equivalent grade labels. Missing teacher-guide grades are enriched only when a title explicitly identifies one grade from 1–12, including Devanagari or Roman numerals. Existing grades, ranges and ambiguous titles are preserved; source JSON is not rewritten.

Research or thesis lists use `q`, `category`, `subcategory`, `academicLevel`, `institute`, `author`, `year`, `language`, `page`, `limit` and `full`. The thesis endpoint defaults to thesis records.

<details>
<summary><strong>Full record and download-field conventions</strong></summary>

Compact records can include the title/local title, author, grade, subject, language, source, category, material type, level, collection name, cover URL, download URL, audio URL, detail URL and question-paper count. Details return the full source record, including read/source links and available metadata.

- `downloadUrl`: a single URL or an array for multiple formats, such as EPUB, AZW3 or KEPUB.
- `chapterDownloadUrls[].downloadUrl`: NCERT chapter files.
- `question_papers[].readUrl`, `downloadUrl` or `url`: an individual linked file within an exam collection.
- `sourceUrl`: the publisher or original source page, not necessarily a downloadable file.

Use `downloadUrl` instead of the old `pdfUrl` for new catalog records. Do not add old `chapterPdfUrls` fields when writing new NCERT records. Local covers are served through `/covers/<file>`.

</details>

### Papers: explore by collection, exam, subject and year

The new Papers browser on the review branch exposes individual linked resources without changing their original grouped book records.

```bash
curl "http://127.0.0.1:5000/api/papers?q=chemistry&kind=past&page=1&limit=24"
curl "http://127.0.0.1:5000/api/papers?authority=Mid-West%20University&subject=BA&year=BS%3A2081&kind=past"
curl "http://127.0.0.1:5000/api/papers?collection=Health%20Loksewa&kind=past&page=1&limit=24"
```

| Parameter | Values |
| --- | --- |
| `collection` | Exact collection facet value; matches the row’s `groupCollection` |
| `authority` | Exact university/exam authority facet value |
| `subject` | Exact subject/program/collection topic facet value |
| `year` | `BS:2082`, `AD:2024`, or `unspecified:2082` when the calendar is unknown |
| `kind` | `past`, `model`, `supplementary`, `unknown` |
| `q`, `page`, `limit` | Keyword search and pagination |

The response contains `data`, `meta` and global `facets` for collection, authority, subject, year and kind. `meta.total` is the filtered count; `meta.catalogTotal` is the full individual-resource count. Use `__unknown__` for unrecorded collection, authority, subject or year. Each paper's UI identifier is distinct from its legacy collection `groupId`; `groupDetailUrl` opens that original collection. The `coverUrl` field is the individual resource’s own cataloged HTTP(S) image when available; it is `null` for absent or held images. A collection’s cover is never substituted for an individual paper.

Source attribution and classification matter. Model papers are not past exams. Legacy archive-title authority labels are not proof of the administering authority, and program/topic fallback labels are marked via `authorityBasis` and `subjectBasis`. A resource may bundle several examinations. Source-only links open their publisher pages and never go through the PDF proxy.

<details>
<summary><strong>Legacy grouped question-paper collections</strong></summary>

The original `/api/books` and `/api/books/<id>` routes still expose collections as book records. Compact responses include `questionPaperCount`; full records contain the `question_papers` array. Each nested item can retain its own title, year, cover, file size, attribution, source and read URLs.

```http
GET /api/books?source=shisir-library-grouped
GET /api/books?source=questionbanknepal
GET /api/books/slg-ahw-7767d87533
```

</details>

### File access, compatibility and caching

| Endpoint | Access |
| --- | --- |
| `GET /api/download?url=<catalog-download-url>` | Stream a catalog file |
| `GET /api/pdf?url=<catalog-download-url>` | Legacy PDF/download alias |
| `GET /api/audio?url=<catalog-audio-url>` | Stream catalog or grade-wise audio |

The proxy only accepts eligible URLs already in the catalog, subject to host checks, timeouts and payload limits. Encode the complete target URL as a query parameter. Publisher source-page links must be opened directly, not streamed as files.

Flask public list responses support `ETag` and `Last-Modified` for cache-aware clients; requests are rate-limited per IP. Prefer stable `/api/*` endpoints over raw JSON files, which are internal data representations. Backward-compatible v1 changes are preferred; deprecations should be documented in advance.

For live response schemas and examples, consult [OpenAPI](openapi.json) or the interactive playground.

## Data sources and attribution

YoBook favors official educational publishers and verified public collections. CEHRD is prioritized in catalog ordering because its grade and subject structure, Moodle resource URLs and downloads are consistent enough to support automated discovery and cover generation.

| Collection | Contents |
| --- | --- |
| [CEHRD Learning](https://learning.cehrd.gov.np/) | Grade-wise school textbooks; official learning resources |
| [CDC Library](https://lib.moecdc.gov.np/) | Curriculum, textbooks and teacher guides |
| [E-Pustakalaya](https://pustakalaya.org/) | Literature, course, reference, teaching and other education resources |
| [NCERT](https://ncert.nic.in/) | Indian curriculum and NCERT textbooks |
| [TU Central Library](https://tucl.edu.np/) | Research, reports and thesis records |
| [BCcampus](https://open.bccampus.ca/) · [OpenStax](https://openstax.org/) · [Standard Ebooks](https://standardebooks.org/) | Open textbooks and public-domain literature |
| [Shisir Library](https://shisiradhikari.com.np/) · Question Bank Nepal | Health, Loksewa and other grouped education/exam resources |
| Official exam and institutional archives | Original exam links, model questions, assessment guides and curricula |

CEHRD stories, non-formal education, and audio are also indexed. Archived datasets, where present, include older CDC metadata, Internet Archive and Open Library; they are not active catalog sources.

The expansion under review adds or extends CDC official materials, CEHRD education resources, Open Textbook Library, NEB, CDC model-question, Mid-West University, TU CDFT, MTU, Vishwapremi NEB, PSC and NWA college’s Pokhara University exam collections, as represented in the source records. Check `/api/sources` for accurate source identifiers and coverage for a particular deployment. The next verified batch extends past-exam history with CTEVT Health Assistant and nursing scans, TU Institute of Medicine, Mid-West and Far Western Universities, Pokhara University semester bundles, school exams, PSC recruitment, and Nepal Rastra Bank. It also adds official Nepal Health Professional Council, Nursing Council and Pharmacy Council study materials, CDC textbook editions, Open Textbook Library titles, Global Digital Library Nepali books and CEHRD training syllabi. Original administered exams are separate from model questions and licensing study materials. Metadata, access and redistribution rights vary by publisher.

> [!IMPORTANT]
> Publicly accessible metadata or files do not automatically grant redistribution rights. Preserve the original publisher, source URL, edition/date and any license conditions. Source-only records intentionally link to the original page rather than rehosting a copy. Original exam papers, model questions and supplementary resources must remain distinguishable.

## Under the hood

| Layer | Implementation |
| --- | --- |
| API and routing | Python, Flask, Flask-CORS, Swagger UI |
| Web interface | HTML, CSS, JavaScript; same-origin API requests |
| Catalog ingestion | Requests, Beautiful Soup, lxml |
| Cover generation | PyMuPDF and generated local cover assets |
| Storage | Source JSON files, canonical in-memory indexes, no database |
| Primary hosting | Vercel Python runtime; Flask entrypoint `api/index.py` |
| Backup hosting | Cloudflare Worker with generated static data/index shards |
| Quality checks | GitHub Actions, Python 3.11, pytest, Ruff and real Worker/website script tests |

```mermaid
flowchart LR
    A["Official & public sources"] --> B["Scrapers + validation"]
    B --> C["JSON catalog + covers"]
    C --> D["Flask API / Vercel"]
    C --> E["Python build → Worker assets"]
    E --> F["Cloudflare backup"]
    D --> G["YoBook web library / API consumers"]
    F -. Legacy routes .-> G
```

Flask is the primary runtime. Cloudflare serves a compatible backup using the same canonical catalog/research loaders at build time, rather than running Flask on the Worker. The backup supports legacy book and research routes, aliases, statistics, audio and file streaming. **The new individual `/api/papers` route is not yet implemented in the Cloudflare Worker.** Use Flask/Vercel for Papers on this branch until parity is added.

<details>
<summary><strong>Repository map</strong></summary>

```text
yobook-api/
├── api.py                     Flask API, catalog loaders, filters
├── api/index.py               Vercel entrypoint
├── index.html                 Library and Papers interface
├── playground.html            Interactive request builder
├── openapi.json                Public API schema
├── cloudflare-worker.js        Backup API implementation
├── vercel.json                 Vercel configuration
├── wrangler.jsonc              Worker configuration
├── data/
│   ├── all_books.json          Merged catalog snapshot
│   ├── Course Materials/       Course and grouped exam resources
│   ├── Teaching Materials/     Guides, curriculum and training
│   ├── Reference Materials/    Research and reference metadata
│   └── covers/                 Generated cover assets
├── scripts/
│   ├── scrapers/               Source ingestion and merge tools
│   ├── covers/                 Cover generation and synchronization
│   ├── validation/             Catalog validation
│   └── build_cloudflare.py      Static Worker catalog builder
├── tests/                     API and cross-runtime tests
└── .github/workflows/ci.yml     Automated validation
```

</details>

## Maintaining the catalog

Run from the repository root. Refreshes should be reviewed before merging: inspect additions, stable IDs, source links, classification, licensing and existing collection membership.

```bash
# Refresh one grade of the official CEHRD source
python scripts/scrapers/scraper.py --source cehrd --grade 5

# Limited Pustakalaya test (does not merge unless --merge-test is passed)
python scripts/scrapers/scrape_pustakalaya_teaching_materials.py --limit 5

# Refresh available OpenStax textbooks
python scripts/scrapers/scrape_openstax_textbooks.py

# Merge source files and regenerate CEHRD covers when appropriate
python -c "import sys; sys.path.insert(0, 'scripts/scrapers'); import scraper; scraper.merge_all()"
python scripts/covers/generate_pdf_covers.py --source cehrd-learning
```

See [script details](scripts/README.md) for Pustakalaya section scrapers and grouped question-paper workflows. The CEHRD scraper accepts `--source cehrd` for all its grades; running the generic scraper with no filters refreshes supported sources. Treat full scrapes and merges as data-changing operations; validate the result and avoid reintroducing intentionally excluded records.

### Validation and tests

```bash
python -m pip install -r requirements-dev.txt
ruff check api.py tests
python -m compileall -q api.py scripts
python scripts/validation/validate_catalog.py
python -m pytest -q
```

CI runs linting, compilation, catalog validation, API smoke tests and the full test suite. Validate both legacy routes and new catalog features. Repeated Pustakalaya IDs across collection files can be legitimate collection memberships, not necessarily duplicate public records.

## Deployments

The Flask app can be run locally or hosted as a standard Python web service:

```bash
gunicorn api:app
```

| Platform | Role | Verification |
| --- | --- | --- |
| Vercel | Primary web application and API | Test a preview, including original endpoint URLs, before promotion |
| Cloudflare Workers | Compatible backup for legacy routes | Build and dry-run assets, compare Worker/Flask results, verify preview |
| Render / Railway / Fly.io | Alternative Flask hosting | Install dependencies and use the Gunicorn start command |

For Vercel, use the configured Flask entrypoint and CLI preview:

```bash
npx vercel
```

For the Cloudflare backup, with appropriate account access:

```bash
npx wrangler deploy --dry-run
python -m pytest -q tests/test_cloudflare.py
```

The Worker build uses isolated Python dependencies and generates deployment assets, splitting large legacy files below Cloudflare's per-asset size limit. A successful dry run does not prove live runtime behavior or upstream file availability. See [Deployment Guide](DEPLOYMENT.md) for preview uploads, production deployment and hosting alternatives.

## Contributing

Contributions are welcome, especially fixes to source attribution, textbook metadata, exam-year labels, missing official collections, accessibility and API compatibility.

1. Read [CONTRIBUTING.md](CONTRIBUTING.md).
2. Work on a branch, make focused changes and preserve existing catalog IDs.
3. Run validation and tests; include source evidence and before/after counts for catalog changes.
4. Open a pull request for review.

Report security concerns through [SECURITY.md](SECURITY.md). See [CHANGELOG.md](CHANGELOG.md) for project history and [CITATION.cff](CITATION.cff) for citation metadata.

## License & credit

The project code, documentation, catalog structure and normalization logic are released under the [MIT License](LICENSE). Third-party textbooks, exams, images, trademarks and publisher metadata remain subject to their own licensing and terms. YoBook does not claim ownership of those resources.

When using or redistributing the project, preserve [LICENSE](LICENSE) and [NOTICE](NOTICE). Please credit the project:

> Powered by YoBook API

<div align="center">

**Learning should be easier to discover.**

[Explore YoBook](https://yobook-api.vercel.app/) · [GitHub repository](https://github.com/Shubhamnpk/yobook-api) · [Contribute](CONTRIBUTING.md)

</div>
