const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// Exercise the shipped functions without loading the graph renderer or a DOM.
const source = fs.readFileSync(path.join(__dirname, '../../static/app.js'), 'utf8');
const functions = source.slice(source.indexOf('  function cancelSearch()'),
  source.indexOf('  function renderSearchResults()'));

function harness() {
  const requests = [];
  const rendered = [];
  const errors = [];
  const context = vm.createContext({
    AbortController, clearTimeout, setTimeout,
    console: { error: (...args) => errors.push(args) },
    searchResultsEl: { classList: { add() {} } },
    fetch: (url, options) => new Promise((resolve, reject) => requests.push({ url, options, resolve, reject })),
    renderSearchResults: () => rendered.push(vm.runInContext('searchResults', context)),
  });
  vm.runInContext(`let searchResults = [], selectedIndex = -1;
    let searchTimeout = null, searchController = null, searchRevision = 0;
    ${functions}
    globalThis.api = { performSearch, cancelSearch };`, context);
  return { ...context.api, requests, rendered, errors };
}

function reply(request, label) {
  request.resolve({ ok: true, json: async () => ({ hits: [{ label }] }) });
}

test('a late old response cannot overwrite the latest query, even if fetch ignores abort', async () => {
  const h = harness();
  const old = h.performSearch('old');
  const current = h.performSearch('café + new');
  assert.equal(h.requests[0].options.signal.aborted, true);
  assert.match(h.requests[1].url, /caf%C3%A9%20%2B%20new/);
  reply(h.requests[1], 'new');
  await current;
  reply(h.requests[0], 'old');
  await old;
  assert.deepEqual(h.rendered.map(hits => hits[0].label), ['new']);
  assert.equal(h.errors.length, 0);
});

test('dismissal while JSON is pending prevents the dropdown from reopening', async () => {
  const h = harness();
  const pending = h.performSearch('query');
  let finishBody;
  let bodyStarted;
  const started = new Promise(resolve => { bodyStarted = resolve; });
  h.requests[0].resolve({ ok: true, json: () => new Promise(resolve => {
    finishBody = resolve;
    bodyStarted();
  }) });
  await started;
  h.cancelSearch();
  finishBody({ hits: [{ label: 'obsolete' }] });
  await pending;
  assert.equal(h.rendered.length, 0);
});

test('clearing the query cancels the request without launching another', async () => {
  const h = harness();
  const pending = h.performSearch('query');
  await h.performSearch('');
  assert.equal(h.requests.length, 1);
  assert.equal(h.requests[0].options.signal.aborted, true);
  reply(h.requests[0], 'obsolete');
  await pending;
  assert.equal(h.rendered.length, 0);
});

test('HTTP failures do not parse or render the error body', async () => {
  const h = harness();
  const pending = h.performSearch('query');
  h.requests[0].resolve({ ok: false, status: 500, json: () => { throw Error('must not parse'); } });
  await pending;
  assert.equal(h.rendered.length, 0);
  assert.equal(h.errors.length, 1);
  assert.match(h.errors[0][1].message, /HTTP 500/);
});

test('an aborted obsolete fetch does not log an error or affect its replacement', async () => {
  const h = harness();
  const old = h.performSearch('old');
  const current = h.performSearch('new');
  const aborted = new Error('cancelled');
  aborted.name = 'AbortError';
  h.requests[0].reject(aborted);
  await old;
  reply(h.requests[1], 'new');
  await current;
  assert.equal(h.errors.length, 0);
  assert.deepEqual(h.rendered.map(hits => hits[0].label), ['new']);
});

test('a late obsolete network failure does not replace or log against current results', async () => {
  const h = harness();
  const old = h.performSearch('old');
  const current = h.performSearch('new');
  reply(h.requests[1], 'new');
  await current;
  h.requests[0].reject(new Error('network unavailable'));
  await old;
  assert.equal(h.errors.length, 0);
  assert.deepEqual(h.rendered.map(hits => hits[0].label), ['new']);
});
