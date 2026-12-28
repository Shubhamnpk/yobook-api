"""Rebuild the Cloudflare static assets from the canonical Flask catalog.

The generated directory contains only public assets. Large legacy source files
are split into bounded byte parts; the Worker streams them at their old URLs.
"""
import argparse
import hashlib
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import api  # noqa: E402

ASSET_LIMIT = 25 * 1024 * 1024
CHUNK_LIMIT = 2 * 1024 * 1024
ROWS_PER_CHUNK = 500
DATA_FIELDS = ("downloadUrl", "readUrl", "pdfUrl")


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def bucket(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:2]


def write_json(out, relative, value):
    target = out / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    content = encode(value)
    if len(content) > ASSET_LIMIT:
        raise ValueError(f"Asset exceeds Cloudflare's per-file limit: {relative}")
    target.write_bytes(content)


def as_values(value):
    return value if isinstance(value, list) else [value]


def safe_url(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = urlsplit(value)
        host = parsed.hostname or ""
        return (
            parsed.scheme in {"http", "https"}
            and parsed.username is None and parsed.password is None
            and parsed.port in {None, 80, 443}
            and "." in host and not host.replace(".", "").isdigit()
            and not host.endswith((".local", ".internal", ".localhost", ".test"))
        )
    except ValueError:
        return False


def build_catalog(out):
    out = Path(out).resolve()
    if out == ROOT or out == ROOT / "data":
        raise ValueError("Use a separate build output directory")
    if out.exists():
        if any(out.iterdir()) and not (out / ".yobook-build").is_file():
            # Recognize output produced by early builds as well.
            if not (out / "_catalog/manifest.json").is_file():
                raise ValueError("Refusing to remove a directory not created by the YoBook builder")
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / ".yobook-build").write_text("generated", encoding="utf-8")
    (out / ".assetsignore").write_text(".yobook-build\n", encoding="utf-8")
    for name in ("index.html", "about.html", "playground.html", "openapi.json"):
        shutil.copyfile(ROOT / name, out / name)
    shutil.copytree(ROOT / "assets", out / "assets")

    manifest = {"version": 1, "largeFiles": {}, "redirectHosts": []}
    # Preserve public raw files while preventing oversized asset uploads.
    def copy_public(source, relative):
        target = out / relative
        if source.stat().st_size <= ASSET_LIMIT:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            return
        parts = []
        with source.open("rb") as handle:
            for index, chunk in enumerate(iter(lambda: handle.read(16 * 1024 * 1024), b"")):
                part = f"_catalog/raw/{bucket(relative)}-{hashlib.sha256(relative.encode()).hexdigest()[:12]}-{index}.bin"
                p = out / part
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(chunk)
                parts.append("/" + part)
        manifest["largeFiles"]["/" + relative] = {
            "parts": parts, "size": source.stat().st_size,
            "type": "application/x-ndjson" if relative.endswith(".jsonl") else "application/json",
        }

    for source in sorted((ROOT / "data").rglob("*")):
        if source.is_file() and not source.is_symlink() and not any(
            part.startswith(".") for part in source.relative_to(ROOT).parts
        ):
            copy_public(source, source.relative_to(ROOT).as_posix())

    books = api.load_all_books()
    research = api.load_tu_research()
    audio = api.load_gradewise_audio()
    if not books or not research:
        raise ValueError("Canonical catalog is unexpectedly empty; refusing to publish")
    # A canonical merged snapshot for legacy direct consumers, including new IDs.
    merged = encode(books)
    if len(merged) > ASSET_LIMIT:
        raise ValueError("Canonical all_books snapshot exceeded limit; split before publication")
    (out / "data/all_books.json").write_bytes(merged)

    ids, urls = defaultdict(dict), defaultdict(dict)
    redirect_hosts = set()

    def allow_url(value, mask):
        for u in as_values(value):
            if not safe_url(u):
                continue
            urls[bucket(u)][u] = urls[bucket(u)].get(u, 0) | mask
            redirect_hosts.add(urlsplit(u).hostname.lower())

    def indexes(kind, records):
        spans, start = [], 0
        while start < len(records):
            end = min(start + ROWS_PER_CHUNK, len(records))
            while end > start + 1 and len(encode(records[start:end])) > CHUNK_LIMIT:
                end = start + (end - start) // 2
            chunk = records[start:end]
            index = len(spans)
            rows = []
            for offset, item in enumerate(chunk):
                ident = item["id"]
                for key in [ident] + ([api.public_book_id(item)] if kind == "books" else []):
                    # First record wins exactly as Flask's detail lookup.
                    ids[(kind, bucket(key))].setdefault(key, [index, offset])
                if kind == "books":
                    flags = [
                        api._str(item.get("category")).lower() == "course materials",
                        api.is_textbook(item),
                        api.is_material_source(item) and api.is_teacher_guide(item),
                        api.is_material_source(item) and api.is_curriculum(item),
                        item.get("source") == "ncert-official",
                    ]
                    rows.append([
                        api.searchable_text(item), item.get("source", ""),
                        api._str(item.get("grade")), api._str(item.get("subject")).lower(),
                        item.get("language", ""), api.category_text(item), flags,
                    ])
                else:
                    rows.append([
                        api.tu_research_searchable_text(item),
                        api._str(item.get("category")).lower(),
                        api._str(item.get("subcategory")).lower(),
                        api._str(item.get("academicLevel")).lower(),
                        " ".join(api._str(item.get(f)) for f in (
                            "institutes", "institute", "affiliatedInstitute", "otherInstitute", "publisher",
                        )).lower(),
                        api._str(item.get("author")).lower(),
                        api._str(item.get("publishedYear")).lower(), item.get("language", ""),
                    ])
                for field in DATA_FIELDS:
                    allow_url(item.get(field), 1)
                allow_url(item.get("audioUrl"), 2)
                for field, url_field in (("chapterDownloadUrls", "downloadUrl"), ("chapterPdfUrls", "pdfUrl")):
                    for val in item.get(field, []) or []:
                        if isinstance(val, dict):
                            allow_url(val.get(url_field), 1)
                        elif isinstance(val, str):
                            allow_url(val, 1)
                for paper in item.get("question_papers", []) or []:
                    if isinstance(paper, dict):
                        for field in ("readUrl", "downloadUrl", "url"):
                            allow_url(paper.get(field), 1)
            write_json(out, f"_catalog/{kind}/data-{index}.json", chunk)
            write_json(out, f"_catalog/{kind}/index-{index}.json", rows)
            spans.append({
                "length": len(chunk), "sources": sorted({api._str(x.get("source")) for x in chunk}),
                "categories": sorted({api._str(x.get("category")).lower() for x in chunk}),
            })
            start = end
        return {"count": len(records), "shards": spans}

    manifest["books"] = indexes("books", books)
    manifest["books"]["grades"] = sorted(api.CATALOG_CACHE["index_grade"])
    manifest["books"]["sources"] = sorted(api.CATALOG_CACHE["index_source"])
    manifest["books"]["languages"] = sorted(api.CATALOG_CACHE["index_language"])
    manifest["research"] = indexes("research", research)
    for grade in audio.get("grades", []):
        for subject in grade.get("subjects", []):
            for chapter in subject.get("chapters", []):
                allow_url(chapter.get("url"), 2)
    for (kind, key), values in ids.items():
        write_json(out, f"_catalog/{kind}/ids/{key}.json", values)
    for key, values in urls.items():
        write_json(out, f"_catalog/urls/{key}.json", values)
    manifest["redirectHosts"] = sorted(redirect_hosts)
    write_json(out, "_catalog/audio.json", audio)
    # Exact Flask response shapes and canonical source order for common routes.
    client = api.app.test_client()
    for name, path in (("api", "/api"), ("health", "/api/health"), ("sources", "/api/sources"), ("stats", "/api/stats")):
        result = client.get(path)
        if result.status_code != 200:
            raise ValueError(f"Flask {path}: {result.status_code}")
        write_json(out, f"_catalog/{name}.json", result.json)
    write_json(out, "_catalog/manifest.json", manifest)
    files = list(p for p in out.rglob("*") if p.is_file())
    if len(files) > 20_000 or any(p.stat().st_size > ASSET_LIMIT for p in files):
        raise ValueError("Generated assets exceed Workers Free static limits")
    print(f"Cloudflare: {len(books)} books, {len(research)} research items, {len(files)} assets, "
          f"largest asset {max(p.stat().st_size for p in files):,} bytes")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "dist/cloudflare")
    args = parser.parse_args()
    build_catalog(args.output)
