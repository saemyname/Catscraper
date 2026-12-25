// dist/ = only what the page needs: the site, and Leo's model from "3D Models/leo/web"
import { cp, mkdir, readFile, readdir, rm, writeFile } from 'node:fs/promises';
const here = new URL('.', import.meta.url), root = new URL('../', here), out = new URL('dist/', here), WEB = '3D Models/leo/web/';
const PAGE = ['index.html', 'tower.js', 'code.js', 'photo.js'], PICTURE = 'og.jpg', LEO = ['leo.js', 'styles.js', 'leo-web-grain.glb', 'leo-poses.bin'];
// overwrite in place (a running `npm run dev` loses the folder if it is deleted), then drop what no longer belongs
await mkdir(new URL('leo/', out), { recursive: true });
for (const [dir, keep] of [[out, [...PAGE, PICTURE, 'leo']], [new URL('leo/', out), LEO]]) for (const f of await readdir(dir)) if (!keep.includes(f)) await rm(new URL(encodeURIComponent(f), dir), { recursive: true });
for (const f of PAGE) { const s = (await readFile(new URL('site/' + f, root), 'utf8')).replaceAll('../' + WEB, './leo/'); if (s.includes('../')) throw new Error(f + ' still points outside the site'); await writeFile(new URL(f, out), s); }
await cp(new URL('site/' + PICTURE, root), new URL(PICTURE, out));
for (const f of LEO) await cp(new URL(encodeURI(WEB + f), root), new URL('leo/' + f, out));
console.log('dist ready');
