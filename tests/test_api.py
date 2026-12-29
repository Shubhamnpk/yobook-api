from api import app


def test_health_and_stats_are_available():
    client = app.test_client()

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json["success"] is True

    stats = client.get("/api/stats")
    assert stats.status_code == 200
    assert stats.json["success"] is True
    assert "totalBooks" in stats.json["data"]


def test_invalid_pagination_returns_400_json():
    client = app.test_client()
    response = client.get("/api/books?page=abc")

    assert response.status_code == 400
    assert response.json["success"] is False
    assert "page" in response.json["error"]


def test_book_not_found_is_consistent_error():
    client = app.test_client()
    response = client.get("/api/books/not-a-real-book-id")

    assert response.status_code == 404
    assert response.json == {"success": False, "error": "Book not found"}


def test_cehrd_books_support_short_detail_alias():
    client = app.test_client()

    alias_response = client.get("/api/books/cehrd-g1-mathematics")
    canonical_response = client.get("/api/books/cehrd-learning-g1-mathematics-40")

    assert alias_response.status_code == 200
    assert canonical_response.status_code == 200
    assert alias_response.json["data"]["id"] == "cehrd-learning-g1-mathematics-40"
    assert alias_response.json["data"] == canonical_response.json["data"]


def test_cehrd_list_uses_short_detail_url():
    client = app.test_client()

    response = client.get("/api/books?source=cehrd-learning&grade=1&subject=Mathematics&limit=1")

    assert response.status_code == 200
    assert response.json["data"][0]["id"] == "cehrd-learning-g1-mathematics-40"
    assert response.json["data"][0]["detailUrl"] == "/api/books/cehrd-g1-mathematics"


def test_pustakalaya_duplicate_of_cehrd_textbook_is_hidden_from_index():
    client = app.test_client()

    hidden = client.get("/api/books/pus-f93bc49a-3b04-4562-99cb-52473cc07017")
    official = client.get("/api/books/cehrd-g1-english")
    search = client.get("/api/books?source=pustakalaya-course&q=My%20English%20Grade%201&limit=200")

    assert hidden.status_code == 404
    assert official.status_code == 200
    assert official.json["data"]["id"] == "cehrd-learning-g1-english-42"
    assert all(
        item["id"] != "pus-f93bc49a-3b04-4562-99cb-52473cc07017"
        for item in search.json["data"]
    )


def test_pustakalaya_duplicate_of_cdc_teacher_guide_is_hidden_from_index():
    client = app.test_client()

    hidden = client.get("/api/books/pus-ffe92308-a34f-4091-a9dc-5aba3c9349c7")
    official = client.get("/api/books/cdc-library-teachers-guide-r3823")

    assert hidden.status_code == 404
    assert official.status_code == 200


def test_pustakalaya_cehrd_chapter_material_stays_visible():
    client = app.test_client()

    response = client.get("/api/books/pus-1a77a39a-6a45-4d0c-9360-b6b13ff38e4d")

    assert response.status_code == 200
    assert response.json["data"]["title"] == "Alphabet - My English Grade 1"


def test_tu_theses_have_dedicated_endpoint():
    client = app.test_client()

    response = client.get("/api/theses?limit=5")

    assert response.status_code == 200
    assert response.json["success"] is True
    assert response.json["meta"]["endpoint"] == "theses"
    if response.json["data"]:
        thesis = response.json["data"][0]
        assert thesis["source"] == "tu"
        assert thesis["category"] == "Thesis"
        assert thesis["detailUrl"].startswith("/api/research/")


def test_tu_research_endpoint_includes_reports_and_theses():
    client = app.test_client()

    response = client.get("/api/research?limit=200")

    assert response.status_code == 200
    assert response.json["success"] is True
    assert response.json["meta"]["endpoint"] == "research"
    categories = {item["category"] for item in response.json["data"]}
    assert "Report" in categories
    assert "Thesis" in categories


def test_tu_theses_are_not_in_normal_books():
    client = app.test_client()

    response = client.get("/api/books?source=tu&limit=5")

    assert response.status_code == 200
    assert response.json["success"] is True
    assert response.json["meta"]["total"] == 0


def test_disallowed_proxy_host_is_rejected():
    client = app.test_client()
    response = client.get("/api/pdf?url=https://example.com/book.pdf")

    assert response.status_code == 403
    assert response.json["success"] is False


def test_gradewise_audio_endpoint_returns_nested_data():
    client = app.test_client()
    response = client.get("/api/gradewise-audio?grade=4&subject=English")

    assert response.status_code == 200
    assert response.json["success"] is True
    data = response.json["data"]
    assert data["stats"]["audioLinks"] > 0
    assert [grade["grade"] for grade in data["grades"]] == [4]
    assert data["grades"][0]["subjects"][0]["subject"] == "English"
    chapter = data["grades"][0]["subjects"][0]["chapters"][0]
    assert set(chapter) == {"chapter", "chapterName", "unit", "url"}


def test_gradewise_audio_url_is_allowed_by_audio_proxy(monkeypatch):
    client = app.test_client()
    catalog_response = client.get("/api/gradewise-audio?grade=4&subject=English")
    audio_url = catalog_response.json["data"]["grades"][0]["subjects"][0]["chapters"][0]["url"]

    class DummyResponse:
        status_code = 200
        headers = {"Content-Type": "audio/mpeg", "Content-Length": "4"}

        def raise_for_status(self):
            return None

        def iter_content(self, chunk_size=65536):
            yield b"test"

    monkeypatch.setattr("api.requests.get", lambda *args, **kwargs: DummyResponse())
    response = client.get(f"/api/audio?url={audio_url}")

    assert response.status_code == 200
    assert response.data == b"test"


def test_grade_filter_indexes_all_equivalent_labels_without_losing_records():
    from api import grade_matches, load_all_books

    client = app.test_client()
    books = load_all_books()
    for grade in range(1, 13):
        expected = [book["id"] for book in books if grade_matches(book.get("grade"), str(grade))]
        for spelling in (str(grade), f"Grade {grade}", f"Class {grade}"):
            response = client.get("/api/books", query_string={"grade": spelling, "limit": 200})
            assert response.status_code == 200
            assert response.json["meta"]["total"] == len(expected)
            assert [item["id"] for item in response.json["data"]] == expected[:200]

    # This is the live regression: all-source Grade 12 previously returned
    # only CEHRD's integer grade records and omitted NCERT's labelled grades.
    response = client.get("/api/books?grade=12&limit=200")
    assert {item["source"] for item in response.json["data"]} >= {"cehrd-learning", "ncert-official"}
    source_response = client.get("/api/books?grade=12&source=cehrd-learning&limit=200")
    expected_source = [book["id"] for book in books if book.get("source") == "cehrd-learning" and grade_matches(book.get("grade"), "12")]
    assert [item["id"] for item in source_response.json["data"]] == expected_source


def test_explicit_teacher_guide_grade_inference_is_conservative():
    from api import enrich_teacher_guide_grade, teacher_guide_title_grade

    cases = (
        ({"title": "Teacher's Guide: English Grade 4"}, "4"),
        ({"title": "Teacher guide Grade - XII (Old Edition)"}, "12"),
        ({"title": "Teacher guide, Class II"}, "2"),
        ({"title": "Teacher guide", "titleLocal": "शिक्षक निर्देशिका कक्षा ८"}, "8"),
        ({"title": "Teacher guide Grade 4", "titleLocal": "कक्षा ४"}, "4"),
        ({"title": "Teacher guide Grade 4-6"}, None),
        ({"title": "Teacher guide Grade 4–Grade 6"}, None),
        ({"title": "Teacher guide Class 7 and 8"}, None),
        ({"title": "शिक्षक निर्देशिका (कक्षा १-३)"}, None),
        ({"title": "Teacher guide Grade XI", "titleLocal": "कक्षा १२"}, None),
        ({"title": "Teacher guide Grade 14"}, None),
        ({"title": "Teacher guide Grade 4.5"}, None),
        ({"title": "Teacher guide Book 5", "keywords": ["Grade 5"]}, None),
    )
    for record, expected in cases:
        assert teacher_guide_title_grade(record) == expected

    old_edition = {"id": "historic", "title": "Teacher guide Grade 4 (Old Edition)", "grade": None}
    assert enrich_teacher_guide_grade(old_edition) == {**old_edition, "grade": "4"}
    assert old_edition["grade"] is None
    existing = {**old_edition, "grade": "3"}
    assert enrich_teacher_guide_grade(existing) is existing
    ordinary_book = {"title": "Mathematics Grade 4"}
    assert enrich_teacher_guide_grade(ordinary_book) is ordinary_book


def test_teacher_guide_title_grade_is_available_in_list_detail_and_index():
    client = app.test_client()
    guide_id = "pus-2903aae5-e882-42de-b0f3-94bd6a76c0b1"
    roman_id = "pus-3ccee3b3-6e88-41"
    range_title = "परियोजना कार्य सञ्चालन शिक्षक निर्देशिका"
    full = client.get("/api/teacher-guides?limit=200&full=true").json
    guides = {b["id"]: b for b in full["data"]}
    assert guides[guide_id]["grade"] == "4"
    assert next(b for b in guides.values() if b["id"].startswith(roman_id))["grade"] == "12"
    assert any(b["title"].startswith(range_title) and not b.get("grade") for b in guides.values())
    unfiltered_ids = list(guides)
    assert len(unfiltered_ids) == len(set(unfiltered_ids)) == full["meta"]["total"]

    for detail in ("true", "false"):
        for spelling in ("4", "Grade 4", "Class 4"):
            data = client.get("/api/teacher-guides", query_string={
                "grade": spelling, "limit": 200, "full": detail,
            }).json["data"]
            assert guide_id in {book["id"] for book in data}
            assert all(book.get("grade") for book in data)
    detail = client.get(f"/api/books/{guide_id}").json["data"]
    assert detail == guides[guide_id]
    source_query = client.get("/api/teacher-guides?grade=4&source=pustakalaya-course&limit=200")
    assert guide_id in {book["id"] for book in source_query.json["data"]}


def test_link_only_question_paper_remains_external(monkeypatch):
    from scripts.validation.validate_catalog import has_access_url

    source = "https://example.org/publisher/question-paper"
    direct = "https://example.org/question-paper.pdf"
    group = {"question_papers": [{"title": "Original paper scan", "sourceUrl": source}]}
    assert has_access_url(group)
    for invalid in ("javascript:alert(1)", "//example.org/page", "/page", "https://", None):
        assert not has_access_url({"question_papers": [{"sourceUrl": invalid}]})
    assert has_access_url({"question_papers": [{"readUrl": direct}]})

    monkeypatch.setattr("api.load_all_books", lambda: [group])
    monkeypatch.setattr("api.load_tu_research", lambda: [])
    def fail_if_requested(*args, **kwargs):
        raise AssertionError("Source-page links must not be fetched through the PDF/download proxy")
    monkeypatch.setattr("api.requests.get", fail_if_requested)
    client = app.test_client()
    for endpoint in ("/api/pdf", "/api/download"):
        response = client.get(endpoint, query_string={"url": source})
        assert response.status_code == 403


def test_official_material_types_select_the_correct_endpoints(monkeypatch):
    from api import _build_indexes

    records = [
        {"id": "legacy-cehrd", "source": "cehrd-learning", "title": "English Grade 4", "category": "Textbook"},
        {"id": "guide-cehrd", "source": "cehrd-learning", "title": "बालविकास सहयोगी पुस्तिका",
         "category": "Teaching Materials", "materialType": "Teacher Guide"},
        {"id": "guide-cdc", "source": "cdc-official", "title": "शिक्षक निर्देशिका कक्षा ५ नेपाली",
         "category": "Teaching Materials", "materialType": "Teacher Guide", "grade": 5},
        {"id": "curriculum-cehrd", "source": "cehrd-learning", "title": "श्रवणदृष्टिविहीन बालबालिका कक्षा १-३ को पाठ्यक्रम अनुकूलन",
         "category": "Teaching Materials", "materialType": "Curriculum"},
        {"id": "curriculum-cdc", "source": "cdc-official", "title": "आधारभूत तहको पाठ्यक्रम",
         "category": "Teaching Materials", "materialType": "Curriculum"},
        {"id": "parent-cehrd", "source": "cehrd-learning", "title": "Parent materials",
         "category": "Course Materials", "materialType": "Self-study and parent learning materials",
         "keywords": ["Teacher Guide", "curriculum", "Textbook"]},
        {"id": "text-cdc", "source": "cdc-official", "title": "Mathematics textbook based on new curriculum",
         "category": "Textbook", "materialType": "Textbook", "keywords": ["Teacher Guide"]},
        {"id": "guideline", "source": "cdc-official", "title": "Assessment guidance",
         "category": "Teaching Materials", "materialType": "Guideline"},
    ]
    from api import CATALOG_CACHE
    for key in ("index_source", "index_grade", "index_language"):
        monkeypatch.setitem(CATALOG_CACHE, key, {})
    _build_indexes(records)
    monkeypatch.setattr("api.load_all_books", lambda: records)
    client = app.test_client()
    expected = {
        "/api/teacher-guides": {"guide-cehrd", "guide-cdc"},
        "/api/curriculum": {"curriculum-cehrd", "curriculum-cdc"},
        "/api/textbooks": {"legacy-cehrd", "text-cdc"},
    }
    for endpoint, ids in expected.items():
        response = client.get(endpoint)
        assert response.status_code == 200
        assert {book["id"] for book in response.json["data"]} == ids


def test_papers_flatten_all_groups_with_stable_ids_and_exact_filters():
    from api import load_all_books

    c = app.test_client()
    books = load_all_books()
    groups = {b["id"]: b for b in books if b.get("question_papers")}
    count = sum(len(b["question_papers"]) for b in groups.values())
    first = c.get("/api/papers?limit=200").json
    assert first["meta"]["total"] == first["meta"]["catalogTotal"] == count
    rows = first["data"] + [
        p
        for page in range(2, first["meta"]["pages"] + 1)
        for p in c.get("/api/papers", query_string={"page": page, "limit": 200}).json["data"]
    ]
    assert len(rows) == len({p["id"] for p in rows}) == count
    assert {p["groupId"] for p in rows} == set(groups)
    assert first["data"][0]["id"] == c.get("/api/papers?limit=1").json["data"][0]["id"]
    for key, facets in first["facets"].items():
        assert sum(f["count"] for f in facets) == count
        assert len(facets) == len({f["value"] for f in facets})
    collection_counts = {}
    for row in rows:
        key = row["groupCollection"] or "__unknown__"
        collection_counts[key] = collection_counts.get(key, 0) + 1
    assert collection_counts == {f["value"]: f["count"] for f in first["facets"]["collection"]}
    q = {"authority": "Mid-West University", "subject": "BA", "year": "BS:2081", "kind": "past"}
    expected = [p for p in rows if p["authority"] == q["authority"] and p["subject"] == q["subject"]
                and p["yearKey"] == q["year"] and p["kind"] == q["kind"]]
    assert expected
    filtered = c.get("/api/papers", query_string={**q, "limit": 2}).json
    assert filtered["meta"]["total"] == len(expected)
    assert filtered["data"] == expected[:2]
    next_page = c.get("/api/papers", query_string={**q, "limit": 2, "page": 2}).json["data"]
    assert next_page == expected[2:4]
    collection = expected[0]["groupCollection"]
    combined_expected = [row for row in expected if row["groupCollection"] == collection]
    combined = c.get("/api/papers", query_string={**q, "collection": collection, "limit": 1}).json
    assert combined["meta"]["total"] == len(combined_expected)
    assert combined["data"] == combined_expected[:1]
    assert combined["facets"] == first["facets"]
    assert c.get("/api/papers", query_string={**q, "collection": collection, "limit": 1, "page": 2}).json["data"] == combined_expected[1:2]
    assert c.get("/api/papers?collection=not-a-collection").json["meta"]["total"] == 0
    assert c.get("/api/papers?collection=health%20loksewa").json["meta"]["total"] == 0
    searched = c.get("/api/papers", query_string={**q, "q": "language", "limit": 200}).json
    assert 0 < searched["meta"]["total"] <= len(expected)
    assert all(p["id"] in {row["id"] for row in expected} for p in searched["data"])
    assert c.get("/api/papers?authority=not-a-record").json["meta"]["total"] == 0
    assert c.get("/api/papers?page=0").status_code == 400
    old_group = c.get("/api/books/nwa-pokhara-bba-past-papers").json["data"]
    assert old_group == groups[old_group["id"]]


def test_papers_keep_unknown_calendar_kind_and_source_access_separate():
    from api import paper_rows

    group = {"id": "fixture", "title": "Collection", "source": "unknown", "question_papers": [
        {"title": "Original paper (2083-01-01 BS)", "classification": "original scan", "year": "2083",
         "sourceUrl": "https://publisher.example/scan"},
        {"title": "Model questions", "year": "2082", "readUrl": "https://publisher.example/model.pdf"},
        {"title": "Unknown metadata", "year": "2017", "readUrl": "javascript:alert(1)"},
        {"title": "Publisher reformatted questions", "classification": "Publisher retyped solution; not original scan",
         "sourceUrl": "//publisher.example/unsafe"},
    ]}
    rows = {p["title"]: p for p in paper_rows([group])}
    scan = rows["Original paper (2083-01-01 BS)"]
    assert scan["kind"] == "past" and scan["yearKey"] == "BS:2083"
    assert scan["format"] == "Source page" and scan["readUrl"] is None
    assert scan["sourceUrl"] == "https://publisher.example/scan"
    model = rows["Model questions"]
    assert model["kind"] == "model" and model["yearKey"] == "unspecified:2082"
    assert model["format"] == "PDF"
    unknown = rows["Unknown metadata"]
    assert unknown["kind"] == "unknown" and unknown["authority"] is None and unknown["subject"] is None
    assert unknown["yearKey"] == "unspecified:2017" and unknown["readUrl"] is None
    retyped = rows["Publisher reformatted questions"]
    assert retyped["kind"] == "supplementary" and retyped["sourceUrl"] is None


def test_papers_expose_only_individual_source_images():
    from api import load_all_books, paper_rows

    group = {
        "id": "fixture",
        "title": "Exam collection",
        "coverUrl": "https://publisher.example/group.jpg",
        "question_papers": [
            {"title": "Original cover", "coverUrl": " https://publisher.example/scan.jpg "},
            {"title": "No cover"},
            {"title": "Held", "verificationStatus": "held: wrong file", "coverUrl": "https://publisher.example/old.jpg"},
            {"title": "Invalid scheme", "coverUrl": "javascript:alert(1)"},
            {"title": "Relative", "coverUrl": "//publisher.example/scan.jpg"},
            {"title": "Credentials", "coverUrl": "https://user:pass@publisher.example/scan.jpg"},
        ],
    }
    rows = {row["title"]: row for row in paper_rows([group])}
    assert rows["Original cover"]["coverUrl"] == "https://publisher.example/scan.jpg"
    assert all(row["coverUrl"] is None for title, row in rows.items() if title != "Original cover")

    books = {b["id"]: b for b in load_all_books()}
    nested = books["slg-ahw-7767d87533"]
    source = next(p for p in nested["question_papers"] if p.get("coverUrl"))
    flattened = {p["title"]: p for p in paper_rows([nested])}
    assert flattened[source["title"]]["coverUrl"] == source["coverUrl"]
    assert flattened[source["title"]]["coverUrl"] != nested["coverUrl"]
    assert app.test_client().get("/api/books/slg-ahw-7767d87533").json["data"] == nested
