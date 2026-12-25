// Hand-made looks for the same Leo. Brush marks are small planes fixed to the skin, so they move with the cat.
import * as THREE from 'three';
import { furMaterial } from './leo.js';

export const NOISE = `
  float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
  float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h21(i), h21(i + vec2(1,0)), f.x), mix(h21(i + vec2(0,1)), h21(i + vec2(1,1)), f.x), f.y); }`;

// how each look turns coat colour + light into paint. lit 0..1, rim 0..1, r = random per mark
const TONE = {
  gouache: `vec3 tone(vec3 c, float lit, float rim, float r){
    float white = smoothstep(.45, .75, c.b / max(c.r, .01)), dark = 1. - smoothstep(.24, .31, c.g / max(c.r, .01));
    vec3 base = mix(vec3(.93, .47, .17), vec3(.72, .225, .040), dark); base = mix(base, vec3(.96, .86, .74), white); base = mix(base, vec3(.86, .43, .38), smoothstep(.20, .32, c.b / max(c.r, .01)) * (1. - white));
    float t = lit + (r - .5) * .26; t = mix(t, floor(t * 4. + .5) / 4., .8);
    vec3 sh = mix(base * vec3(.62, .44, .42) + vec3(.03, .01, .05), vec3(.55, .45, .56), white * .85), hi = mix(base, vec3(1., .76, .50), .50 * (1. - dark) );
    vec3 o = mix(sh, base, smoothstep(.25, .58, t)); o = mix(o, hi, smoothstep(.66, .95, t));
    float k = fract(r * 7.3); o = mix(o, vec3(.93, .40, .05), step(.88, k) * (1. - white) * .55); o = mix(o, vec3(.60, .42, .56), step(k, .09) * (1. - lit) * .7); return o * (.93 + .14 * fract(r * 13.7)); }`,
  pastel: `vec3 tone(vec3 c, float lit, float rim, float r){
    float white = smoothstep(.45, .75, c.b / max(c.r, .01)), dark = 1. - smoothstep(.24, .31, c.g / max(c.r, .01));
    vec3 b = mix(vec3(1., .62, .31), vec3(.90, .33, .13), dark); b = mix(b, vec3(1., .93, .86), white); b = mix(b, vec3(1., .56, .52), smoothstep(.20, .32, c.b / max(c.r, .01)) * (1. - white));
    vec3 sh = b * vec3(.88, .72, .80) + vec3(.02, .02, .05); vec3 o = mix(sh, b, smoothstep(.15, .70, lit + (r - .5) * .12));
    o = mix(o, vec3(1., .90, .78), smoothstep(.55, 1., rim) * .55); return o * (.97 + .06 * fract(r * 9.1)); }`
};

const SKIN = `
  uniform vec3 uL; varying vec3 vC;
  mat4 skinM(){ return bindMatrixInverse * (getBoneMatrix(skinIndex.x) * skinWeight.x + getBoneMatrix(skinIndex.y) * skinWeight.y + getBoneMatrix(skinIndex.z) * skinWeight.z + getBoneMatrix(skinIndex.w) * skinWeight.w) * bindMatrix; }
  float light(vec3 n, float ao){ vec3 l = normalize(mat3(viewMatrix) * uL); return clamp((dot(n, l) * .5 + .5) * mix(.45, 1.06, ao), 0., 1.); }`;

function rng(seed) { let s = seed; return () => (s = (s * 16807) % 2147483647) / 2147483647; }

// Sample marks on the coat. Dark stripes get their own marks, laid along the stripe.
function marks(leo, layers, seed = 11) {
  const g = leo.coat.geometry, A = n => g.attributes[n], ix = g.index.array, rnd = rng(seed), img = leo.map.image, cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
  const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0); const px = cx.getImageData(0, 0, cv.width, cv.height).data;
  const v = (n, i, k) => A(n).getComponent(i, k), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), cum = []; let area = 0;
  for (let t = 0; t < ix.length; t += 3) { a.fromBufferAttribute(A('position'), ix[t]); b.fromBufferAttribute(A('position'), ix[t + 1]).sub(a); c.fromBufferAttribute(A('position'), ix[t + 2]).sub(a); area += b.cross(c).length(); cum.push(area); }
  const col = new THREE.Color(), out = []; let darks = [];
  for (const L of [...layers].sort((p, q) => !!q.dark - !!p.dark)) {
    const got = [];
    for (let k = 0; k < L.n; k++) {
      const r = rnd() * area; let lo = 0, hi = cum.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; cum[m] < r ? lo = m + 1 : hi = m; }
      let u = rnd(), w = rnd(); if (u + w > 1) { u = 1 - u; w = 1 - w; } const T = [ix[lo * 3], ix[lo * 3 + 1], ix[lo * 3 + 2]], B = [1 - u - w, u, w], mix3 = n => [0, 1, 2].map(j => T.reduce((s, i, q) => s + v(n, i, j) * B[q], 0));
      const uu = T.reduce((s, i, q) => s + v('uv', i, 0) * B[q], 0), vv = T.reduce((s, i, q) => s + v('uv', i, 1) * B[q], 0), o = (Math.min(cv.height - 1, vv * cv.height | 0) * cv.width + Math.min(cv.width - 1, uu * cv.width | 0)) * 4, R = px[o], G = px[o + 1], Bl = px[o + 2];
      const dark = R < 224 && G < 128 && Bl < 90; if (dark !== !!L.dark) continue;
      const p = mix3('position'), o0 = mix3('_rest'), eye = Math.min(...leo.bald.map(e => Math.hypot(e.x - o0[0], e.y - o0[1], (e.z - o0[2]) * .5)));
      if (eye < .040 + L.w * .5 + L.l * .28) continue;
      const near = B.indexOf(Math.max(...B)), size = (.75 + .5 * rnd()) * (o0[1] > 1.62 || o0[2] < -.88 ? .55 : o0[2] > .2 && o0[1] > .9 ? L.face ?? .7 : 1);
      col.setRGB(R / 255, G / 255, Bl / 255, THREE.SRGBColorSpace);
      got.push({ p, n: mix3('normal'), d: mix3('_flow'), ao: mix3('_lenao')[1], c: [col.r, col.g, col.b], w: L.w * size, l: L.l * size, r: rnd(), z: L.z + (rnd() - .5) * .008, s: T[near] });
    }
    if (L.dark) { for (const m of got) {                           // lay the mark along the stripe: with the fur or across it, whichever the stripe follows
      const n = m.n, d = m.d, x = [n[1] * d[2] - n[2] * d[1], n[2] * d[0] - n[0] * d[2], n[0] * d[1] - n[1] * d[0]]; let A2 = 0, B2 = 0;
      for (const q of got) { const e = [q.p[0] - m.p[0], q.p[1] - m.p[1], q.p[2] - m.p[2]]; if (e[0] * e[0] + e[1] * e[1] + e[2] * e[2] > .0064) continue; A2 += (e[0] * d[0] + e[1] * d[1] + e[2] * d[2]) ** 2; B2 += (e[0] * x[0] + e[1] * x[1] + e[2] * x[2]) ** 2; }
      if (B2 > A2) m.d = x;
    } darks = got; }
    else for (const m of got) {                                    // other marks stay out of the stripes
      let e = 1; for (const q of darks) { const t = (q.p[0] - m.p[0]) ** 2 + (q.p[1] - m.p[1]) ** 2 + (q.p[2] - m.p[2]) ** 2; if (t < e) e = t; } e = Math.sqrt(e);
      if (e < m.l * .6) { m.l = Math.max(e * 1.7, .028); m.w = Math.min(m.w, e * 1.3 + .010); }
    }
    out.push(...got);
  }
  const q = new THREE.InstancedBufferGeometry(), I = (name, k, f) => q.setAttribute(name, new THREE.InstancedBufferAttribute(Float32Array.from(out.flatMap(f)), k));
  q.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); q.setIndex([0, 1, 2, 0, 2, 3]);
  I('iP', 3, m => m.p); I('iN', 3, m => m.n); I('iD', 3, m => m.d); I('iC', 4, m => [...m.c, m.ao]); I('iS', 4, m => [m.w, m.l, m.r, m.z]);
  I('skinIndex', 4, m => [0, 1, 2, 3].map(k => v('skinIndex', m.s, k))); I('skinWeight', 4, m => [0, 1, 2, 3].map(k => v('skinWeight', m.s, k))); q.instanceCount = out.length; return q;
}

const MARK_FRAG = {
  gouache: `float k = floor((vU.x + 1.) * 5.), e = h21(vec2(k, vR * 91.)), e2 = h21(vec2(k + 7., vR * 57.));
    float along = 1. - max(vU.y / (1. - e * .34), -vU.y / (1. - e2 * .18)), side = 1. - abs(vU.x) - .10 * vn(vec2(vU.y * 3., vR * 40.));
    float a = min(along * 2.2, side * 1.6); float fw = fwidth(a) + 1e-4; a = clamp(a / fw + .5, 0., 1.); if (a < .02) discard;
    float br = vn(vec2(vU.x * 9. + vR * 50., vU.y * 1.6 + vR * 9.)); vec3 c = vC * (.90 + .20 * br); gl_FragColor = vec4(c, a);`,
  pastel: `vec2 g = gl_FragCoord.xy / uPx; float tooth = vn(g * vec2(.62, .40)) * .6 + vn(g * vec2(1.3, .9) + 9.) * .4;
    float press = (1. - vU.x * vU.x) * (1. - pow(abs(vU.y), 3.)) * 1.25; float a = smoothstep(-.05, .10, press - tooth * 1.05); if (a < .05) discard; gl_FragColor = vec4(vC, a);`
};

export function paintLook(cat, leo, name, L, layers) {
  const U = { uL: { value: L }, uPx: { value: 1 } }, sk = `#include <common>\n#include <skinning_pars_vertex>\n${SKIN}\n${NOISE}\n${TONE[name]}`;
  const under = new THREE.ShaderMaterial({ uniforms: { ...U, map: { value: leo.map } },
    vertexShader: `${sk} attribute vec3 _lenao; varying vec2 vUv; varying float vLit; varying float vRim;
      void main(){ mat4 M = skinM(); vec3 n = normalize(normalMatrix * mat3(M) * normal); vec4 p = modelViewMatrix * M * vec4(position - normal * .003, 1.); vUv = uv; vLit = light(n, _lenao.y); vRim = 1. - max(0., dot(n, normalize(-p.xyz))); gl_Position = projectionMatrix * p; }`,
    fragmentShader: `uniform sampler2D map; varying vec2 vUv; varying float vLit; varying float vRim; ${NOISE} ${TONE[name]} void main(){ gl_FragColor = vec4(tone(texture2D(map, vUv).rgb, vLit, vRim * .8, .5), 1.); }` });
  cat.coat.material = under; cat.fur.visible = false;
  const m = new THREE.ShaderMaterial({ uniforms: U, side: THREE.DoubleSide, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendEquationAlpha: THREE.MaxEquation, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor,
    vertexShader: `${sk} attribute vec3 iP, iN, iD; attribute vec4 iC, iS; varying vec2 vU; varying float vR;
      void main(){ mat4 M = skinM(); vec4 p = modelViewMatrix * M * vec4(iP, 1.); mat3 R = mat3(modelViewMatrix) * mat3(M); vec3 n = normalize(R * iN), d = normalize(R * iD), V = normalize(-p.xyz);
        d = normalize(d - V * dot(d, V) * .55); vec3 b = normalize(cross(d, V)); float f = dot(n, V); vU = position.xy; vR = iS.z;
        float a = (iS.z - .5) * .42, k = mix(.5, 1., smoothstep(0., .45, f)); vec3 d2 = d * cos(a) + b * sin(a); b = b * cos(a) - d * sin(a);
        p.xyz += (d2 * position.y * iS.y + b * position.x * iS.x) * .5 * k + V * iS.w; vC = tone(iC.rgb, light(n, iC.a), 1. - max(f, 0.), iS.z);
        gl_Position = f < -.05 ? vec4(2., 2., 2., 1.) : projectionMatrix * p; }`,
    fragmentShader: `uniform float uPx; varying vec2 vU; varying float vR; varying vec3 vC; ${NOISE} void main(){ ${MARK_FRAG[name]} }` });
  const s = new THREE.SkinnedMesh(marks(leo, layers), m); s.bind(cat.coat.skeleton, cat.coat.bindMatrix); s.frustumCulled = false; s.renderOrder = 1; cat.coat.parent.add(s); return U;
}

// Eyes printed into the coat with the same grain. p: x outward, y up, 1 = half the eye width; g: grain, -.5 to .5
export const LEO_EYE = 6;                                         // chosen for Leo
export const VISITOR_EYES = { 6: '큰 동공 (레오)', 1: '둥근 동공', 3: '반쯤 감은 눈', 5: '까만 콩', 8: '곁눈질' };   // choices for visitors' own cats
// [iris, shade, glow], linear colour. 'odd' = one blue, one gold
export const EYE_COLORS = {
  gold: [[.80, .36, .045], [.30, .075, .018], [1., .66, .25]],
  copper: [[.66, .150, .022], [.22, .036, .012], [.98, .40, .12]],
  green: [[.36, .50, .060], [.080, .130, .025], [.76, .88, .32]],
  blue: [[.12, .38, .68], [.022, .075, .200], [.50, .80, .98]]
};
const EYE = `
  float lids(vec2 p, float up, float dn){ float k = pow(max(0., 1. - p.x * p.x), .8); return abs(p.x) > 1. ? -1. : min(up * k - p.y, p.y + dn * k); }
  float grit(float d, float g){ return smoothstep(-.05, .05, d + g * .15); }
  vec4 eye(vec2 p, float g, int k, vec3 A, vec3 D, vec3 M){
    vec3 P = vec3(.022, .009, .022); vec4 o = vec4(0.);
    vec3 am = mix(D, A, smoothstep(.55, -.10, p.y + g * .7));
    if (k == 1) { o = vec4(am, grit(lids(p, .56, .44), g)); o.rgb = mix(o.rgb, P, grit(.40 - length(p - vec2(-.04, .05)), g)); }
    if (k == 2) { o = vec4(mix(A, M, smoothstep(-.5, .3, -p.y + g)), grit(lids(p, .40, .34), g)); }
    if (k == 3) { o = vec4(am, grit(min(lids(p, .6, .50), .10 - p.x * .24 - p.y), g)); o.rgb = mix(o.rgb, P, grit(.36 - length(p - vec2(-.04, -.02)), g)); }
    if (k == 4) { float w = .105 * (1. - pow(abs(p.x), 3.)); o = vec4(mix(A, M, .5), abs(p.x) > 1. ? 0. : grit(w - abs(p.y + .34 * (1. - p.x * p.x) - .12), g * .5)); }
    if (k == 5) { float d = .52 - length(p * vec2(1.12, 1.)); o = vec4(P, grit(d, g)); o.rgb = mix(o.rgb, A, grit(min(d, length(p * vec2(1.05, 1.) - vec2(-.02, .13)) - .50), g)); }
    if (k == 6) { o = vec4(mix(D, mix(A, M, .25), smoothstep(.2, -.35, p.y + g * .6)), grit(lids(p, .66, .56), g)); o.rgb = mix(o.rgb, P, grit(.56 - length(p - vec2(-.05, .14)), g)); o.rgb = mix(o.rgb, M, grit(.10 - length(p - vec2(-.22, .30)), g * .5) * .8); }
    if (k == 7) { o = vec4(am, grit(.50 - length(p), g)); o.rgb = mix(o.rgb, P, grit(.27 - length(p - vec2(-.05, .02)), g)); }
    if (k == 8) { o = vec4(am, grit(min(lids(p, .46, .40), .24 - p.x * .22 - p.y), g)); o.rgb = mix(o.rgb, P, grit(.33 - length(p - vec2(-.36, -.02)), g)); }
    return o; }`;

// [shade, lit, stripe in shade, stripe lit, and if not the usual: belly in shade, belly lit], linear colour
export const COATS = {
  cheese: [[.105, .026, .022], [.72, .185, .020], [.066, .015, .016], [.42, .080, .010]],
  mackerel: [[.062, .027, .023], [.120, .050, .040], [.006, .004, .006], [.012, .008, .010], [.170, .095, .075], [.70, .40, .25]],
  black: [[.013, .009, .022], [.085, .045, .062], [.008, .006, .016], [.045, .024, .038]],
  grey: [[.066, .055, .066], [.32, .265, .265], [.024, .018, .030], [.100, .078, .086]],
  white: [[.46, .37, .40], [1., .82, .60], [.33, .25, .29], [.78, .58, .42]]
};
const BELLY = [[.150, .070, .075], [.74, .36, .19]], paints = c => COATS[c].length > 4 ? COATS[c] : [...COATS[c], ...BELLY];
export const PATTERNS = ['tabby', 'solid', 'tuxedo', 'calico'];
export function setCat(U, { coat, pattern, eye, eyeColor, fluff }) {
  if (fluff !== undefined) U.uFluff.value = fluff;
  if (eyeColor) [eyeColor === 'odd' ? 'blue' : eyeColor, eyeColor === 'odd' ? 'gold' : eyeColor].forEach((n, i) => EYE_COLORS[n].forEach((c, j) => U['uE' + i + j].value.set(...c)));
  if (coat) paints(coat).forEach((c, i) => U['uC' + i].value.set(...c)); if (pattern) U.uPat.value = PATTERNS.indexOf(pattern); if (eye) U.uEye.value = eye; }

export function grainLook(cat, leo, L, eye = LEO_EYE) {
  const U = { uL: { value: L }, uPx: { value: 1 }, uEye: { value: eye }, uPat: { value: 0 }, uFluff: { value: 0 }, ...Object.fromEntries([0, 1].flatMap(i => EYE_COLORS.gold.map((c, j) => ['uE' + i + j, { value: new THREE.Vector3(...c) }]))), ...Object.fromEntries(paints('cheese').map((c, i) => ['uC' + i, { value: new THREE.Vector3(...c) }])) }, look = { key: '-grain', uniforms: U, pars: `uniform vec3 uL; uniform float uPx; uniform int uEye, uPat; uniform vec3 uC0, uC1, uC2, uC3, uC4, uC5, uE00, uE01, uE02, uE10, uE11, uE12; ${NOISE} ${EYE}`, glsl: `
    { vec3 c = texture2D(map, vMapUv).rgb, V = normalize(vViewPosition), l = normalize(mat3(viewMatrix) * uL); float f = max(dot(normal, V), 0.);
      vec2 q = gl_FragCoord.xy / uPx; float g = h21(floor(q * 1.15)) * .6 + vn(q * .75) * .4 - .5;
      float white = smoothstep(.45, .75, c.b / max(c.r, .01)), dark = 1. - smoothstep(.24, .31, c.g / max(c.r, .01));
      if (uPat > 0) dark = 0.; if (uPat == 1) white = 0.;
      if (uPat == 3) { float a = vn(vRest.xy * 2.6 + vRest.z * 2.1 + 3.) + g * .10, b = vn(vRest.zy * 3.1 + vRest.x * 1.7 + 11.) + g * .10; white = max(white, smoothstep(.54, .60, a)); dark = smoothstep(.55, .61, b) * (1. - white); }
      vec3 night = mix(mix(uC0, uC2, dark), max(uC0, uC4), white), ember = mix(mix(uC1, uC3, dark), max(uC1, uC5), white);
      float t = dot(normal, l) * .5 + .5 + g * .55; vec3 o = mix(night, ember, smoothstep(.42, .98, t) * mix(.5, 1., vAO));
      float e = 1. - f + g * .42; float rim = smoothstep(.60, .92, e) * smoothstep(-.55, .25, normal.y + .25); o = mix(o, vec3(1., .56, .17), rim); o = mix(o, vec3(1., .84, .50), smoothstep(.86, 1.05, e) * rim);
      outgoingLight = o * mix(.8, 1.05, vH);
      if (uEye > 0 && vRest.z > .2) { vec3 r = vec3(abs(vRest.x), vRest.yz) - vec3(.205, 1.212, .49); vec2 e = vec2(r.x * .92 - r.z * .39, r.y) / .118; e = mat2(.985, -.174, .174, .985) * e;
        bool lf = vRest.x > 0.; vec4 y = eye(e, g, uEye, lf ? uE00 : uE10, lf ? uE01 : uE11, lf ? uE02 : uE12); if (y.a > .02) { if (vH > 0. && y.a > .5) discard; outgoingLight = mix(outgoingLight, y.rgb * (1. + g * .30), y.a); } } }` };
  cat.coat.material = furMaterial(leo.map, leo.strands, false, look); cat.fur.material = furMaterial(leo.map, leo.strands, true, look); return U;
}

// eyes, nose, whiskers and ear tufts in flat paint
export function faceLook(cat, cols) {
  cat.object.traverse(o => { if (!o.isSkinnedMesh || !cols[o.material.name]) return; const n = o.material.name, m = n === 'bean' ? o.material.clone() : new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }); m.color.set(cols[n]); m.name = n;
    m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>\n mvPosition.xyz += normalize(-mvPosition.xyz) * .032; gl_Position = projectionMatrix * mvPosition;`); }; m.customProgramCacheKey = () => 'face' + n; o.material = m; o.renderOrder = 2; });
}

// paper, backdrop and grain behind and over each picture
export const PAPER = {
  fur: `vec3 back(vec2 uv, vec2 q){ return vec3(1., .896, .672); } vec3 over(vec3 c, vec2 uv, vec2 q, float a){ return c; }`,
  gouache: `vec3 back(vec2 uv, vec2 q){ return vec3(.985, .975, .955); }
    vec3 over(vec3 c, vec2 uv, vec2 q, float a){ float t = vn(q * .55) * .5 + vn(q * 1.2 + 5.) * .5; return c * (.955 + .09 * t); }`,
  grain: `vec3 back(vec2 uv, vec2 q){ vec2 p = (uv - .5) * vec2(uAsp, 1.); float g = h21(floor(q * 1.1)) - .5;
      vec3 sky = mix(vec3(.090, .060, .130), vec3(.042, .048, .125), smoothstep(.0, .9, uv.y + g * .25)); float d = length(p - vec2(.0, .12)) - .36 * min(1., uAsp * 1.05);
      sky += vec3(.34, .17, .04) * exp(-max(d, 0.) * 15.) * (.6 + g * .5); vec3 moon = mix(vec3(1., .60, .20), vec3(1., .78, .40), smoothstep(-.35, .05, -d - .1 + g * .3));
      vec3 o = mix(moon, sky, smoothstep(-.002, .003, d)); vec2 s = floor(uv * vec2(uAsp, 1.) * 9.), f = fract(uv * vec2(uAsp, 1.) * 9.) - .5; float h = h21(s + 3.);
      if (h > .80 && d > .04) o = mix(o, vec3(1., .72, .32), 1. - smoothstep(.02, .035, length(f - (vec2(h21(s + 1.), h21(s + 8.)) - .5) * .6))); return o; }
    vec3 over(vec3 c, vec2 uv, vec2 q, float a){ float g = h21(floor(q * 1.25)) * .6 + vn(q * .6) * .4 - .5; return max(c * (1. + g * .34) + g * .012, 0.); }`,
  pastel: `float tooth(vec2 q){ return vn(q * vec2(.62, .40)) * .6 + vn(q * vec2(1.3, .9) + 9.) * .4; }
    vec3 back(vec2 uv, vec2 q){ vec2 p = (uv - .5) * vec2(uAsp, 1.); float s = vn(q * vec2(.05, .10)), b = vn(p * 3.5 + 4.) * .6 + vn(p * 9.) * .4;
      vec3 paper = vec3(.96, .90, .82), mint = vec3(.62, .84, .74), pink = vec3(.97, .70, .70), o = paper; float k = 1. - smoothstep(.22, .50, length(p * vec2(.9, 1.1) - vec2(.0, .02)) + (b - .5) * .20 + (s - .5) * .06);
      o = mix(o, mix(mint, vec3(.70, .82, .94), smoothstep(-.1, .4, p.y)), k * .85); o = mix(o, pink, (1. - smoothstep(.05, .22, length((p - vec2(.24, .20)) * vec2(1., 1.3)) + (b - .5) * .14)) * .55); return o; }
    vec3 over(vec3 c, vec2 uv, vec2 q, float a){ float t = tooth(q); c = mix(c, vec3(1., .95, .88), smoothstep(.52, .84, t) * .30 * smoothstep(.02, .20, c.r)); return c * (.95 + .08 * vn(q * .02)); }`
};
export function paperPass(name) {
  return new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { t: { value: null }, uAsp: { value: 1 }, uPx: { value: 1 }, uOrg: { value: new THREE.Vector2() } }, vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`,
    fragmentShader: `uniform sampler2D t; uniform float uAsp, uPx; uniform vec2 uOrg; varying vec2 vUv; ${NOISE} ${PAPER[name]}
      void main(){ vec2 q = (gl_FragCoord.xy - uOrg) / uPx; vec4 s = texture2D(t, vUv); vec3 c = s.rgb + back(vUv, q) * (1. - s.a); gl_FragColor = vec4(over(c, vUv, q, s.a), 1.);\n#include <colorspace_fragment>\n}` });
}
