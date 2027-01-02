"""Cross-runtime compatibility tests over the real repository catalog."""
import hashlib
import json
import subprocess
from pathlib import Path

import api
from scripts.build_cloudflare import build_catalog


def test_cloudflare_worker_matches_flask(tmp_path):
    output = tmp_path / "assets"
    manifest = build_catalog(output)
    client = api.app.test_client()
    paths = [
        "/api", "/api/health", "/api/sources", "/api/stats",
        "/api/books?limit=2&page=2",
        "/api/books?source=cehrd-learning&grade=1&subject=Mathematics&limit=1",
        "/api/books?source=openstax&full=true&limit=5",
        "/api/books?source=standard-ebooks&language=en&q=poems&limit=2",
        "/api/search?q=My%20English%20Grade%201&limit=5",
        "/api/textbooks?grade=1&limit=3", "/api/course-materials?limit=3",
        "/api/textbooks?grade=10&subject=Computer%20Science&full=true",
        "/api/books/pus-259c3e38-24eb-4279-82d3-55eadb725f61",
        "/api/curriculum?limit=3", "/api/teacher-guides?limit=3", "/api/ncert?limit=3",
        "/api/books/cehrd-g1-mathematics", "/api/books/cehrd-learning-g1-mathematics-40",
        "/api/books/pus-f93bc49a-3b04-4562-99cb-52473cc07017", "/api/books/not-a-real-book",
        "/api/books?page=bad", "/api/books?limit=201", "/api/books?page=0",
        "/api/research?limit=5", "/api/research?category=report&limit=3",
        "/api/research?category=Journal%20Article&limit=20",
        "/api/research?q=10.3126%2Fjfl.v16i1.22886",
        "/api/research/nepjol-doi-10.3126-jfl.v16i1.22886",
        "/api/theses/nepjol-doi-10.3126-jfl.v16i1.22886",
        "/api/research?q=education&language=en&limit=3",
        "/api/research?author=sharma&year=2020&limit=3",
        "/api/theses?limit=5", "/api/theses?category=Report&limit=1",
        "/api/research/not-a-real-item", "/api/theses/not-a-real-item",
        "/api/gradewise-audio?grade=4&subject=English",
        "/api/pdf?url=https://example.com/book.pdf", "/api/audio?url=https://example.com/book.mp3",
    ]
    research = api.load_tu_research()
    thesis = next(item for item in research if item.get("category") == "Thesis")
    report = next(item for item in research if item.get("category") != "Thesis")
    paths += [f"/api/research/{thesis['id']}", f"/api/theses/{thesis['id']}", f"/api/theses/{report['id']}"]
    expected = {}
    for path in paths:
        response = client.get(path)
        expected[path] = {"status": response.status_code, "data": response.json}

    root = Path(__file__).resolve().parents[1]
    refresh = json.loads((root / "metadata/catalog_refresh_2026-12-28.json").read_text())
    added_ids = refresh["newBookIds"]
    by_id = {book["id"]: book for book in api.load_all_books()}
    assert len(added_ids) == 110
    new_books = {ident: by_id[ident] for ident in added_ids}
    merged = json.loads((output / "data/all_books.json").read_text())
    assert {item["id"] for item in merged} == set(by_id)
    assert len(merged) == manifest["books"]["count"] == len(by_id)
    assert all(p.stat().st_size <= 25 * 1024 * 1024 for p in output.rglob("*") if p.is_file())
    audio = client.get("/api/gradewise-audio?grade=4&subject=English").json
    audio_url = audio["data"]["grades"][0]["subjects"][0]["chapters"][0]["url"]
    pdf_url = expected["/api/books/cehrd-g1-mathematics"]["data"]["data"]["downloadUrl"]
    large_path = "/data/Reference Materials/tucl_thesis_dissertations.json"
    digest = hashlib.sha256((root / large_path.lstrip("/")).read_bytes()).hexdigest()
    cover_assets = {}
    for item in by_id.values():
        if item.get("coverType") == "generated-catalog-artwork":
            cover_url = item["coverUrl"]
            original = root / "data" / cover_url.lstrip("/")
            deployed = output / "data" / cover_url.lstrip("/")
            cover_assets[cover_url] = hashlib.sha256(original.read_bytes()).hexdigest()
            assert hashlib.sha256(deployed.read_bytes()).hexdigest() == cover_assets[cover_url]
    assert cover_assets
    fixture = tmp_path / "fixtures.json"
    fixture.write_text(json.dumps({
        "expected": expected, "newBooks": new_books, "audio": audio_url, "pdf": pdf_url,
        "largePath": large_path, "largeHash": digest,
        "largeSize": manifest["largeFiles"][large_path]["size"],
        "coverAssets": cover_assets,
    }), encoding="utf-8")
    subprocess.run(
        ["node", str(root / "tests/cloudflare-worker.test.mjs"), str(output), str(fixture)],
        check=True, cwd=root,
    )
