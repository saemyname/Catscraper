// The tower everyone shares. Cloudflare Worker + one Durable Object, like Puzzle Pervert.
import { DurableObject } from 'cloudflare:workers';
import { FIELDS, encode, valid } from '../../site/code.js';

const DAILY = 5;                                                   // cats one connection may leave in a day (a family or an office shares one)
const json = (body, status = 200) => Response.json(body, { status, headers: { 'cache-control': 'no-store' } });
const hash = async s => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, '0')).join('');

export class Tower extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env); this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS cats (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT NOT NULL, at INTEGER NOT NULL, key TEXT NOT NULL UNIQUE);
      CREATE TABLE IF NOT EXISTS today (day INTEGER NOT NULL, salt TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS visits (who TEXT PRIMARY KEY, n INTEGER NOT NULL);
      CREATE TABLE IF NOT EXISTS done (what TEXT PRIMARY KEY)`);
    this.neighbours(+env.NEIGHBOURS || 0);
  }
  // random cats that move in once, above whoever is already there. Their keys start with "neighbour-", which no visitor's key can, so they can be told apart later
  neighbours(n) {
    if (!n || this.sql.exec("SELECT what FROM done WHERE what = 'neighbours'").toArray().length) return;
    this.ctx.storage.transactionSync(() => {
      for (let i = 1; i <= n; i++) this.sql.exec('INSERT INTO cats (code, at, key) VALUES (?, ?, ?)', encode(Object.fromEntries(Object.entries(FIELDS).map(([k, v]) => [k, v[Math.random() * v.length | 0]]))), Date.now(), 'neighbour-' + i);
      this.sql.exec("INSERT INTO done VALUES ('neighbours')");
    });
  }
  list() { return this.sql.exec('SELECT id, code FROM cats ORDER BY id').raw().toArray(); }
  // addresses are never stored: only a salted hash, and both the salt and the hashes are thrown away every day
  salt() {
    const day = Math.floor(Date.now() / 864e5), t = this.sql.exec('SELECT day, salt FROM today').toArray()[0]; if (t?.day === day) return t.salt;
    const salt = crypto.randomUUID(); this.sql.exec('DELETE FROM visits'); this.sql.exec('DELETE FROM today'); this.sql.exec('INSERT INTO today VALUES (?, ?)', day, salt); return salt;
  }
  async add(code, key, address) {
    const who = await hash(this.salt() + address), had = this.sql.exec('SELECT id FROM cats WHERE key = ?', key).toArray()[0];
    if (had) { this.sql.exec('UPDATE cats SET code = ? WHERE id = ?', code, had.id); return { id: had.id, cats: this.list() }; }   // the same visitor trying again after a lost answer
    if ((this.sql.exec('SELECT n FROM visits WHERE who = ?', who).toArray()[0]?.n ?? 0) >= DAILY) return null;
    this.sql.exec('INSERT INTO visits VALUES (?, 1) ON CONFLICT (who) DO UPDATE SET n = n + 1', who);
    const { id } = this.sql.exec('INSERT INTO cats (code, at, key) VALUES (?, ?, ?) RETURNING id', code, Date.now(), key).one(); return { id, cats: this.list() };
  }
  remove(id) { return this.sql.exec('DELETE FROM cats WHERE id = ?', id).rowsWritten > 0; }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url), tower = env.TOWER.get(env.TOWER.idFromName('tower')), one = url.pathname.match(/^\/api\/cats\/(\d+)$/);
    if (url.pathname === '/api/cats' && request.method === 'GET') return json({ cats: await tower.list() });
    if (url.pathname === '/api/cats' && request.method === 'POST') {
      const from = request.headers.get('origin'); if (from && from !== url.origin) return json({ error: 'origin' }, 403);
      const text = await request.text(); let b; try { b = text.length < 200 ? JSON.parse(text) : null; } catch { b = null; }
      if (!b || !valid(b.code) || !/^[0-9a-f]{32}$/.test(b.key)) return json({ error: 'cat' }, 400);
      const ip = request.headers.get('cf-connecting-ip') ?? '', done = await tower.add(b.code, b.key, ip.includes(':') ? ip.split(':').slice(0, 4).join(':') : ip);
      return done ? json(done, 201) : json({ error: 'today' }, 429);
    }
    if (one && request.method === 'DELETE' && env.ADMIN_KEY) return await hash(request.headers.get('x-admin-key') ?? '') === await hash(env.ADMIN_KEY) ? json({ removed: await tower.remove(+one[1]) }) : json({ error: 'key' }, 403);
    return json({ error: 'not found' }, 404);
  }
};
