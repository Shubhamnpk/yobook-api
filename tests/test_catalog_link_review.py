"""Verified six-record link and classification corrections, no new records."""
from api import app


def test_grade10_computer_science_editions_are_discoverable_and_distinct():
    c = app.test_client()
    result = c.get('/api/textbooks?grade=10&subject=Computer%20Science&full=true').json
    assert result['meta']['total'] == 3
    rows = {item['id']: item for item in result['data']}
    assert set(rows) == {'cdc-official-493', 'pus-259c3e38-24eb-4279-82d3-55eadb725f61', 'pus-c329ad04-8dbf-4ae0-bec5-1e936d275f04'}
    assert all(str(row['grade']) == '10' and row['subject'] == 'Computer Science' for row in rows.values())
    assert rows['cdc-official-493']['language'] == rows['pus-259c3e38-24eb-4279-82d3-55eadb725f61']['language'] == 'en'
    assert rows['pus-c329ad04-8dbf-4ae0-bec5-1e936d275f04']['language'] == 'ne'
    assert len({item['readUrl'] for item in rows.values()}) == 3
    assert c.get('/api/books?limit=1').json['meta']['total'] == 12918


def test_unavailable_legacy_downloads_fall_back_to_existing_reader_urls():
    c = app.test_client()
    expected = {
        'pus-259c3e38-24eb-4279-82d3-55eadb725f61': 'CDC2076BS_ComputerScience-10.pdf',
        'pus-3250543f-5bd6-4d17-a134-c9eb998d68ae': 'Grade_-_9_Animal_Science_-_Animal_Health-I.pdf',
        'pus-72748848-e10a-421c-a5ba-751a841daaec': 'CDC2075BS_ScienceGrade-4.pdf',
        'pus-1d286b66-dafe-41d3-95ff-c5b5404e73ab': 'CDC2078BS_SanskritGrade-3.pdf',
    }
    for ident, ending in expected.items():
        result = c.get(f'/api/books/{ident}').json['data']
        assert not result.get('downloadUrl')
        assert result['readUrl'].startswith('https://pustakalaya.org/')
        assert result['readUrl'].endswith(ending)
