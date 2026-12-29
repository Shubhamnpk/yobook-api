"""Execute the actual inline scripts with deterministic DOM and Flask fixtures."""
import json
import subprocess
from pathlib import Path

from api import app


def test_website_grade_controls_and_playground(tmp_path):
    root = Path(__file__).resolve().parents[1]
    client = app.test_client()
    fixtures = {
        "sources": client.get("/api/sources").json,
        "defaultBooks": client.get("/api/books?source=cehrd-learning&limit=100").json,
        "grade1": client.get("/api/books?grade=1&limit=100").json,
        "grade12": client.get("/api/books?grade=12&limit=100").json,
        "papers": client.get("/api/papers?limit=24").json,
        "paperFiltered": client.get("/api/papers?authority=Mid-West%20University&subject=BA&year=BS:2081&kind=past&limit=24").json,
        "paperEmpty": client.get("/api/papers?q=no-such-paper-test&limit=24").json,
        "paperPage2": client.get("/api/papers?page=2&limit=24").json,
        "apiPaths": list(json.loads((root / "openapi.json").read_text(encoding="utf-8-sig"))["paths"]),
    }
    fixture_path = tmp_path / "fixtures.json"
    fixture_path.write_text(json.dumps(fixtures), encoding="utf-8")
    subprocess.run(["node", "tests/website-entrypoints.test.mjs", str(fixture_path)], cwd=root, check=True)
