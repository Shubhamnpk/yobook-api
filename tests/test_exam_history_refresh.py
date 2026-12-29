"""Reviewed refresh: all links, saved indexes and corrected identities stay valid."""
import json
from pathlib import Path

from api import app, load_all_books, paper_rows

MANIFEST = json.loads((Path(__file__).resolve().parents[1] / "metadata" / "catalog_refresh_2026-12-29_exam_history.json").read_text())

def test_reviewed_resources_and_legacy_paper_ids():
    books = {b["id"]: b for b in load_all_books()}
    rows = {r["id"]: r for r in paper_rows(list(books.values()))}
    assert len(rows) == sum(len(b.get("question_papers", [])) for b in books.values())
    assert len(MANIFEST["newBookIds"]) == 159
    assert set(MANIFEST["newBookIds"]) <= books.keys()
    assert len(MANIFEST["newPapers"]) == 156
    assert sum(p["kind"] == "past" for p in MANIFEST["newPapers"]) == 154
    for expected in MANIFEST["newPapers"]:
        group = books[expected["groupId"]]
        nested = [p for p in group["question_papers"] if p.get("id") == expected["id"]]
        assert len(nested) == 1
        p = nested[0]
        assert p.get("readUrl") == expected["readUrl"]
        assert p["sourceUrl"] == expected["sourceUrl"]
        flat = [r for r in rows.values() if r["groupId"] == expected["groupId"] and r["title"] == expected["title"]]
        assert len(flat) == 1
        assert flat[0]["kind"] == expected["kind"]
        assert flat[0]["format"] == ("PDF" if expected["readUrl"] else "Source page")
        assert flat[0]["readUrl"] == expected["readUrl"]
        assert p.get("rightsNote")
    for correction in MANIFEST["corrections"]:
        group = books[correction["groupId"]]
        nested = group["question_papers"][correction["index"]]
        flat = rows[correction["flatId"]]
        assert nested["sourceUrl"] == correction["sourceUrl"] == flat["sourceUrl"]
        assert flat["groupId"] == correction["groupId"]
        if correction["action"].startswith("hold_"):
            assert flat["kind"] == "supplementary"
            assert flat["readUrl"] is None and flat["format"] == "Source page"
            assert flat["coverUrl"] is None
            assert not any(nested.get(k) for k in ("readUrl", "downloadUrl", "url", "coverUrl"))
            # Legacy direct book detail remains reachable without a misleading file.
            raw = books.get(correction["rawId"])
            if raw:
                assert not any(raw.get(k) for k in ("readUrl", "downloadUrl", "url", "coverUrl"))
        if correction["action"] == "correct_verified_year":
            assert flat["year"] == nested["year"] and flat["yearCalendar"] == "BS"
    client = app.test_client()
    result = client.get("/api/papers", query_string={"authority": "Nepal Pharmacy Council", "kind": "model"}).json
    assert result["meta"]["total"] == 2
    assert all(row["format"] == "PDF" for row in result["data"])
    result = client.get("/api/papers", query_string={"authority": "Council for Technical Education and Vocational Training (CTEVT)", "kind": "past", "limit": 200}).json
    assert result["meta"]["total"] >= 74

def test_corrected_year_url_does_not_change_flat_paper_key():
    sample = {"title": "Old wording", "year": "2080", "sourceUrl": "https://example.org/source", "readUrl": "https://example.org/incorrect.pdf"}
    group = {"id": "legacy-group", "title": "Legacy group", "question_papers": [sample]}
    old = paper_rows([group])[0]["id"]
    sample["stableKey"] = old.removeprefix("paper-")
    sample["title"] = "Corrected wording"
    sample["year"] = "2079"
    sample.pop("readUrl")
    assert paper_rows([group])[0]["id"] == old
