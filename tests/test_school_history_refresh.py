"""School refresh: provenance, explicit drafts, and reader-safe classified links."""
import json
from collections import Counter
from pathlib import Path

from api import app, load_all_books, paper_rows

MANIFEST = json.loads((Path(__file__).resolve().parents[1] / 'metadata' / 'grade11_12_school_refresh_2026-12-30.json').read_text())

def test_school_textbooks_have_verified_grade_and_edition_evidence():
    books = {b['id']: b for b in load_all_books()}
    added = [books[i] for i in MANIFEST['newBookIds']]
    assert len(added) == 9
    assert Counter(b['grade'] for b in added) == {11: 6, 12: 3}
    for b in added:
        assert b['source'] == 'cdc-official'
        assert b['readUrl'].startswith('https://giwmscdnone.gov.np/')
        assert b['accessType'] == 'external-link-only'
        assert not b.get('coverUrl')
        assert b['editionEvidence']
        if b.get('editionStatus') == 'Feedback draft':
            assert b['edition'] == 'First Edition'
            assert b['editionYear'] == 2024 and b['yearCalendar'] == 'AD'
            assert 'Feedback Copy' in b['title']
        else:
            assert b['compilationYear'] == 2077
            assert b['compilationYearCalendar'] == 'BS'
            assert not b.get('editionYear')
    assert sum(b.get('editionStatus') == 'Feedback draft' for b in added) == 3

def test_school_papers_classification_and_link_integrity():
    books = {b['id']: b for b in load_all_books()}
    rows = paper_rows(list(books.values()))
    added = [r for r in rows if r['groupId'] in MANIFEST['newPaperGroupIds']]
    assert len(added) == 40 and len({r['id'] for r in added}) == 40
    assert Counter(r['kind'] for r in added) == {'past': 34, 'supplementary': 6}
    assert Counter(r['format'] for r in added) == {'PDF': 38, 'Source page': 2}
    assert len({r['readUrl'] for r in added if r['readUrl']}) == 38
    assert not {r['readUrl'] for r in added if r['readUrl']} & {r['readUrl'] for r in rows if r['groupId'] not in MANIFEST['newPaperGroupIds']}
    for p in MANIFEST['newPapers']:
        group = books[p['groupId']]
        nested = next(n for n in group['question_papers'] if n['id'] == p['id'])
        flat = next(r for r in added if r['groupId'] == p['groupId'] and r['title'] == p['title'])
        assert flat['kind'] == p['kind']
        assert flat['readUrl'] == p['readUrl'] and flat['sourceUrl'] == p['sourceUrl']
        assert nested['grade'] == p['grade']
        assert flat['yearCalendar'] == 'BS'
        assert flat['rightsNote'] and not flat['coverUrl']
        if p['grade'] == 11:
            assert 'HISSAN' in flat['authority']
            assert 'NEB' not in flat['authority']
        if not p['readUrl']:
            assert flat['kind'] == 'supplementary'
            assert not any(nested.get(k) for k in ('readUrl','downloadUrl','url'))
    client = app.test_client()
    resp = client.get('/api/papers', query_string={'collection':'NEB Grade 12 Past Papers','sort':'latest','limit':200})
    assert resp.status_code == 200
    assert all(r['groupCollection'] == 'NEB Grade 12 Past Papers' for r in resp.json['data'])
    assert any(r['groupId'] in MANIFEST['newPaperGroupIds'] for r in resp.json['data'])
    assert resp.json['data'][0]['year'] == '2083'
