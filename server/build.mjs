// dist/ = only what the page needs: the site, and Leo's model from "3D Models/leo/web"
import { cp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
const here = new URL('.', import.meta.url), root = new URL('../', here), out = new URL('dist/', here), WEB = '3D Models/leo/web/';
await rm(out, { recursive: true, force: true }); await mkdir(new URL('leo/', out), { recursive: true });
for (const f of ['index.html', 'tower.js', 'code.js']) { const s = (await readFile(new URL('site/' + f, root), 'utf8')).replaceAll('../' + WEB, './leo/'); if (s.includes('../')) throw new Error(f + ' still points outside the site'); await writeFile(new URL(f, out), s); }
for (const f of ['leo.js', 'styles.js', 'leo-web-grain.glb', 'leo-poses.bin']) await cp(new URL(encodeURI(WEB + f), root), new URL('leo/' + f, out));
console.log('dist ready');
