// Runs the real server on this computer with an empty, temporary store.
import test, { after, before } from 'node:test'; import assert from 'node:assert/strict'; import { spawn } from 'node:child_process'; import { mkdtempSync, rmSync } from 'node:fs'; import { tmpdir } from 'node:os'; import { join } from 'node:path';
import { FIELDS, decode, encode, valid } from '../../site/code.js';
const U = 'http://localhost:8799', dir = mkdtempSync(join(tmpdir(), 'cats-')), key = n => n.toString(16).padStart(32, '0'); let p;
const start = async (n = 0) => { p = spawn('npx', ['wrangler', 'dev', '--port', '8799', '--persist-to', dir, '--var', 'ADMIN_KEY:test-key', '--var', 'NEIGHBOURS:' + n], { cwd: new URL('..', import.meta.url), detached: true, stdio: 'ignore' }); for (let i = 0; i < 100; i++) { try { if ((await fetch(U + '/api/cats')).ok) return; } catch {} await new Promise(r => setTimeout(r, 200)); } throw new Error('server did not start'); };
const stop = async () => { const gone = new Promise(r => p.once('exit', r)); process.kill(-p.pid, 'SIGTERM'); await gone; };
before(() => start()); after(async () => { await stop(); rmSync(dir, { recursive: true, force: true }); });
const post = (body, ip = '10.0.0.1', head = {}) => fetch(U + '/api/cats', { method: 'POST', headers: { 'content-type': 'application/json', 'cf-connecting-ip': ip, ...head }, body: typeof body === 'string' ? body : JSON.stringify(body) }), list = async () => (await (await fetch(U + '/api/cats')).json()).cats;

test('every choice survives being saved', () => { for (const [k, v] of Object.entries(FIELDS)) for (const x of v) { const d = Object.fromEntries(Object.entries(FIELDS).map(([a, b]) => [a, b[0]])); d[k] = x; assert.ok(valid(encode(d))); assert.deepEqual(decode(encode(d)), d); } });
test('a cat is kept and comes back in order', async () => {
  assert.deepEqual(await list(), []); const a = await post({ code: '00000000', key: key(1) }); assert.equal(a.status, 201); await post({ code: '43244333', key: key(2) }); assert.deepEqual((await list()).map(c => c[1]), ['00000000', '43244333']);
});
test('trying again does not leave a second cat', async () => { const n = (await list()).length, r = await (await post({ code: '10000000', key: key(1) })).json(); assert.equal(r.cats.length, n); assert.equal(r.cats.find(c => c[0] === r.id)[1], '10000000'); });
test('anything that is not a cat is refused', async () => { const n = (await list()).length; for (const b of [{ code: '90000000', key: key(9) }, { code: '0000000', key: key(9) }, { code: 'hello wo', key: key(9) }, { code: 0, key: key(9) }, { code: '00000000', key: 'x' }, { code: '00000000' }, 'null', '[]', '{', 'x'.repeat(5000)]) assert.equal((await post(b)).status, 400); assert.equal((await list()).length, n); });
test('other websites cannot post', async () => assert.equal((await post({ code: '00000000', key: key(8) }, '10.0.0.8', { origin: 'https://example.com' })).status, 403));
test('five a day from one connection, others still welcome', async () => {
  const s = []; for (let i = 0; i < 6; i++) s.push((await post({ code: '00000000', key: key(100 + i) }, '10.9.9.9')).status); assert.deepEqual(s, [201, 201, 201, 201, 201, 429]); assert.equal((await post({ code: '00000000', key: key(200) }, '10.9.9.8')).status, 201);
});
test('visitors arriving at once all get a place', async () => { const n = (await list()).length, r = await Promise.all(Array.from({ length: 20 }, (_, i) => post({ code: '00000000', key: key(300 + i) }, '10.1.0.' + i))); assert.ok(r.every(x => x.status === 201)); const l = await list(); assert.equal(l.length, n + 20); assert.equal(new Set(l.map(c => c[0])).size, l.length); });
test('only the admin key removes a cat', async () => { const id = (await list())[0][0], del = k => fetch(`${U}/api/cats/${id}`, { method: 'DELETE', headers: { 'x-admin-key': k } }); assert.equal((await del('wrong')).status, 403); assert.equal((await del('test-key')).status, 200); assert.ok(!(await list()).some(c => c[0] === id)); });
test('cats are still there after a restart', async () => { const a = await list(); await stop(); await start(); assert.deepEqual(await list(), a); });
test('a hundred neighbours move in above the others, only once', async () => {
  const a = await list(); await stop(); await start(100); const b = await list(); assert.equal(b.length, a.length + 100); assert.deepEqual(b.slice(0, a.length), a); assert.ok(b.every(c => valid(c[1]))); assert.ok(new Set(b.slice(a.length).map(c => c[1])).size > 80);
  const gone = b.at(-1)[0]; await fetch(`${U}/api/cats/${gone}`, { method: 'DELETE', headers: { 'x-admin-key': 'test-key' } }); await stop(); await start(100); assert.deepEqual(await list(), b.slice(0, -1));
  const r = await post({ code: '00000000', key: key(999) }, '10.7.7.7'); assert.equal(r.status, 201); assert.equal((await list()).length, b.length);
});
