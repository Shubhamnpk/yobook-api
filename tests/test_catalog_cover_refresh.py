"""Cover refresh keeps genuine covers, identities, metadata and held records safe."""
import json
from pathlib import Path
from urllib.parse import urlsplit

import api

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "metadata/catalog_cover_refresh_2026-12-30.json").read_text(encoding="utf-8"))

def test_reviewed_cover_refresh_is_reachable():
    books = {row["id"]: row for row in api.load_all_books()}
    reviewed = MANIFEST["records"]
    assert len({row["id"] for row in reviewed}) == MANIFEST["changedBooks"]
    client = api.app.test_client()
    for ref in reviewed:
        book = books[ref["id"]]
        assert book["coverUrl"] == ref["coverUrl"]
        assert book["coverType"] == ref["coverType"]
        assert api.compact_book(book)["coverUrl"] == ref["coverUrl"]
        if ref["coverType"] == "generated-catalog-artwork":
            assert ref["coverUrl"].startswith("/covers/catalog-generated/")
            response = client.get(ref["coverUrl"])
            assert response.status_code == 200
            assert response.mimetype == "image/jpeg"
            assert response.data.startswith(b"\xff\xd8\xff")
        else:
            assert book["coverSourceUrl"] == book["sourceUrl"] == ref["sourceUrl"]
            assert urlsplit(book["coverUrl"]).netloc == "open.umn.edu"
            assert urlsplit(book["coverUrl"]).scheme == "https"
            assert book["source"] == "open-textbook-library"
            assert book.get("license")

def test_held_and_test_resources_did_not_gain_covers():
    books = {row["id"]: row for row in api.load_all_books()}
    held = [row for row in books.values() if str(row.get("verificationStatus", "")).startswith("held")]
    assert held
    assert all(not row.get("coverUrl") for row in held)
    ids = {r["id"] for r in MANIFEST["records"]}
    assert not {"bccampus-lauriaesophtest", "bccampus-openeducationinfo", "bccampus-test",
                "bccampus-test1235679", "bccampus-testharp", "bccampus-mcluhantest"} & ids
