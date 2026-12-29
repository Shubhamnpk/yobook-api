import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, stat } from "node:fs/promises";
import { createReadStream } from "node:fs";
import { Readable } from "node:stream";
import { join, resolve } from "node:path";
import worker from "../cloudflare-worker.js";

const [directory, fixturePath] = process.argv.slice(2);
const cases = JSON.parse(await readFile(fixturePath, "utf8"));
const env = { ASSETS: { async fetch(request) {
  let path = decodeURIComponent(new URL(request.url).pathname);
  if (path === "/") path = "/index.html";
  const filename = resolve(directory, "." + path);
  assert.ok(filename.startsWith(resolve(directory) + "/"));
  try {
    const size = (await stat(filename)).size;
    let type = path.endsWith(".json") ? "application/json" : path.endsWith(".html") ? "text/html" : "application/octet-stream";
    if (path.endsWith(".svg")) type = "image/svg+xml";
    if (path.endsWith(".jpg")) type = "image/jpeg";
    return new Response(request.method === "HEAD" ? null : Readable.toWeb(createReadStream(filename)), {
      headers: { "Content-Type": type, "Content-Length": String(size) },
    });
  } catch (e) {
    if (e.code !== "ENOENT") throw e;
    return new Response("Not found", { status: 404 });
  }
} } };
const origin = "https://local-worker.example";
const get = (p, init) => worker.fetch(new Request(new URL(p, origin), init), env);
for (const [path, fixture] of Object.entries(cases.expected)) {
  const response = await get(path);
  assert.equal(response.status, fixture.status, path);
  assert.equal(response.headers.get("access-control-allow-origin"), "*", path);
  const actual = await response.json();
  if (actual.meta) {
    assert.equal(actual.pagination.totalPages, actual.meta.pages);
    delete actual.pagination;
    delete actual.endpoint;
  }
  assert.deepEqual(actual, fixture.data, path);
}
for (const [id, record] of Object.entries(cases.newBooks)) {
  const response = await get("/api/books/" + encodeURIComponent(id));
  assert.equal(response.status, 200, id);
  assert.deepEqual((await response.json()).data, record);
}
for (const [path, expectedHash] of Object.entries(cases.coverAssets || {})) {
  const response = await get(path);
  assert.equal(response.status, 200, path);
  assert.equal(response.headers.get("content-type"), "image/jpeg", path);
  assert.equal(response.headers.get("access-control-allow-origin"), "*", path);
  assert.equal(createHash("sha256").update(Buffer.from(await response.arrayBuffer())).digest("hex"), expectedHash, path);
}
const preflight = await get("/api/pdf", { method: "OPTIONS", headers: { Origin: "https://bitlibrary.bitnepal.net" } });
assert.equal(preflight.status, 204);
assert.ok(preflight.headers.get("access-control-allow-headers").includes("Range"));
assert.equal((await get("/")).status, 200);
assert.equal((await get("/about")).status, 200);
assert.equal((await get("/docs")).status, 200);
assert.equal((await get("/_catalog/manifest.json")).status, 404);
assert.equal((await get("/api/books", { method: "POST" })).status, 405);
const big = await get(cases.largePath);
assert.equal(big.status, 200);
assert.equal(Number(big.headers.get("content-length")), cases.largeSize);
const hash = createHash("sha256");
for await (const bytes of big.body) hash.update(bytes);
assert.equal(hash.digest("hex"), cases.largeHash, "legacy large asset streaming changed bytes");
const head = await get(cases.largePath, { method: "HEAD" });
assert.equal(Number(head.headers.get("content-length")), cases.largeSize);
assert.equal(await head.text(), "");

let calls = [];
const original = globalThis.fetch;
try {
  globalThis.fetch = async (url, init) => {
    calls.push({ url, init });
    return new Response("test", {
      status: 206, headers: {
        "Content-Type": url === cases.audio ? "audio/mpeg" : "application/pdf",
        "Content-Length": "4", "Content-Range": "bytes 0-3/20",
        "Accept-Ranges": "bytes", "Set-Cookie": "secret=not-forwarded",
      },
    });
  };
  for (const [endpoint, url] of [["audio", cases.audio], ["pdf", cases.pdf], ["download", cases.pdf]]) {
    const response = await get(`/api/${endpoint}?url=${encodeURIComponent(url)}`, { headers: {
      Range: "bytes=0-3", Cookie: "private=x", Authorization: "Bearer private",
    } });
    assert.equal(response.status, 206, endpoint);
    assert.equal(await response.text(), "test");
    assert.equal(response.headers.get("content-range"), "bytes 0-3/20");
    assert.equal(response.headers.get("set-cookie"), null);
    assert.equal(calls.at(-1).init.headers.get("Range"), "bytes=0-3");
    assert.equal(calls.at(-1).init.headers.get("Authorization"), null);
    assert.equal(calls.at(-1).init.headers.get("Cookie"), null);
    assert.equal(calls.at(-1).init.redirect, "manual");
  }
  calls = [];
  globalThis.fetch = async (url) => {
    calls.push(url);
    return new Response(null, { status: 302, headers: { Location: "http://127.0.0.1/admin" } });
  };
  assert.equal((await get(`/api/pdf?url=${encodeURIComponent(cases.pdf)}`)).status, 502);
  assert.equal(calls.length, 1, "must not follow private redirect");
  const before = calls.length;
  assert.equal((await get(`/api/pdf?url=${encodeURIComponent("https://example.com/other.pdf")}`)).status, 403);
  assert.equal(calls.length, before);
  globalThis.fetch = async () => new Response("malicious HTML", { headers: { "Content-Type": "text/html" } });
  const html = await get(`/api/pdf?url=${encodeURIComponent(cases.pdf)}`);
  assert.equal(html.headers.get("content-type"), "application/octet-stream");
  assert.equal(html.headers.get("content-disposition"), "attachment");
  globalThis.fetch = async () => new Response("test", { headers: { "Content-Length": String(51 * 1024 * 1024) } });
  assert.equal((await get(`/api/pdf?url=${encodeURIComponent(cases.pdf)}`)).status, 413);
} finally { globalThis.fetch = original; }
console.log(`Cloudflare: ${Object.keys(cases.expected).length} Flask parity cases, 110 refreshed IDs, raw source hash and proxy security checks passed`);
