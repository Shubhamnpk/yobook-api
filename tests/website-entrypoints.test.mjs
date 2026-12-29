import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const fixtures = JSON.parse(readFileSync(process.argv[2], 'utf8'));
function pageHarness(filename, fetch) {
  const html = readFileSync(filename, 'utf8');
  const elements = new Map();
  function element(attributes = {}) {
    const events = {};
    const classes = new Set();
    return {
      dataset: {}, style: {}, parentElement: {}, value: '', textContent: '', innerHTML: '', attributes, events,
      classList: { toggle: (key, active) => active ? classes.add(key) : classes.delete(key), add: key => classes.add(key), remove: key => classes.delete(key), contains: key => classes.has(key) },
      setAttribute(key, value) { this.attributes[key] = value; },
      addEventListener(event, handler) { events[event] = handler; },
      replaceChildren(...children) { this.children = children; },
      appendChild(child) { this.children ??= []; this.children.push(child); },
      closest: () => null,
      querySelector: () => allSource,
    };
  }
  const allSource = element();
  const gradeButtons = [...html.matchAll(/<button type="button" class="chip(?: active)?" data-grade="([^"]*)" aria-pressed="(true|false)"/g)].map(match => {
    const item = element({ 'aria-pressed': match[2] }); item.dataset.grade = match[1];
    if (match[2] === 'true') item.classList.add('active');
    item.closest = () => item;
    return item;
  });
  const document = {
    getElementById(id) {
      assert.ok(html.includes(`id="${id}"`), `Missing actual element #${id} in ${filename}`);
      if (!elements.has(id)) elements.set(id, element());
      return elements.get(id);
    },
    querySelector: () => allSource,
    querySelectorAll(selector) {
      if (selector === '#gradeFilter .chip') return gradeButtons;
      if (selector === '#sourceFilter .source-item') return [allSource];
      return [];
    },
    createElement: () => element(),
  };
  const window = { location: { origin: 'https://preview.example' } };
  const context = vm.createContext({ document, window, fetch, URL, URLSearchParams, AbortController, console, setTimeout, clearTimeout, performance, Intl, Option: function(label,value) { this.label=label; this.value=value; } });
  const code = html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
  vm.runInContext(code, context, { filename });
  return { context, document, allSource, gradeButtons };
}
const flush = () => new Promise(resolve => setImmediate(resolve));
const response = data => ({ ok: true, status: 200, json: async () => data, headers: new Headers({ 'content-type': 'application/json' }) });
const pending = [];
const website = pageHarness('index.html', (url, init) => {
  assert.ok(url.startsWith('https://preview.example/api/'), 'Website must target the same origin');
  if (url.endsWith('/sources')) return Promise.resolve(response(fixtures.sources));
  return new Promise(resolve => pending.push({ url: new URL(url), init, resolve }));
});
const {document, allSource, gradeButtons} = website;
assert.equal(gradeButtons.length, 13);
assert.equal(pending.length, 1);
assert.equal(pending[0].url.searchParams.get('source'), 'cehrd-learning');
pending[0].resolve(response(fixtures.defaultBooks));
await flush();
allSource.onclick();
const gradeClick = document.getElementById('gradeFilter').events.click;
const grade1 = gradeButtons.find(button => button.dataset.grade === '1');
const grade12 = gradeButtons.find(button => button.dataset.grade === '12');
gradeClick({ target: grade1 });
gradeClick({ target: grade12 });
assert.equal(pending.at(-1).url.searchParams.get('grade'), '12');
assert.equal(pending.at(-1).url.searchParams.has('source'), false);
assert.equal(pending.at(-2).init.signal.aborted, true, 'Superseded requests must be cancelled');
assert.equal(grade1.attributes['aria-pressed'], 'false');
assert.equal(grade12.attributes['aria-pressed'], 'true');
pending.at(-1).resolve(response(fixtures.grade12));
await flush();
const result = document.getElementById('resultMeta').textContent;
assert.match(result, /Showing \d+ books · Grade 12 · All sources/);
assert.ok(result.includes(String(fixtures.grade12.meta.total)));
const grid = document.getElementById('bookGrid');
assert.ok(grid.innerHTML.includes('Grade 12'));
assert.ok(!grid.innerHTML.includes('Grade Grade 12'));
const latestGrid = grid.innerHTML;
// Simulate a previous, already-queued response that ignores abort and arrives last.
pending.at(-2).resolve(response(fixtures.grade1));
await flush();
assert.equal(grid.innerHTML, latestGrid);
assert.equal(document.getElementById('resultMeta').textContent, result);

// A source-only scan is read from the publisher page, never treated as a file.
const questionPaperRows = [
  { title: 'Original scan', classification: 'original scan', sourceUrl: 'https://publisher.example/paper?a=1&b=2' },
  { title: 'Invalid source', sourceUrl: 'javascript:alert(1)' },
  { title: 'Direct PDF', readUrl: 'https://publisher.example/paper.pdf' },
];
website.context.papersForTest = questionPaperRows;
vm.runInContext("renderQuestionPapers({title: 'Question collection'}, papersForTest)", website.context);
const paperHTML = document.getElementById('paperCollection').innerHTML;
const sourceOnlyHTML = paperHTML.split('Invalid source')[0];
assert.match(sourceOnlyHTML, /href="https:\/\/publisher\.example\/paper\?a=1&amp;b=2"/);
assert.match(sourceOnlyHTML, /target="_blank" rel="noopener noreferrer"/);
assert.match(sourceOnlyHTML, /> Source<\/a>/);
assert.match(sourceOnlyHTML, /original scan/);
assert.ok(!sourceOnlyHTML.includes('openQuestionPaper'));
assert.ok(!sourceOnlyHTML.includes(' download>'));
assert.ok(!paperHTML.includes('javascript:'));
assert.match(paperHTML, /openQuestionPaper\('https:\/\/publisher\.example\/paper\.pdf'/);
assert.match(paperHTML, /href="https:\/\/publisher\.example\/paper\.pdf" target="_blank" download>/);

// Exercise the actual new Papers UI script, including every facet and the
// independent Books tab, using genuine Flask endpoint payloads.
document.getElementById('papersTab').events.click();
assert.equal(document.getElementById('booksCatalog').hidden, true);
assert.equal(document.getElementById('papersCatalog').hidden, false);
assert.equal(pending.at(-1).url.pathname, '/api/papers');
pending.at(-1).resolve(response(fixtures.papers));
await flush();
const paperGrid = document.getElementById('paperGrid');
assert.ok(paperGrid.innerHTML.includes(fixtures.papers.data[0].title));
assert.ok(document.getElementById('paperCatalogTotal').textContent);
assert.match(paperGrid.innerHTML, /Source credit:/);
assert.match(paperGrid.innerHTML, /data-paper-group=/);
const firstCard = paperGrid.innerHTML.split('</article>')[0];
assert.match(firstCard, />Source /);
assert.ok(!firstCard.includes('Open PDF'), 'Source-only paper must not be offered as a direct PDF');
document.getElementById('paperAuthority').value = 'Mid-West University';
document.getElementById('paperAuthority').events.change();
document.getElementById('paperSubject').value = 'BA';
document.getElementById('paperSubject').events.change();
document.getElementById('paperYear').value = 'BS:2081';
document.getElementById('paperYear').events.change();
document.getElementById('paperKind').value = 'past';
document.getElementById('paperKind').events.change();
const exactParams = pending.at(-1).url.searchParams;
for (const [k,v] of Object.entries({authority:'Mid-West University', subject:'BA', year:'BS:2081', kind:'past', page:'1'})) {
    assert.equal(exactParams.get(k), v);
}
assert.equal(pending.at(-2).init.signal.aborted, true);
pending.at(-1).resolve(response(fixtures.paperFiltered));
await flush();
assert.ok(document.getElementById('paperResultMeta').textContent.includes(String(fixtures.paperFiltered.meta.total)));
assert.match(paperGrid.innerHTML, /Open PDF/);
assert.match(paperGrid.innerHTML, /2081 BS/);
const htmlAfterFilter = paperGrid.innerHTML;
pending.at(-2).resolve(response(fixtures.papers));
await flush();
assert.equal(paperGrid.innerHTML, htmlAfterFilter, 'A stale request must not replace filtered papers');
document.getElementById('paperSearch').value = 'no-such-paper-test';
document.getElementById('paperSearch').events.input();
await new Promise(resolve=>setTimeout(resolve, 350));
assert.equal(pending.at(-1).url.searchParams.get('q'),'no-such-paper-test');
pending.at(-1).resolve(response(fixtures.paperEmpty));
await flush();
assert.match(paperGrid.innerHTML, /No papers match/);
document.getElementById('paperClear').events.click();
assert.equal(pending.at(-1).url.searchParams.has('authority'),false);
assert.equal(pending.at(-1).url.searchParams.has('q'),false);
pending.at(-1).resolve(response(fixtures.papers));
await flush();
document.getElementById('paperNext').events.click();
assert.equal(pending.at(-1).url.searchParams.get('page'),'2');
pending.at(-1).resolve(response(fixtures.paperPage2));
await flush();
assert.match(document.getElementById('paperPageStatus').textContent,/Page 2 of/);
document.getElementById('booksTab').events.click();
assert.equal(document.getElementById('booksCatalog').hidden,false);
assert.equal(document.getElementById('papersCatalog').hidden,true);
assert.equal(grid.innerHTML, latestGrid, 'Returning to Books preserves its results');

const playgroundCalls = [];
const playground = pageHarness('playground.html', async (url) => {
  playgroundCalls.push(new URL(url));
  return response(url.endsWith('/sources') ? fixtures.sources : fixtures.defaultBooks);
});
await flush();
const pc = playground.context;
const endpoints = vm.runInContext('endpoints.map(e => e.path)', pc);
for (const path of fixtures.apiPaths) assert.ok(endpoints.includes(path), `Playground missing ${path}`);
assert.ok(endpoints.includes('/api/pdf'));
assert.ok(playgroundCalls.every(url => url.origin === 'https://preview.example'));
const booksUrl = vm.runInContext("fields.grade.value='12'; fields.source.value=''; buildUrl(endpointById('books'))", pc);
assert.equal(new URL(booksUrl).searchParams.get('grade'), '12');
assert.equal(new URL(booksUrl).searchParams.has('source'), false);
vm.runInContext("selectedEndpoint = endpointById('papers'); fields.authority.value='Mid-West University'; fields.year.value='BS:2081'; fields.kind.value='past'; refreshSelection()", pc);
const papersUrl = vm.runInContext("buildUrl(endpointById('papers'))", pc);
assert.equal(new URL(papersUrl).pathname, '/api/papers');
assert.equal(new URL(papersUrl).searchParams.get('year'), 'BS:2081');
assert.equal(new URL(papersUrl).searchParams.get('authority'), 'Mid-West University');
assert.equal(playground.document.getElementById('authority').parentElement.hidden,false);
assert.equal(playground.document.getElementById('grade').parentElement.hidden,true);
vm.runInContext("selectedEndpoint = endpointById('research'); refreshSelection()", pc);
assert.equal(playground.document.getElementById('grade').parentElement.hidden, true);
assert.equal(playground.document.getElementById('institute').parentElement.hidden, false);
vm.runInContext("selectedEndpoint = endpointById('pdf'); refreshSelection()", pc);
assert.equal(playground.document.getElementById('url').parentElement.hidden, false);
assert.equal(playground.document.getElementById('grade').parentElement.hidden, true);
console.log('Website grade controls, race safety, API origin and playground OpenAPI coverage passed');
