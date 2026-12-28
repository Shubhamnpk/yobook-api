# Deployment Guide

YoBook API is a Flask app with local JSON data and generated cover files. The simplest production setup is:

```bash
gunicorn api:app
```

## What to Commit

For a ready-to-run public deployment, commit:

- `api.py`
- `scripts/`
- `data/*.json`
- `data/covers/`
- `requirements.txt`
- `Procfile`

The JSON and generated covers are intentionally part of the deployable app.

## Vercel

Recommended deployment for YoBook API. `vercel.json` routes the static UI as static files and sends Flask API traffic through the Python function wrapper at `api/index.py`.

Public routes after deploy:

```text
/
/playground.html
/api
/api/books
/api/books?grade=1
/api/books/<id>
/api/sources
/api/stats
/docs
/openapi.json
/data/all_books.json
/data/covers/<file>.jpg
```

Deploy from the project root:

```bash
npm i -g vercel
vercel login
vercel
vercel --prod
```

Vercel installs `requirements.txt` for the Python API function. The archived source files under `data/archive_data/` are excluded from Vercel deployments by `.vercelignore`; only the active merged catalog is public.

## Cloudflare Workers

Cloudflare Workers cannot run Flask directly. The compatibility Worker builds its static data from the same canonical Python catalog and research loaders used by Flask. The Wrangler build hook creates `dist/cloudflare/` automatically with isolated Python dependencies. It partitions large source files and indexes so no deployed object exceeds the 25 MiB static-asset limit. The generated directory is not committed.

```bash
npx wrangler deploy --dry-run
npx wrangler versions upload
```

The Worker implements the legacy catalog/search/detail routes and their aliases, source and statistics endpoints, research/theses, grade-wise audio and catalog-only PDF/audio/download streaming. Preview access depends on the existing Cloudflare account's preview URL and Access settings. Use the version-specific URL returned by Wrangler to verify the old endpoint URLs before promoting a version; the production deployment is unchanged by `versions upload`. Do not enable public preview access unless intended.

Run `python -m pytest -q tests/test_cloudflare.py` (Node.js and Python dependencies required) to compare Worker responses against the Flask catalog. The dry-run checks build and bundling, but does not prove deployed runtime CPU performance, upstream availability, or Cloudflare Access settings. See [Workers limits](https://developers.cloudflare.com/workers/platform/limits/) before deploying large catalog changes.

## Render

Recommended for the easiest public hosting.

Settings:

- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn api:app`

## Railway

Good if you later want persistent volumes, scheduled jobs, or background refresh tasks.

Settings:

- Build: automatic Python build from `requirements.txt`
- Start command: `gunicorn api:app`

## Fly.io

Good when you want more control or Docker-based deployment.

Use `gunicorn api:app` as the web process inside the container.

## Refreshing Data

To refresh CEHRD data:

```bash
python scripts/scrapers/scraper.py --source cehrd
python scripts/covers/generate_pdf_covers.py --source cehrd-learning
python -c "import sys; sys.path.insert(0, 'scripts/scrapers'); import scraper; scraper.merge_all()"
```

To refresh grouped question-paper collections:

```bash
python scripts/scrapers/scrape_questionbanknepal_question_papers.py
python scripts/covers/generate_questionbanknepal_covers.py
python scripts/scrapers/group_shisir_question_papers.py
python scripts/covers/generate_shisir_grouped_question_paper_covers.py
```

Then redeploy the updated repository.

