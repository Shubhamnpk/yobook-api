"""The bounded bibliographic pilot is separate from books, exams, and theses."""
import re
import unicodedata
from urllib.parse import urlsplit

from api import app, load_tu_research


def norm_title(value):
    return re.sub(r"[^\w]+", " ", unicodedata.normalize("NFKC", value or "").casefold()).strip()


def test_nepjol_citation_pilot_no_exact_duplicates_or_book_mixing():
    all_items = load_tu_research()
    candidates = [item for item in all_items if item.get("source") == "nepjol"]
    legacy = [item for item in all_items if item.get("source") != "nepjol"]
    assert len(candidates) == 12
    assert len(all_items) == len(legacy) + 12
    previous_titles = {norm_title(item.get("title")) for item in legacy}
    previous_dois = {str(item.get("doi", "")).strip().lower() for item in legacy}
    previous_urls = {str(item.get("sourceUrl", "")).rstrip("/") for item in legacy}
    assert len({item["doi"] for item in candidates}) == 12
    assert len({norm_title(item["title"]) for item in candidates}) == 12
    assert all(norm_title(item["title"]) not in previous_titles for item in candidates)
    assert all(item["doi"] not in previous_dois for item in candidates)
    assert all(item["sourceUrl"].rstrip("/") not in previous_urls for item in candidates)
    c = app.test_client()
    assert c.get("/api/books?source=nepjol").json["meta"]["total"] == 0
    assert c.get("/api/research?category=Journal%20Article&limit=20").json["meta"]["total"] == 12
    for item in candidates:
        assert item["category"] == "Journal Article"
        assert item["linkOnly"] is True
        assert item["author"] and item["publisher"] and item["journal"]
        host = urlsplit(item["sourceUrl"])
        assert host.scheme == "https" and host.hostname == "www.nepjol.info"
        assert "/article/view/" in host.path
        assert not item.get("readUrl") and not item.get("downloadUrl")
        result = c.get("/api/research", query_string={"q": item["doi"]}).json
        assert result["meta"]["total"] == 1
        compact = result["data"][0]
        for key in ("doi", "journal", "linkOnly", "licenseMetadata", "author", "publisher", "sourceUrl"):
            assert compact[key] == item[key]
        assert c.get(compact["detailUrl"]).json["data"] == item
        assert c.get("/api/theses/" + item["id"]).status_code == 404
    assert all(item["category"] == "Thesis" for item in c.get("/api/theses?limit=20").json["data"])
