# YoBook API

An open-source educational catalog and API for Nepal, including school textbooks, teaching resources, research, audio, and question-paper collections.

YoBook API collects public educational-book metadata from official and public sources, keeps CEHRD first in API ordering, includes curated Pustakalaya learning collections and grouped question-paper collections, generates real cover images from downloadable book files, and serves the catalog through a Flask API and browser UI. Metadata availability and source rights vary by collection.

## Open Source License

This project is free to use, copy, modify, distribute, and build on.

Please give credit when you use it by preserving the `LICENSE` and `NOTICE` files, and by mentioning:

> Powered by YoBook API

The project code is released under the MIT License. Source textbook downloads, book covers generated from those files, trademarks, and third-party metadata remain owned by their original publishers and providers.

## Source Strategy

CEHRD Learning Portal is listed first because it currently gives the cleanest official school-textbook structure:

- Grade-wise courses from class 1 to 12
- Subject-wise textbook resources
- Working Moodle resource links
- Direct download redirects
- Reliable enough data to generate real book covers from source files

Pustakalaya collections are grouped by their site sections and stored in folder-per-section JSON files. Question-paper sources can also be grouped by exam name, with individual papers nested under `question_papers`. Lower-quality secondary sources are kept in `data/archive_data/` for reference when present, but they are not part of the active merged catalog.

## Sources

| Source | Role | What It Provides |
|---|---|---|
| CEHRD Learning Portal | Primary | Official grade/subject textbook downloads from `learning.cehrd.gov.np` |
| CEHRD Stories/NFE/Audio | Active | Public CEHRD stories, non-formal education materials, and audio resources |
| Pustakalaya Literature and Arts | Active | Public literature and children's literature records from `pustakalaya.org` |
| Pustakalaya Reference Materials | Active | Dictionary, atlas, and children's encyclopedia collections |
| Pustakalaya Course Materials | Active | Subject, textbook, and technical course-material collections |
| Pustakalaya Teaching Materials | Active | Teacher support, curriculum, guides, and training collections |
| Pustakalaya Other Educational Materials | Active | Health, civics, environment, agriculture, law, computer, and related collections |
| NCERT Official | Active | Official Indian curriculum/textbook resources |
| CDC Library | Active | Curated official Nepal Curriculum Development Centre textbook and teacher-guide records |
| BCcampus | Active | Open textbook records |
| Shisir Library | Active | Public health and reference catalog metadata (`SL`) |
| TU Central Library | Research API | Thesis, dissertation, and report metadata through `/api/research` |
| OpenStax | Active | Openly licensed textbook downloads from `openstax.org` |
| Standard Ebooks | Active | Public-domain literature with multiple ebook download formats from `standardebooks.org` |
| Question Bank Nepal | Active | Grouped exam question-paper collections |
| Shisir grouped question papers | Active | Grouped health exam question-paper collections |
| CDC Nepal legacy dataset | Archived | Older CDC publication metadata; the separate `cdc-library` source is active |
| Internet Archive | Archived | Digitized Nepal-related books and documents |
| Open Library | Archived | Additional public catalog metadata |

### Additional source catalog refresh (proposed)

The reviewed catalog refresh covers `cdc-official`, `open-textbook-library`, `neb-official`, `cdc-model-questions`, `mucl-question-papers`, `tu-cdft-model-questions`, `mtu-model-questions`, `vishwapremi-neb-past-papers`, `psc-official-past-papers`, and `nwa-pokhara-past-papers`, plus official CEHRD teaching and parent-learning materials under the existing `cehrd-learning` source. These are proposed additions, not a claim about the currently deployed catalog; check `/api/sources` for the sources actually available in a deployment. Model/sample questions are practice materials and must not be presented as past examination papers. Archived exam PDFs preserve exam authority, year (BS or AD where known), subject, source attribution, and original-versus-model classification. A semester bundle counts as one linked resource, not one per question. New source-only scan links point to publisher pages, not to the PDF proxy. Preserve the official source link and any publication/license attribution; public metadata or an accessible file does not itself grant permission to redistribute the publisher's content.

## Features

- Flask API with JSON responses
- Browser UI for searching and filtering books
- CEHRD-first catalog ordering; the website initially selects CEHRD Learning, with All Sources available
- Grade, subject, source, language, and keyword filters
- Real generated book covers from downloadable book files
- Local static cover serving through `/covers/<file>`
- Research and thesis discovery; grade-wise audio
- Interactive API playground at `/playground.html` and Swagger UI at `/docs`
- No database required

## Quick Start

```bash
pip install -r requirements.txt
python api.py
```

Open the [public website](https://yobook-api.vercel.app/), [API playground](https://yobook-api.vercel.app/playground.html), or the local server at `http://127.0.0.1:5000/`. The website and playground use the API on the same origin, including preview and local deployments.

## Scraping

Scrape the primary CEHRD source:

```bash
python scripts/scrapers/scraper.py --source cehrd
```

Scrape one grade:

```bash
python scripts/scrapers/scraper.py --source cehrd --grade 5
```

Scrape everything:

```bash
python scripts/scrapers/scraper.py
```

Scrape Pustakalaya section collections:

```bash
python scripts/scrapers/scrape_pustakalaya_literature.py --limit 5
python scripts/scrapers/scrape_pustakalaya_literature_copy.py --limit 5
python scripts/scrapers/scrape_pustakalaya_course_materials.py --limit 5
python scripts/scrapers/scrape_pustakalaya_teaching_materials.py --limit 5
python scripts/scrapers/scrape_pustakalaya_other_educational_materials.py --limit 5
```

`--limit` is a test mode: it processes that many items per collection and skips merging into `all_books.json` unless `--merge-test` is passed.

Scrape OpenStax textbook downloads:

```bash
python scripts/scrapers/scrape_openstax_textbooks.py
```

Merge all active source files and nested resource folders:

```bash
python -c "import sys; sys.path.insert(0, 'scripts/scrapers'); import scraper; scraper.merge_all()"
```

Validate the local catalog:

```bash
python scripts/validation/validate_catalog.py
```

Generate real covers from book download first pages:

```bash
python scripts/covers/generate_pdf_covers.py --source cehrd-learning
```

The generated covers are saved in:

```text
data/covers/
```

## API

### List Books

```http
GET /api/books
```

List responses are compact by default so search and browsing stay fast. Each item includes an `id` and `detailUrl`; call `/api/books/<id>` when you need the full record with download/read URLs, long metadata, and source details.
CEHRD learning records keep their canonical catalog `id`, but their `detailUrl` uses a shorter public alias such as `/api/books/cehrd-g1-mathematics`. The original `/api/books/cehrd-learning-g1-mathematics-40` URL remains supported.
When the same official CEHRD/CDC content is also present in Pustakalaya, the API index keeps the official CEHRD/CDC record and hides the duplicate Pustakalaya row from book listings and detail lookup.

Useful filters:

| Query | Example |
|---|---|
| `source` | `/api/books?source=cehrd-learning` |
| `source` | `/api/books?source=pustakalaya-course` |
| `source` | `/api/books?source=questionbanknepal` |
| `source` | `/api/books?source=shisir-library-grouped` |
| `grade` | `/api/books?grade=10` (also accepts `Grade 10` / `Class 10`) |
| `subject` | `/api/books?subject=Science` |
| `language` | `/api/books?language=ne` |
| `category` | `/api/books?category=Textbook` |
| `q` | `/api/books?q=mathematics` |
| `limit` | `/api/books?limit=20` |
| `page` | `/api/books?page=2` |
| `full` | `/api/books?full=true` |

Grade matching accepts numeric grades and equivalent `Grade N` / `Class N` labels without modifying the source records. Teacher guides with a missing grade receive one in the API response only when the title or localized title explicitly identifies a single school grade (1–12, including Devanagari or Roman numerals). Ranges, ambiguous titles, and existing grades stay unchanged. This does not merge distinct editions or rewrite source JSON. With a source selected, both the grade and source filters apply; choose All Sources to search across the whole catalog. List responses use `{ success, data, meta }`, where `meta` includes `page`, `limit`, `total`, `pages`, `endpoint`, and `detail` (`compact` or `full`). The default page size is 50 and the maximum is 200.

Compact list item:

```json
{
  "id": "cehrd-learning-g1-mathematics-40",
  "title": "Mathematics - Grade 1",
  "grade": 1,
  "subject": "Mathematics",
  "language": "en",
  "source": "cehrd-learning",
  "coverUrl": "/covers/cehrd-learning-g1-mathematics-40.jpg",
  "detailUrl": "/api/books/cehrd-g1-mathematics"
}
```

Grouped question-paper list item:

```json
{
  "id": "slg-ahw-7767d87533",
  "title": "AHW",
  "collection_name": "Health Loksewa",
  "source": "shisir-library-grouped",
  "coverUrl": "/covers/shisir-question-papers/slg-ahw-7767d87533.svg",
  "questionPaperCount": 12,
  "detailUrl": "/api/books/slg-ahw-7767d87533"
}
```

### Other Endpoints

```http
GET /api
GET /api/books/<id>
GET /api/search?q=mathematics
GET /api/textbooks?grade=10
GET /api/course-materials
GET /api/teacher-guides
GET /api/curriculum
GET /api/ncert
GET /api/research
GET /api/research/<id>
GET /api/theses
GET /api/theses/<id>
GET /api/gradewise-audio?grade=4&subject=English
GET /api/download?url=<catalog-download-url>
GET /api/pdf?url=<catalog-download-url>
GET /api/audio?url=<catalog-audio-url>
GET /api/sources
GET /api/stats
GET /api/health
GET /openapi.json
GET /docs
```

The specialized book lists support the same filters and pagination as `/api/books`. `/api/research` exposes TU theses and reports; `/api/theses` defaults to thesis records. Their list filters include `q`, `category` (research), `subcategory`, `academicLevel`, `institute`, `author`, `year`, `language`, `page`, `limit`, and `full`.

`/api/download` only streams download/read URLs that already exist in the catalog, including nested `question_papers[].readUrl` and `question_papers[].url` entries. The browser reader uses it to load PDF-style resources through the same origin for the flip-book UI. `/api/pdf` remains available as a compatibility alias for older clients.
`/api/gradewise-audio` returns Pustakalaya grade-wise audio grouped by grade, subject, and chapter. `/api/audio` streams catalog audio URLs and grade-wise audio URLs.

### Public API behavior and compatibility

- Public endpoints are cache-friendly and include `ETag` + `Last-Modified` headers.
- API requests are rate-limited per IP address to protect service availability.
- For v1, backward-compatible changes are preferred. If an endpoint or field is deprecated, removal is planned with advance notice in repository docs.

### Public endpoint exposure policy

Public consumers should use the stable `/api/*` contract. Recommended public endpoints are:

- `GET /api/books`
- `GET /api/books/<id>`
- `GET /api/papers` (individual question-paper resources; grouped book detail remains unchanged)
- `GET /api/search`, `/api/textbooks`, `/api/course-materials`, `/api/teacher-guides`, `/api/curriculum`, `/api/ncert`
- `GET /api/research`, `/api/research/<id>`, `/api/theses`, `/api/theses/<id>`
- `GET /api/gradewise-audio`
- `GET /api/sources`
- `GET /api/stats`
- `GET /api/health`
- `GET /openapi.json`
- `GET /docs`

Proxy endpoints are intentionally restricted and rate-limited:

- `GET /api/download?url=<catalog-download-url>`
- `GET /api/pdf?url=<catalog-download-url>` legacy alias
- `GET /api/audio?url=<catalog-audio-url>`

These proxy routes only allow URLs that are already in the catalog and must pass host allowlisting, timeout, and payload-size limits.

### What fields are exposed

List responses are compact and optimized for browsing:

- `id`, `title`, `titleLocal`
- `author`, `grade`, `subject`, `language`
- `source`, `category`, `level`, `collection_name`
- `coverUrl`, `downloadUrl`, `audioUrl`, `detailUrl`
- `questionPaperCount` for grouped question-paper collections

### Papers: individual exam resources

Open the website's **Papers** tab (or `/?view=papers`) to search and filter resources by exam authority/university, subject/program/collection topic, year and resource type. Legacy groups are still available via their original book IDs and detail routes.

`GET /api/papers?q=chemistry&kind=past&page=1&limit=24` returns paginated nested resources, `meta.total` (matches), `meta.catalogTotal` (all resources), and global `facets` for `authority`, `subject`, `year`, and `kind`. Filters use exact facet values; e.g. `year=BS:2082`, `year=AD:2024`, or `year=unspecified:2082` where the calendar is unknown. Use `__unknown__` for missing authority/subject/year; `kind=unknown` for unclassified resource types. Other kinds are `past`, `model`, and `supplementary`. The `id` is a resource-level UI identifier; `groupId` links to the original collection. One result is a catalog resource, not necessarily a single exam if its PDF bundles several papers.

Verified source credits and explicit metadata are retained. The authority basis is disclosed via `authorityBasis`; legacy titles that explicitly name a province and Loksewa are identified as archive-title labels, not proof of an administered exam. Where a paper has no exact subject, an identified program or collection topic can be used and is labeled by `subjectBasis`; unspecified values are not guessed. An external publisher `sourceUrl` is never used as a direct `readUrl`.

Detail responses (`/api/books/<id>`) return the full record for that book. Question-paper groups may include entries that provide only an absolute HTTP(S) `sourceUrl` to a publisher page. These display a **Source** link rather than a direct file, never go through the download/PDF proxy, and retain any supplied classification (original scan, publisher solution, model paper, etc.). Existing direct PDF entries retain their Read and File actions.

### Grouped Question-Paper Collections

Grouped paper collections use the same `/api/books` and `/api/books/<id>` endpoints. The top-level record represents the exam or collection and uses a local SVG `coverUrl`. Individual papers live in `question_papers`; each paper may include its own `readUrl`, `coverUrl`, `sourceUrl`, `year`, and `fileSize`.

```json
{
  "id": "slg-ahw-7767d87533",
  "title": "AHW",
  "collection_name": "Health Loksewa",
  "source": "shisir-library-grouped",
  "coverUrl": "/covers/shisir-question-papers/slg-ahw-7767d87533.svg",
  "category": "Question Papers",
  "question_papers": [
    {
      "title": "AHW Question 2081-02-19",
      "year": "2081",
      "readUrl": "https://shisiradhikari.com.np/storage/uploads/...",
      "sourceUrl": "https://shisiradhikari.com.np/library/210/436",
      "coverUrl": "https://i.ibb.co/...",
      "fileSize": "3 MB"
    }
  ]
}
```

### Important download field change

The catalog now uses `downloadUrl` instead of `pdfUrl`.

- `downloadUrl` can be one URL string for a single file.
- `downloadUrl` can also be an array of URL strings when a source provides multiple formats, such as Standard Ebooks EPUB, advanced EPUB, AZW3, and KEPUB files.
- NCERT chapter lists now use `chapterDownloadUrls[].downloadUrl` instead of `chapterPdfUrls[].pdfUrl`.
- Grouped question-paper collections put each paper file in `question_papers[].readUrl` or `question_papers[].url` instead of a top-level `downloadUrl`.
- New scrapers should write `downloadUrl`; old `pdfUrl` fields should not be added to catalog data.

Single-file source example:

```json
{
  "downloadUrl": "https://assets.openstax.org/.../book.pdf"
}
```

Multi-format source example:

```json
{
  "downloadUrl": [
    "https://standardebooks.org/.../book.epub",
    "https://standardebooks.org/.../book_advanced.epub",
    "https://standardebooks.org/.../book.azw3",
    "https://standardebooks.org/.../book.kepub.epub"
  ]
}
```

### Internal dataset contract (`data/all_books.json`)

`data/all_books.json` is the internal canonical merged dataset used to power API responses. It is not intended to be treated as a long-term external API contract.

Best practice for API clients:

- Consume `/api/*` endpoints, not raw data files.
- Assume API schemas are stable and versioned through OpenAPI.
- Use `ETag`/`Last-Modified` for cache-aware clients.

## API playground

The playground offers the public API list, detail, research, audio, health, and documentation routes with endpoint-specific query fields. The **API checks** button runs the lightweight endpoints; streaming proxies require a catalog file URL to be entered explicitly and the large raw dataset is available individually. Proxy tests request a small byte range and display response headers rather than fetching the entire file. Use the same playground on a preview deployment to validate that deployment before merging.

## Data Shape

```json
{
  "id": "cehrd-learning-g1-mathematics-40",
  "title": "Mathematics - Grade 1",
  "author": "CEHRD",
  "grade": 1,
  "subject": "Mathematics",
  "language": "en",
  "country": "np",
  "curriculum": "CDC Nepal",
  "source": "cehrd-learning",
  "sourceUrl": "https://learning.cehrd.gov.np/mod/resource/view.php?id=40",
  "readUrl": "https://learning.cehrd.gov.np/mod/resource/view.php?id=40",
  "downloadUrl": "https://learning.cehrd.gov.np/pluginfile.php/...",
  "audioUrl": null,
  "coverUrl": "/covers/cehrd-learning-g1-mathematics-40.jpg",
  "category": "Textbook",
  "keywords": ["CEHRD", "CDC", "textbook", "Nepal", "class 1", "Mathematics"]
}
```

## Project Structure

```text
book-api/
  api.py                    Flask API and UI server
  scripts/
    scrapers/               Source and catalog scrapers
    covers/                 Cover and thumbnail generation/sync helpers
    uploads/                Optional cover upload helpers
    validation/             Catalog validation scripts
  requirements.txt          Python dependencies
  Procfile                  Production start command
  openapi.json              API schema
  data/
    all_books.json          Active merged catalog
    cehrd_learning.json     Primary CEHRD data
    Course Materials/       Pustakalaya course-material collection files
                            and grouped question-paper JSON files
    Literature and Arts/    Pustakalaya literature collection files
    Other Educational Materials/
                            Pustakalaya other-educational collection files
    Reference Materials/    Pustakalaya reference collection files
    Teaching Materials/     Pustakalaya teaching-material collection files
    archive_data/           Archived lower-quality source data
      pustakalaya.json      E-Pustakalaya data
      cdc_nepal.json        CDC data
      archive_org.json      Internet Archive data
      open_library.json     Open Library data
    covers/                 Generated local book covers
```

## Deployment

Recommended free deployment: Vercel.

Vercel is ready through `vercel.json` and `api/index.py`:

```bash
npm i -g vercel
vercel login
vercel
vercel --prod
```

After deploy, the public API endpoints are:

```text
/api/books
/api/books?grade=1
/api/books/<id>
/api/sources
/api/stats
/docs
```

The Flask app is still useful for local development and powers the Vercel Python function.

Recommended start command:

```bash
gunicorn api:app
```

Good hosting options:

- Render: easiest for a Flask web service from GitHub
- Railway: good if you later want persistent volumes or scheduled jobs
- Fly.io: good for Docker-style deployment and more control

For a simple public deployment, commit the JSON data and generated covers so the app works immediately after deploy.

## Attribution

If you use this project in an app, website, API, dataset, research project, or redistributed package, please include visible or documented credit:

```text
Powered by YoBook API
```

Also keep the original `LICENSE` and `NOTICE` files with the code or distribution.

## Content Notice

YoBook API does not claim ownership of CEHRD, CDC, E-Pustakalaya, Internet Archive, Open Library, or other third-party source content.

The scraper and API code, catalog structure, normalization logic, and documentation are open source. Textbook downloads and generated cover images may be subject to the original publishers' terms.

## Contributing

Contributions are welcome. Good first improvements include:

- Fixing metadata for a grade or subject
- Adding better language detection
- Improving cover generation quality
- Adding tests for API filters
- Adding a scheduled refresh workflow
- Improving deployment examples

Please read `CONTRIBUTING.md` before opening a pull request.

