// Leo for the browser: one skinned mesh, fur drawn as thin layers over it.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';

const EYES = [new THREE.Vector3(-.1813, 1.195, .4973), new THREE.Vector3(.1813, 1.195, .4973), new THREE.Vector3(0, 1.1144, .5369)];
const UV_SCALE = 3.53;                       // world units across the whole texture
const STRANDS = 64, TILE = 512, PITCH = .0090; // strands per tile side, tile pixels, distance between strands

// Every strand is a small cone: red = its height here, green = its own brightness.
function strandTile() {
  let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const p = []; for (let i = 0; i < STRANDS * STRANDS; i++) p.push([(i % STRANDS) + rnd(), Math.floor(i / STRANDS) + rnd(), .55 + .45 * rnd(), rnd()]);
  const d = new Uint8Array(TILE * TILE * 4), k = STRANDS / TILE;
  for (let y = 0; y < TILE; y++) for (let x = 0; x < TILE; x++) {
    const u = (x + .5) * k, v = (y + .5) * k, cx = Math.floor(u), cy = Math.floor(v); let best = 0, tone = 0;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
      const gx = (cx + i + STRANDS) % STRANDS, gy = (cy + j + STRANDS) % STRANDS, q = p[gy * STRANDS + gx];
      const dx = q[0] - gx + cx + i - u, dy = q[1] - gy + cy + j - v, h = q[2] * (1 - Math.hypot(dx, dy) / .78);
      if (h > best) { best = h; tone = q[3]; }
    }
    const o = (y * TILE + x) * 4; d[o] = Math.min(1, best * 1.12) * 255; d[o + 1] = tone * 255; d[o + 3] = 255;
  }
  const t = new THREE.DataTexture(d, TILE, TILE); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

export function furMaterial(map, strands, shell, look = null) {   // look = { key, uniforms, glsl }: glsl sets outgoingLight itself
  const m = new THREE.MeshStandardMaterial({ map, roughness: 1, metalness: 0 });
  m.onBeforeCompile = s => {
    s.uniforms.uStrand = { value: strands }; s.uniforms.uBald = { value: EYES }; s.uniforms.uFluff = look?.uniforms.uFluff ?? { value: 0 }; if (look) Object.assign(s.uniforms, look.uniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
        uniform float uFluff; varying float vFluff; attribute vec3 _flow; attribute vec3 _lenao; attribute vec3 _rest; ${shell ? 'attribute float aShell;' : ''}
        varying float vH; varying float vAO; varying vec3 vRest; varying vec2 vFur;`)
      .replace('#include <morphnormal_vertex>', `#include <morphnormal_vertex>
        vec3 nRest = normalize(objectNormal), fRest = _flow - nRest * dot(_flow, nRest); fRest /= length(fRest) + 1e-3;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vH = ${shell ? 'aShell' : '0.'}; vAO = _lenao.y; vRest = _rest; vFur = uv * ${(UV_SCALE / (PITCH * STRANDS)).toFixed(4)};
        float along = fract(_lenao.z + 1e-3) / .49; vFluff = uFluff * smoothstep(.06, .42, along) * (1. - .45 * smoothstep(.86, 1., along));   // a plume: slim at the root, full towards the tip
        vec3 comb = normalize(nRest * (.62 + .25 * vFluff) + fRest * .70); transformed += nRest * vFluff * .050;
        transformed += (comb * vH + (fRest * .35 - nRest * .25) * vH * vH) * _lenao.x * (1.45 + 3.4 * vFluff);`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform sampler2D uStrand; varying float vFluff; uniform vec3 uBald[3]; varying float vH; varying float vAO; varying vec3 vRest; varying vec2 vFur; ${look?.pars ?? ''}`)
      .replace('#include <opaque_fragment>', `${look?.glsl ?? ''}
        #include <opaque_fragment>`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        vec4 st = mix(texture2D(uStrand, vFur), texture2D(uStrand, vFur * .42), smoothstep(.15, .5, vFluff));
        ${shell ? `if (st.r < vH) discard;
        for (int i = 0; i < 3; i++) if (distance(vRest * vec3(1., 1., .6), uBald[i] * vec3(1., 1., .6)) < (i == 2 ? .043 : .045)) discard;` : ''}
        diffuseColor.rgb = mix(vec3(dot(diffuseColor.rgb, vec3(.3, .59, .11))), diffuseColor.rgb, 1.06) * vec3(.87, .82, .74);
        diffuseColor.rgb *= mix(.66, 1.16, smoothstep(0., .8, ${shell ? 'vH' : 'st.r * .5'})) * (.84 + .32 * st.g);`)
      .replace('#include <aomap_fragment>', `float ao = mix(vAO, 1., .2);
        reflectedLight.indirectDiffuse *= ao; reflectedLight.directDiffuse *= mix(1., ao, .4);`);
  };
  m.customProgramCacheKey = () => (shell ? 'leo-shell' : 'leo-skin') + (look?.key ?? ''); return m;
}

// leo-poses.bin: three builds, each standing, sitting, as a loaf and curled up. Resting poses become morph targets of their build.
export const BUILDS = ['mid', 'slim', 'fat'], RESTS = ['sit', 'loaf', 'roll'];
function readPoses(buf, geo) {
  const [n, kinds, names] = new Uint32Array(buf, 0, 4), id = geo.attributes._lenao, N = id.count, out = {}; let o = 16; const pad = (4 - n * 3 % 4) % 4;
  for (let k = 0; k < kinds; k++) {
    const q = geo.clone(); let P0, N0; q.morphAttributes = { position: [], normal: [] }; q.morphTargetsRelative = true;
    for (let m = 0; m < names; m++) {
      const p = new Int16Array(buf, o, n * 3); o += n * 6; const r = new Int8Array(buf, o, n * 3); o += n * 3 + pad; const P = new Float32Array(N * 3), R = new Float32Array(N * 3);
      for (let i = 0; i < N; i++) { const v = Math.floor(id.getZ(i) + 1e-3); for (let c = 0; c < 3; c++) { P[i * 3 + c] = p[v * 3 + c] / 32767 * 4 - (m ? P0[i * 3 + c] : 0); R[i * 3 + c] = r[v * 3 + c] / 127 - (m ? N0[i * 3 + c] : 0); } }
      if (!m) { P0 = P; N0 = R; q.setAttribute('position', new THREE.BufferAttribute(P, 3)); q.setAttribute('normal', new THREE.BufferAttribute(R, 3)); } else { q.morphAttributes.position.push(new THREE.BufferAttribute(P, 3)); q.morphAttributes.normal.push(new THREE.BufferAttribute(R, 3)); }
    }
    out[BUILDS[k]] = q;
  } return out;
}

export async function loadLeo(url, posesUrl) {
  const [g, buf] = await Promise.all([new GLTFLoader().loadAsync(url), posesUrl && fetch(posesUrl).then(r => r.arrayBuffer())]), strands = strandTile(), root = g.scene; let coat;
  root.traverse(o => { if (o.isSkinnedMesh) { o.frustumCulled = false; if (o.geometry.attributes._flow) coat = o; else o.receiveShadow = true; } });
  const map = coat.material.map; map.anisotropy = 4;
  const skin = furMaterial(map, strands, false), fur = furMaterial(map, strands, true);
  coat.material = skin; coat.castShadow = coat.receiveShadow = true;
  const shells = {};
  const builds = buf ? readPoses(buf, coat.geometry) : { mid: coat.geometry };
  const shellGeo = (n, kind = 'mid') => shells[kind + n] ??= (() => { const src = builds[kind];
    const q = new THREE.InstancedBufferGeometry(); q.index = src.index; Object.assign(q.attributes, src.attributes); q.morphAttributes = src.morphAttributes; q.morphTargetsRelative = true;
    q.setAttribute('aShell', new THREE.InstancedBufferAttribute(Float32Array.from({ length: n }, (_, i) => (i + 1) / n), 1)); q.instanceCount = n; return q;
  })();
  return {
    coat, map, strands, bald: EYES, clips: g.animations, tris: coat.geometry.index.count / 3,
    make(layers = 18, kind = 'mid') {
      const o = clone(root); let c; o.traverse(x => { if (x.isSkinnedMesh && x.geometry.attributes._flow) c = x; });
      c.geometry = builds[kind]; c.updateMorphTargets(); const f = new THREE.SkinnedMesh(shellGeo(layers, kind), fur); f.morphTargetInfluences = c.morphTargetInfluences; f.bind(c.skeleton, c.bindMatrix); f.position.copy(c.position); f.quaternion.copy(c.quaternion); f.scale.copy(c.scale);
      f.frustumCulled = false; f.receiveShadow = true; c.parent.add(f);
      const mix = new THREE.AnimationMixer(o), act = {}; for (const k of g.animations) act[k.name] = mix.clipAction(k); if (act.jump) { act.jump.setLoop(THREE.LoopOnce); act.jump.clampWhenFinished = true; }
      let now; const play = (name, fade = .35) => { if (!(fade > 0)) mix.stopAllAction(); else if (now === act[name]) return; act[name].reset().setEffectiveWeight(1).play(); if (fade > 0 && now) now.crossFadeTo(act[name], fade, false); now = act[name]; };   // no fade = drop everything still fading as well
      return { object: o, mixer: mix, play, coat: c, fur: f, build(k) { c.geometry = builds[k]; f.geometry = shellGeo(layers, k); }, rest: c.morphTargetInfluences };
    }
  };
}
