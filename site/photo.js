// The two pictures a visitor can keep: a poster (story size) and four cuts, like a photo booth. shots = canvases drawn by index.html
export const SHOTS = { poster: [1080, 1920], cut: [960, 1180] };
const INK = '#241a2c', CREAM = '#ffe9bd', PLUM = '#4a3048', font = (w, s) => `${w} ${s}px ui-rounded, "SF Pro Rounded", system-ui, sans-serif`;
const sheet = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };
function text(x, t, X, Y, w, s, col, al = 'left', gap = 0) { x.font = font(w, s); x.fillStyle = col; x.textAlign = al; if ('letterSpacing' in x) x.letterSpacing = gap + 'px'; x.fillText(t, X, Y); }
const jpg = c => new Promise((ok, no) => c.toBlob(b => b ? ok(b) : no(new Error('no picture')), 'image/jpeg', .93));

export function poster(shot, title, date) {
  const [W, H] = SHOTS.poster, [c, x] = sheet(W, H), box = (i, r) => { x.beginPath(); x.roundRect(i, i, W - 2 * i, H - 2 * i, r); }; x.drawImage(shot, 0, 0, W, H);
  const g = x.createLinearGradient(0, H - 560, 0, H - 40); g.addColorStop(0, '#241a2c00'); g.addColorStop(.42, '#241a2cf2'); g.addColorStop(1, INK); x.save(); box(42, 44); x.clip(); x.fillStyle = g; x.fillRect(0, H - 560, W, 560); x.restore();
  x.strokeStyle = CREAM; x.lineWidth = 5; box(40, 46); x.stroke();
  text(x, 'Catscraper', 92, H - 206, 850, 150, CREAM, 'left', -5); text(x, title, 98, H - 116, 650, 46, CREAM); text(x, date, W - 98, H - 116, 650, 46, CREAM, 'right'); return jpg(c);
}
export function cuts(shots, title, date) {
  const W = 1080, H = 1500, m = 48, gap = 24, w = (W - 2 * m - gap) / 2, h = 590, [c, x] = sheet(W, H); x.fillStyle = '#f6e3bb'; x.fillRect(0, 0, W, H);
  const d = x.getImageData(0, 0, W, H), a = d.data; for (let y = 0; y < H; y += 2) for (let X = 0; X < W; X += 2) { const n = (Math.random() - .5) * 16; for (const o of [0, 1, W, W + 1]) { const q = (y * W + X + o) * 4; a[q] += n; a[q + 1] += n; a[q + 2] += n; } } x.putImageData(d, 0, 0);   // paper grain
  shots.forEach((s, i) => { const X = m + (i % 2) * (w + gap), Y = m + (i >> 1) * (h + gap); x.save(); x.beginPath(); x.roundRect(X, Y, w, h, 14); x.clip(); x.drawImage(s, X, Y, w, h); x.restore(); });
  const b = m + 2 * h + gap; text(x, 'Catscraper', m + 4, b + 116, 850, 88, INK, 'left', -3); text(x, date, W - m - 4, b + 82, 650, 38, PLUM, 'right'); text(x, title, W - m - 4, b + 130, 650, 38, PLUM, 'right'); return jpg(c);
}
