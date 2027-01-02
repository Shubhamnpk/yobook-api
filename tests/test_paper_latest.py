from api import _paper_latest_key, app


def test_latest_paper_sort_across_pages_and_contextual_counts():
    client = app.test_client()
    args = {'collection': 'Lok Sewa Preparation', 'sort': 'latest', 'facetScope': 'filtered'}
    combined = client.get('/api/papers', query_string={**args, 'limit': 200}).json
    assert combined['meta']['total'] == 188
    assert combined['meta']['sort'] == 'latest'
    assert combined['meta']['facetScope'] == 'filtered'
    first = client.get('/api/papers', query_string={**args, 'limit': 24, 'page': 1}).json
    second = client.get('/api/papers', query_string={**args, 'limit': 24, 'page': 2}).json
    assert first['data'] + second['data'] == combined['data'][:48]
    assert combined['data'] == sorted(combined['data'], key=_paper_latest_key)
    assert sum(f['count'] for f in combined['facets']['kind']) == 188
    for kind in combined['facets']['kind']:
        actual = client.get('/api/papers', query_string={**args, 'kind': kind['value'], 'limit': 1}).json
        assert actual['meta']['total'] == kind['count']
        assert actual['facets']['kind'] == combined['facets']['kind']
    zero = client.get('/api/papers', query_string={**args, 'q':'impossible-search-abcdef'}).json
    assert zero['meta']['total'] == 0 and zero['facets']['kind'] == []

def test_latest_calendar_sort_does_not_compare_raw_year_or_guess_calendar():
    def row(id, year, calendar, title):
        return {'id':id, 'year':year, 'yearCalendar':calendar, 'title':title, 'kind':'past'}
    rows = [
      row('bs-old', '2076','BS','Old 2076-12-01 BS'),
      row('ad-new', '2025','AD','2025-09-14 AD'),
      row('bs-recent','2083','BS','Recent 2083-05-24 BS'),
      row('bs-year','2083','BS','Year-only 2083 BS'),
      row('bs-jan','2083','BS','Recent २०८३।०१।१२ BS'),
      row('undated','2084',None,'Unspecified 2084'),
      row('missing',None,None,'Missing'),
    ]
    assert [r['id'] for r in sorted(rows,key=_paper_latest_key)][:5] == ['bs-recent','bs-jan','bs-year','ad-new','bs-old']
    assert {r['id'] for r in sorted(rows,key=_paper_latest_key)[-2:]} == {'undated','missing'}

def test_gyan_sagar_holds_only_verified_404_and_remains_supplementary():
    client = app.test_client()
    old = client.get('/api/papers', query_string={'q':'Gorkhapatra','limit':200}).json
    group = [r for r in old['data'] if r['groupId']=='qbn-gyan-sagar-from-gorkhapatra-daily-fa528c3610']
    assert len(group)==87
    assert all(r['kind']=='supplementary' and r['sourceUrl'] is None for r in group)
    assert all(r['readUrl'] is None and r['availabilityHeld'] for r in group)
    assert sum('Archived PDF returned HTTP 404' in r['availabilityNote'] for r in group)==5
    visible = client.get('/api/papers', query_string={'collection':'Lok Sewa Preparation','excludeHeld':'true','facetScope':'filtered','limit':200}).json
    assert visible['meta']['total']==101 and visible['meta']['heldTotal']==87
    assert sum(f['count'] for f in visible['facets']['kind'])==101
    assert all(r['availabilityNote'] for r in group)
    assert next(r for r in group if r['title'].endswith('Part 227'))['id']=='paper-a16bdce1d9d5d4dd9eca'

def test_oldest_and_title_sorts_global_and_unknown_last():
    from api import _paper_latest_key, app
    c = app.test_client()
    args = {'collection': 'Lok Sewa Preparation', 'excludeHeld': 'true', 'limit': 200}
    for order in ('oldest', 'title'):
        result = c.get('/api/papers', query_string={**args, 'sort': order}).get_json()
        assert result['meta']['sort'] == order
        rows = result['data']
        if order == 'title':
            assert rows == sorted(rows, key=lambda row: (row['title'].casefold(), row['id']))
        else:
            def key(row):
                unknown, month, calendar, day, *tie = _paper_latest_key(row)
                return unknown, -month, calendar, -day, *tie
            assert rows == sorted(rows, key=key)
        first = c.get('/api/papers', query_string={**args, 'sort': order, 'limit': 24, 'page': 1}).get_json()
        second = c.get('/api/papers', query_string={**args, 'sort': order, 'limit': 24, 'page': 2}).get_json()
        assert first['data'] + second['data'] == rows[:48]
