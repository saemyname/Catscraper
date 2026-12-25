// The tower: one thick rope post. Every visitor adds a storey: a round deck to walk on (top at y = 0) and three things of their own choice.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { NOISE } from '../3D Models/leo/web/styles.js';

export const PX = { value: 1 }, STOREY = 5.2, DECK = 5.5, POST_Z = -.55, PX_ = 1.25, PZ = -.25;
export const FLOORS = ['house', 'tunnel', 'cabin', 'cushion'], PERCHES = ['bowl', 'hammock', 'basket', 'shelf'], LEVEL = { mid: 2.0, top: 3.35 };
const SINK = { bowl: -.47, hammock: -.20, basket: -.13, shelf: 0 };   // how deep a cat lies in it
const L = new THREE.Vector3(.45, .75, -.5);

// Same light as the cats: dark in front, warm grain where the moon reaches. kind 1 = rope, 2 = woven, 3 = flat silhouette
function mat(night, ember, kind = 0) {
  return new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uL: { value: L }, uPx: PX, a: { value: new THREE.Vector3(...night) }, b: { value: new THREE.Vector3(...ember) }, k: { value: kind } },
    vertexShader: `varying vec3 vN, vV, vO; void main(){ vec4 p = modelViewMatrix * vec4(position, 1.); vN = normalMatrix * normal; vV = -p.xyz; vO = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * p; }`,
    fragmentShader: `uniform vec3 uL, a, b; uniform float uPx; uniform int k; varying vec3 vN, vV, vO; ${NOISE}
      void main(){ vec3 n = normalize(vN) * (gl_FrontFacing ? 1. : -1.), V = normalize(vV), l = normalize(mat3(viewMatrix) * uL); float f = max(dot(n, V), 0.); vec2 q = gl_FragCoord.xy / uPx;
        float g = h21(floor(q * 1.15)) * .6 + vn(q * .75) * .4 - .5, t = dot(n, l) * .5 + .5 + g * .55; vec3 c0 = a, c1 = b;
        if (k == 1) { float s = fract(vO.y * 15. + vO.x * 1.6); float d = smoothstep(.62, .92, s + g * .3); c0 *= 1. - .55 * d; c1 *= 1. - .6 * d; }
        if (k == 4) { float y = vO.y * 8.2, s = fract(y), w = h21(vec2(floor(y), 3.)); float d = smoothstep(.80, .95, s + g * .10); c0 *= (.93 + .12 * w) * (1. - .52 * d); c1 *= (.93 + .10 * w) * (1. - .42 * d); }
        if (k == 2) { float s = sin(vO.y * 60.) * sin((vO.x + vO.z) * 34.); c0 *= 1. - .4 * step(.1, s + g); c1 *= 1. - .4 * step(.1, s + g); }
        vec3 o = mix(c0, c1, smoothstep(.45, 1.0, t)); float e = 1. - f + g * .42; if (k < 3) o = mix(o, vec3(1., .56, .17), smoothstep(.66, .98, e) * smoothstep(-.3, .5, n.y + .15) * .8);
        gl_FragColor = vec4(o * (1. + g * .15), 1.); }` });
}
const ROPE = mat([.105, .052, .040], [.62, .30, .115], 1), PLUSH = mat([.080, .035, .062], [.50, .20, .17]), WOOD = mat([.050, .024, .034], [.36, .145, .060]), WEAVE = mat([.090, .042, .036], [.55, .24, .085], 2), PLANK = mat([.40, .335, .36], [1., .84, .60], 4), HOLE = mat([.010, .006, .016], [.020, .010, .020]), DARK = mat([.018, .011, .034], [.040, .022, .050], 3), PETAL = mat([.42, .22, .12], [1., .66, .30]);

// a name over the door: cream letters on a dark board
const signs = {}, SIGN = name => signs[name] ??= (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 104; const x = c.getContext('2d'); x.font = '800 84px ui-rounded, "SF Pro Rounded", "Arial Rounded MT Bold", system-ui, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.letterSpacing = '6px'; x.fillStyle = '#fff'; x.fillText(name, 131, 57); const t = new THREE.CanvasTexture(c); t.anisotropy = 4;
  return new THREE.ShaderMaterial({ uniforms: { uT: { value: t }, uPx: PX }, vertexShader: `varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
    fragmentShader: `uniform sampler2D uT; uniform float uPx; varying vec2 vU; ${NOISE} void main(){ vec2 q = gl_FragCoord.xy / uPx; float g = h21(floor(q * 1.15)) * .6 + vn(q * .75) * .4 - .5; gl_FragColor = vec4(mix(vec3(.105, .045, .040), vec3(1., .80, .46), smoothstep(.35, .65, texture2D(uT, vU).r)) * (1. + g * .22), 1.); }` }); })();

// the storey number, painted on the rope: same light and winding as the post, a little worn
const NUMBER = n => { const c = document.createElement('canvas'); c.width = 256; c.height = 200; const x = c.getContext('2d'), font = s => x.font = `800 ${s}px ui-rounded, "SF Pro Rounded", "Arial Rounded MT Bold", system-ui, sans-serif`; font(150); font(Math.min(150, 150 * 196 / x.measureText(n).width)); x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = '#fff'; x.fillText(n, 128, 108); const t = new THREE.CanvasTexture(c); t.anisotropy = 8;
  return new THREE.ShaderMaterial({ uniforms: { uT: { value: t }, uPx: PX }, vertexShader: `varying vec2 vU; varying vec3 vO; void main(){ vU = uv; vec4 w = modelMatrix * vec4(position, 1.); vO = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `uniform sampler2D uT; uniform float uPx; varying vec2 vU; varying vec3 vO; ${NOISE} void main(){ vec2 q = gl_FragCoord.xy / uPx; float g = h21(floor(q * 1.15)) * .6 + vn(q * .75) * .4 - .5; if (texture2D(uT, vU).a < .5 + g * .35) discard; float s = fract(vO.y * 15. + vO.x * 1.6); gl_FragColor = vec4(vec3(.80, .52, .30) * (1. + g * .5) * (1. - .55 * smoothstep(.62, .92, s + g * .3)), 1.); }` }); };

// clear acrylic: faint in the middle, bright where it curves away
const CLEAR = new THREE.ShaderMaterial({ side: THREE.DoubleSide, transparent: true, premultipliedAlpha: true, depthWrite: false, uniforms: { uL: { value: L }, uPx: PX },
  vertexShader: `varying vec3 vN, vV; varying float vY; void main(){ vec4 p = modelViewMatrix * vec4(position, 1.); vN = normalMatrix * normal; vV = -p.xyz; vY = position.y; gl_Position = projectionMatrix * p; }`,
  fragmentShader: `uniform vec3 uL; uniform float uPx; varying vec3 vN, vV; varying float vY; ${NOISE}
    void main(){ vec3 n = normalize(vN) * (gl_FrontFacing ? 1. : -1.), V = normalize(vV); vec2 q = gl_FragCoord.xy / uPx; float g = h21(floor(q * 1.15)) * .6 + vn(q * .75) * .4 - .5, f = 1. - max(dot(n, V), 0.);
      float e = smoothstep(.55, 1., f + g * .22), s = smoothstep(.90, .96, dot(n, normalize(vec3(-.42, .10, .9))) + g * .03) * smoothstep(-.60, -.40, vY) * .55; if (!gl_FrontFacing) { e *= .45; s = 0.; }
      float a = .13 + e * .70 + s; gl_FragColor = vec4(mix(vec3(.30, .30, .56), mix(vec3(.62, .52, .72), vec3(1., .88, .66), clamp(s * 1.6 + smoothstep(.0, .8, n.y + .2) * .5, 0., 1.)), clamp(e * .8 + s * 1.6, 0., 1.)) * a, a); }` });
const rope = (r, h) => new THREE.CylinderGeometry(r, r, h, 36), dish = (R, d, t) => { const p = []; for (let i = 0; i <= 20; i++) { const a = i / 20 * Math.PI / 2; p.push(new THREE.Vector2(R * Math.sin(a), -d * Math.cos(a))); } if (t) for (let i = 20; i >= 0; i--) { const a = i / 20 * Math.PI / 2; p.push(new THREE.Vector2((R - t) * Math.sin(a), -(d - t) * Math.cos(a) + t * .2)); } return new THREE.LatheGeometry(p, 56); };
const sack = (R, d, t, k = 3) => { const p = [], at = (r, e) => { for (let i = 0; i <= 24; i++) { const a = i / 24 * Math.PI / 2; p.push(new THREE.Vector2(r * Math.sin(a) ** (2 / k), -e * Math.cos(a) ** (2 / k))); } }; at(R, d); const n = p.length; at(R - .05, d - t); p.push(...p.splice(n).reverse()); return new THREE.LatheGeometry(p, 56); };
const round = (rx, rz, h, r = .06) => { const p = [[0, -h], [rx - r, -h], [rx - r * .3, -h + r * .3], [rx, -h + r], [rx, -r], [rx - r * .3, -r * .3], [rx - r, 0], [0, 0]].map(q => new THREE.Vector2(...q)); return new THREE.LatheGeometry(p, 80).scale(1, 1, rz / rx); };
const walls = () => { const s = new THREE.Shape([[-.62, 0], [.62, 0], [.62, .82], [0, 1.38], [-.62, .82]].map(q => new THREE.Vector2(...q))); return new THREE.ExtrudeGeometry(s, { depth: .98, bevelEnabled: true, bevelSize: .02, bevelThickness: .02, bevelSegments: 2 }).translate(0, 0, -.49); };
const arch = () => { const s = new THREE.Shape(); s.moveTo(-.45, .01); s.lineTo(-.45, .52); s.absarc(0, .52, .45, Math.PI, 0, true); s.lineTo(.45, .01); return new THREE.ShapeGeometry(s, 24); };
const G = {
  deck: round(2.45, 1.7, .22), rug: round(2.18, 1.44, .03, .015), post: rope(.26, STOREY - .2), last: rope(.26, 4.05), collar: new THREE.CylinderGeometry(.33, .33, .11, 40), cap: round(.42, .42, .13), arm: new THREE.CylinderGeometry(.06, .06, 1, 14),
  bowl: dish(.82, .68), rim: new THREE.TorusGeometry(.82, .035, 12, 64).rotateX(Math.PI / 2), sling: sack(.80, .47, .27), hoop: new THREE.TorusGeometry(.81, .055, 12, 64).rotateX(Math.PI / 2), basket: new THREE.LatheGeometry([[0, -.24], [.46, -.24], [.68, -.15], [.80, .10], [.84, .18], [.78, .19], [.73, .10], [.60, -.08], [.4, -.12], [0, -.12]].map(p => new THREE.Vector2(...p)), 56), shelf: round(.86, .66, .12, .05),
  cube: new RoundedBoxGeometry(1.40, 1.16, 1.0, 4, .10), hole: new THREE.CircleGeometry(.47, 48), barrel: new THREE.CylinderGeometry(.56, .56, 1.0, 48, 1, true).rotateX(Math.PI / 2), ring: new THREE.TorusGeometry(.56, .055, 12, 56), back: new THREE.CircleGeometry(.55, 48), walls: walls(), roof: new RoundedBoxGeometry(1.08, .11, 1.24, 3, .05), arch: arch(), band: new THREE.CylinderGeometry(.268, .268, .42, 24, 1, true, -1, 2), board: new RoundedBoxGeometry(.62, .27, .05, 3, .024), face: new THREE.PlaneGeometry(.58, .236), trim: new THREE.TorusGeometry(.45, .035, 10, 40, Math.PI), bed: new THREE.TorusGeometry(.56, .17, 18, 56).rotateX(Math.PI / 2), pad: new THREE.CylinderGeometry(.52, .52, .10, 48), string: new THREE.CylinderGeometry(.011, .011, .7, 6), pom: new THREE.SphereGeometry(.12, 24, 16)
};
const put = (g, m, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.rotation.set(rx, ry, rz); return o; };
const X = new THREE.Vector3(0, 1, 0);
function arm(g, sx, y, gap) { const a = new THREE.Vector3(0, y, POST_Z), b = new THREE.Vector3(sx * PX_, y, PZ), d = b.clone().sub(a), n = d.length() - gap, o = new THREE.Mesh(G.arm, WOOD); d.normalize(); o.quaternion.setFromUnitVectors(X, d); o.scale.y = n; o.position.copy(a).addScaledVector(d, n / 2); g.add(o); }

// d = { top, mid, floor }, side = -1 or 1 mirrors it, top = nothing stands on this storey yet, no = its number (named cats have a sign instead). places = where a cat can lie
export function storey(d, side, top, no) {
  const g = new THREE.Group(), places = g.userData.places = {}, dx = side * .22; g.userData.dx = dx;
  g.add(put(G.deck, WOOD, dx, -.02, .05), put(G.rug, PLUSH, dx, 0, .05), put(top ? G.last : G.post, ROPE, 0, (top ? 4.05 : STOREY - .2) / 2, POST_Z), put(G.collar, WOOD, 0, .05, POST_Z)); if (top) g.add(put(G.cap, WOOD, 0, 4.17, POST_Z));
  if (no && !d.name) { const m = NUMBER(no); g.add(put(G.band, m, 0, 2.72, POST_Z)); g.userData.free = () => { m.uniforms.uT.value.dispose(); m.dispose(); }; }
  for (const [slot, s] of [['mid', -side], ['top', side]]) {
    const kind = d[slot], y = LEVEL[slot], p = new THREE.Group(); p.position.set(s * PX_, y, PZ); g.add(p); places[slot] = { x: s * PX_, y: y + SINK[kind], z: PZ, kind };
    if (kind === 'bowl') { const b = put(G.bowl, CLEAR); b.renderOrder = 5; p.add(b, put(G.rim, WOOD)); arm(g, s, y, .82); }
    if (kind === 'hammock') { p.add(put(G.sling, PLUSH), put(G.hoop, WOOD)); arm(g, s, y, .80); }
    if (kind === 'basket') { p.add(put(G.basket, WEAVE)); arm(g, s, y - .06, .70); }
    if (kind === 'shelf') { p.add(put(G.shelf, PLUSH)); arm(g, s, y - .10, .3); const w = new THREE.Group(); w.position.set(s * .52, -.12, .42); w.add(put(G.string, WOOD, 0, -.35), put(G.pom, PLUSH, 0, -.74)); p.add(w); (g.userData.toys ??= []).push(w); }
  }
  const f = new THREE.Group(); let fx = side * 1.32, fz = -.62; f.position.set(fx, .01, fz); g.add(f);
  // a den: the cat creeps in through the door, turns round out of sight and looks out. a = which way the door faces, door = distance from the middle, sit = how far behind the door it lies, y = floor inside
  const den = (a, door, shut, sit, y) => { const nx = Math.sin(a), nz = Math.cos(a), at = r => ({ x: fx + nx * r, z: fz + nz * r }), t = (.75 - fz) / nz; places.den = { ...at(door - sit), y, kind: 'den', a, nx, nz, shut: at(shut), before: at(t), deep: at(shut - 1.3) }; };
  if (d.floor === 'house') { f.add(put(G.cube, WEAVE, 0, .58), put(G.hole, HOLE, 0, .53, .506)); places.floor = { x: fx, y: 1.17, z: -.62, kind: 'roof' }; den(0, .51, .51, .15, .05); }
  if (d.floor === 'cabin') { f.add(put(G.walls, d.name ? PLANK : WEAVE), put(G.arch, HOLE, 0, 0, .516), put(G.trim, WOOD, 0, .52, .52)); for (const s of [-1, 1]) f.add(put(G.roof, PLUSH, s * .40, 1.13, 0, 0, 0, -s * .735)); if (d.name) f.add(put(G.board, WOOD, 0, 1.14, .66), put(G.face, SIGN(d.name), 0, 1.14, .687)); den(0, .52, .52, .15, .02); }
  if (d.floor === 'tunnel') { const a = -side * Math.PI / 9, t = new THREE.Group(); t.rotation.y = a; t.position.y = .55; t.add(put(G.barrel, PLUSH)); for (const s of [-1, 1]) t.add(put(G.ring, WOOD, 0, 0, s * .5)); t.add(put(G.back, HOLE, 0, 0, -.40)); f.add(t); fx = side * 1.2; fz = -.5; f.position.set(fx, .01, fz); den(a, .5, -.40, .42, .07); places.den.tube = { x: fx, y: .56, z: fz, r: .55 }; }
  if (d.floor === 'cushion') { f.add(put(G.bed, PLUSH, 0, .15), put(G.pad, WEAVE, 0, .06)); places.floor = { x: fx, y: .12, z: -.62, kind: 'bed' }; }
  return g;
}
export const spot = i => ({ side: i % 2 ? 1 : -1, y: .24 + i * STOREY });

function leafGeo() { const n = 12, v = [], f = []; for (let i = 0; i <= n; i++) { const t = i / n, w = .30 * Math.pow(Math.sin(Math.PI * Math.pow(t, .8)), .9), y = Math.sin(t * 2) * .16; v.push(t, y, -w, t, y - .05 * Math.sin(Math.PI * t), 0, t, y, w); if (i < n) for (const k of [0, 1]) { const a = i * 3 + k; f.push(a, a + 3, a + 1, a + 1, a + 3, a + 4); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setIndex(f); g.computeVertexNormals(); return g; }
const LEAF = leafGeo();
function sprig(points, leaves, size, flower) {
  const g = new THREE.Group(), c = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p))); g.add(new THREE.Mesh(new THREE.TubeGeometry(c, 40, .028, 8), DARK));
  for (let i = 0; i < leaves; i++) { const t = .22 + (flower ? .58 : .76) * i / (leaves - 1), l = put(LEAF, DARK, ...c.getPoint(t).toArray(), .9, 0, 0); l.rotation.order = 'ZYX'; l.rotation.z = i % 2 ? .35 : Math.PI - .35; l.scale.setScalar(size * (1.1 - .35 * t)); g.add(l); }
  if (flower) { const e = c.getPoint(1); for (let i = 0; i < 5; i++) { const l = put(LEAF, PETAL, e.x, e.y, e.z + .25, Math.PI / 2, 0, 0); l.rotation.order = 'ZYX'; l.rotation.z = i * 1.2566 + .3; l.scale.setScalar(.27); g.add(l); } } return g;
}
// lying snow: nearly white along the crest where the moon reaches, lilac in the hollows
const SNOW = () => new THREE.ShaderMaterial({ uniforms: { uPx: PX }, vertexShader: `varying vec3 vO; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vO = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: `uniform float uPx; varying vec3 vO; ${NOISE}
    void main(){ vec2 q = gl_FragCoord.xy / uPx; float g = h21(floor(q * 1.15)) * .6 + vn(q * .75) * .4 - .5, d = vn(vec2(vO.x * .55 + 7., vO.z * 1.1)) * .7 + vn(vec2(vO.x * 1.5, vO.z * 2.6 + 3.)) * .3, far = smoothstep(4.6, -.5, vO.z);
      vec3 o = mix(vec3(.40, .36, .58), vec3(.93, .87, .88), smoothstep(.15, .85, far * .75 + d * .5 + g * .22)); o += vec3(.16, .09, .0) * smoothstep(5., .5, abs(vO.x)) * far; gl_FragColor = vec4(min(o * (1. + g * .10), 1.), 1.); }` });
export function ground(snow) {
  const g = new THREE.Group(), white = snow && SNOW(), hill = put(new THREE.SphereGeometry(1, 96, 48), white || DARK); hill.scale.set(13, 2.2, 6); hill.position.y = -2.2; g.add(hill);
  if (snow) for (const [x, y, z, w, h] of [[-5.9, -.62, .2, 2.6, .62], [-3.6, -.34, -.6, 1.7, .42], [4.1, -.40, -.5, 2.1, .50], [7.3, -.85, .3, 2.4, .62]]) { const m = put(new THREE.SphereGeometry(1, 64, 32), white, x, y, z); m.scale.set(w, h, 1.5); g.add(m); }   // drifts
  const P = [[-4.2, 1, .85, 1], [-3.25, 1.3, .5, 0], [3.4, 1.2, .75, 1], [4.65, 1.0, .9, 0], [-5.55, 1.2, 1.2, 0], [6.1, 1.0, 1.25, 1], [-7.15, 1, 1.45, 1], [7.75, 1, 1.4, 0]];
  P.forEach(([x, z, h, f], i) => { const b = i % 2 ? .25 : -.2, s = sprig([[0, 0, 0], [b * .4, h * .8, 0], [b, h * 1.7, .1]], f ? 5 : 7, .55 * h + .12, f); s.position.set(x, -.12 - x * x * .012, z); g.add(s); }); return g;
}
// branches reaching in from the sides, now and then
export function branch(i) { const s = i % 2 ? 1 : -1, g = sprig([[s * 1.9, .7, 0], [s * .8, .35, .1], [0, 0, .1], [-s * .7, -.45, .1]], 8, .62); g.userData.side = s; return g; }

export function sky() {
  return new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { t: { value: null }, uAsp: { value: 1 }, uPx: PX, uAlt: { value: 0 }, uY: { value: 0 }, uT: { value: 0 }, uSnow: { value: 0 }, uNear: { value: 1 } }, vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`,
    fragmentShader: `uniform sampler2D t; uniform float uAsp, uPx, uAlt, uY, uT, uSnow, uNear; varying vec2 vUv; ${NOISE}
      // one sheet of falling snow. n = flakes per screen height, v = fall speed, k = how much it moves with the tower, r = flake size
      float flakes(vec2 p, float n, float v, float k, float r, float id, float g){ vec2 u = vec2(p.x + id * 3.7, p.y + uY * k + uT * v) * n; u.x += sin(uT * .22 + id * 2. + p.y * 2.) * .35; vec2 s = floor(u), f = fract(u) - .5; float a = h21(s + id * 17.), b = h21(s + id * 17. + 41.);
        vec2 o = vec2((a - .5) * .5 + sin(uT * (.5 + b) + a * 6.3) * .12, (b - .5) * .6); return step(.71, h21(s + id * 17. + 83.)) * (1. - smoothstep(r * .7, r, length(f - o) + g * r * .35)) * (.55 + .45 * a); }
      vec3 back(vec2 uv, vec2 q){ vec2 p = (uv - .5) * vec2(uAsp, 1.); float g = h21(floor(q * 1.1)) - .5, r = .36 * min(1., uAsp * 1.15);
        vec3 lo = mix(vec3(.130, .070, .130), vec3(.050, .040, .110), uAlt), hi = mix(vec3(.050, .052, .130), vec3(.016, .020, .066), uAlt), o = mix(lo, hi, smoothstep(0., .95, uv.y + g * .25)); float d = length(p - vec2(0., mix(.02, .10, uAlt))) - r;
        o += vec3(.34, .17, .04) * exp(-max(d, 0.) * 13.) * (.6 + g * .5); vec3 moon = mix(vec3(1., .60, .20), vec3(1., .78, .40), smoothstep(-.35, .05, -d - .1 + g * .3)); o = mix(moon, o, smoothstep(-.002, .003, d));
        vec2 u = vec2(p.x, p.y + uY) * 9., s = floor(u), f = fract(u) - .5; float h = h21(s + 3.), z = mix(.86, .66, uAlt); if (h > z && d > .03) o = mix(o, vec3(1., .72, .32), (1. - smoothstep(.016, .032, length(f - (vec2(h21(s + 1.), h21(s + 8.)) - .5) * .6))) * (.4 + .6 * h21(s + 5.))); return o; }
      void main(){ vec2 q = gl_FragCoord.xy / uPx; vec4 s = texture2D(t, vUv); float g = h21(floor(q * 1.25)) * .6 + vn(q * .6) * .4 - .5; vec3 sky = back(vUv, q);
        if (uSnow > 0.) { vec2 p = (vUv - .5) * vec2(uAsp, 1.); float far = max(flakes(p, 19., .045, 1., .085, 1., g) * .55, flakes(p, 13., .065, 1.8, .085, 2., g) * .8); sky = mix(sky, vec3(1., .93, .84), far * uSnow); }
        vec3 c = s.rgb + sky * (1. - s.a);
        if (uSnow > 0.) { vec2 p = (vUv - .5) * vec2(uAsp, 1.); float near = max(flakes(p, 8.5, .095, 3.6, .075, 3., g) * .9, flakes(p, 5., .14, 5., .062, 4., g)); c = mix(c, vec3(1., .93, .84), near * uSnow * uNear); } gl_FragColor = vec4(max(c * (1. + g * .34) + g * .012, 0.), 1.);\n#include <colorspace_fragment>\n}` });
}
