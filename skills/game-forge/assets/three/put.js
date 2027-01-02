// What was made with game-forge, put into a three.js game: people that move, and things that repeat, all of a kind in one draw.
// Copy this file into the game's own code; change the two lines of `import` and ART to what the game has.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';          // or '../lib/loaders/GLTFLoader.js'

const ART = new URL('../art/', import.meta.url).href;                      // where the .glb files are
export const NEW = new URLSearchParams(location.search).get('look') !== 'old';      // ?look=old: the game as it was
export const DRAWN = true;                                                 // two tones of shade (anime, toon); false: each material as it is in the file

const steps = new THREE.DataTexture(new Uint8Array([150, 255]), 2, 1, THREE.RedFormat);      // the shade, the light
steps.minFilter = steps.magFilter = THREE.NearestFilter; steps.needsUpdate = true;
export const toon = (color, more) => new THREE.MeshToonMaterial({ color, gradientMap: steps, ...more });
const drawn = new Map(), files = new Map(), loader = new GLTFLoader();

function dress(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    const m = o.material, lit = m.isMeshStandardMaterial;                  // the dark line and the eyes come without light
    o.frustumCulled = !o.isSkinnedMesh; o.castShadow = lit; o.receiveShadow = lit && !o.isSkinnedMesh;      // a body that shades itself with a hard two-tone gets dirty
    if (!lit || !DRAWN) return;
    if (!drawn.has(m)) drawn.set(m, toon(m.color, { map: m.map, vertexColors: m.vertexColors, side: m.side, alphaTest: m.alphaTest, transparent: m.transparent, opacity: m.opacity }));
    o.material = drawn.get(m);
  });
  return root;
}

// Nothing hides who is played: what stands between the camera and them opens round them by a screen of dots, line included. No more draws, nothing see-through, and the shade stays whole.
// scatter() does it by itself for what is taller than a person; for anything of the game's own: opens(material). Who it is: follow(me.position) each frame, or living().step, which does it.
const hero = { value: new THREE.Vector3(0, -1e4, 0) };
export const follow = (place) => hero.value.copy(place);
export function opens(m, { wide = 1.3, up = 1 } = {}) {
  if (m.userData.opens) return m; m.userData.opens = true; const before = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => {
    before.call(m, s, r); Object.assign(s.uniforms, { hero_: hero, open_: { value: new THREE.Vector2(wide, up) } });
    s.vertexShader = 'varying vec3 at_;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n at_ = mvPosition.xyz;');
    s.fragmentShader = 'varying vec3 at_; uniform vec3 hero_; uniform vec2 open_;\n' + s.fragmentShader.replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
      { vec3 me = (viewMatrix * vec4(hero_ + vec3(0., open_.y, 0.), 1.)).xyz, way = isOrthographic ? vec3(0., 0., -1.) : normalize(me), from = isOrthographic ? vec3(me.xy, 0.) : vec3(0.);
        float far = dot(me - from, way), t = dot(at_ - from, way), d = length(at_ - from - way * t) / open_.x;
        if (t < far - .7 && 1. - smoothstep(.55, 1., d) > fract(52.9829 * fract(dot(floor(gl_FragCoord.xy), vec2(.06711, .00584))))) discard; }`);
  };
  m.needsUpdate = true; return m;
}
const load = (name) => { if (!files.has(name)) files.set(name, loader.loadAsync(`${ART}${name}.glb`).then((f) => (dress(f.scene), f))); return files.get(name); };

// One person, or anything with clips: an empty group at once, filled when the file has arrived. The game moves the group as it moved the old one.
//   const me = NEW ? put('ID') : oldOne();      each frame: me.userData.move?.(dt, !ground ? 'Jump_Air' : going ? 'Jog' : 'Idle');
// The same file twice: load it once and SkeletonUtils.clone(scene).
export function put(name) {
  const group = new THREE.Group(), actions = {}; group.name = name; let mixer, now;
  load(name).then(({ scene, animations }) => {
    group.add(scene); mixer = new THREE.AnimationMixer(scene);
    for (const a of animations) actions[a.name] = mixer.clipAction(a);
    for (const once of ['Jump_Start', 'Jump_Land']) if (actions[once]) { actions[once].setLoop(THREE.LoopOnce); actions[once].clampWhenFinished = true; }
    (now = actions.Idle)?.play();
  });
  group.userData.move = (dt, clip) => {
    const next = actions[clip];
    if (next && next !== now) { next.reset().play(); now?.crossFadeTo(next, .15, false); now = next; }
    mixer?.update(dt);
  };
  return group;
}

// Things that repeat and stand still: trees, bushes, flowers, stones, fences. One draw for each material of the kind, its dark line too, however many there are.
//   scatter(scene, 'tree', [[4, -6], { x: 9, z: -2, turn: 1.2, size: 1.1, tint: 0xf2ffe8 }]);
// opens: whether it opens where it would hide who is played; by itself, if it is taller than a person. turn in radians; size 1 as it was made; tint multiplies its colours (white: none). One that is given no turn or size gets its own, always the same one.
export async function scatter(scene, name, spots, { shadow = true, opens: open } = {}) {
  const { scene: root } = await load(name), high = new THREE.Box3().setFromObject(root).max.y, all = new THREE.Group(), at = new THREE.Object3D(), m4 = new THREE.Matrix4(), white = new THREE.Color(0xffffff); all.name = name;
  const own = (i, k) => { const s = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); };
  const where = spots.map((s, i) => {
    const { x, y = 0, z, turn = own(i, 1) * Math.PI * 2, size = .88 + own(i, 2) * .24, tint } = Array.isArray(s) ? { x: s[0], z: s[1] } : s;
    at.position.set(x, y, z); at.rotation.y = turn; at.scale.setScalar(size); at.updateMatrix();
    return [at.matrix.clone(), tint === undefined ? white : new THREE.Color(tint)];
  });
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    if (!o.isMesh) return;
    if (open ?? high > 1.8) opens(o.material);
    const many = new THREE.InstancedMesh(o.geometry, o.material, where.length), lit = !o.material.isMeshBasicMaterial;
    many.castShadow = o.castShadow && shadow; many.receiveShadow = o.receiveShadow;
    where.forEach(([m, tint], i) => { many.setMatrixAt(i, m4.multiplyMatrices(m, o.matrixWorld)); if (lit) many.setColorAt(i, tint); });
    many.computeBoundingSphere(); all.add(many);
  });
  scene.add(all); return all;
}

// A path of sand or earth on flat ground, through those points, a little uneven. y: just over the ground.
export function path(scene, points, { wide = 1.2, color = 0xf2dfa0, y = .012 } = {}) {
  const c = new THREE.CatmullRomCurve3(points.map(([x, z]) => new THREE.Vector3(x, 0, z))), n = points.length * 10, v = [], f = [];
  for (let i = 0; i <= n; i++) { const p = c.getPoint(i / n), t = c.getTangent(i / n), a = wide / 2 * (1 + .14 * Math.sin(i * 1.1)), b = wide / 2 * (1 + .14 * Math.sin(i * .83 + 2)); v.push(p.x - t.z * a, y, p.z + t.x * a, p.x + t.z * b, y, p.z - t.x * b); }
  for (let i = 0; i < n; i++) f.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setIndex(f); g.computeVertexNormals();
  const m = new THREE.Mesh(g, toon(color, { side: THREE.DoubleSide })); m.receiveShadow = true; scene.add(m); return m;
}

// Large soft clouds far away, two draws: white heaps, and the same a little lower in the tone of their shade. No light, no fog.
export function clouds(scene, { count = 9, far = 110, size = 4.2, high = 6, color = 0xffffff, shade = 0xcfe6fb } = {}) {
  const puff = new THREE.SphereGeometry(1, 11, 7), heap = [[0, 1, 1], [-.95, .2, .72], [.95, .25, .76], [1.75, -.1, .48], [-1.7, -.12, .45], [.35, .1, .85]], at = new THREE.Object3D();
  for (const [tone, low, near] of [[shade, .22, 0], [color, 0, 1]]) {
    const m = new THREE.InstancedMesh(puff, new THREE.MeshBasicMaterial({ color: tone, fog: false }), count * heap.length);
    for (let i = 0; i < count; i++) {
      const a = i * Math.PI * 2 / count + Math.sin(i * 7) * .2, big = size * (.8 + .5 * Math.abs(Math.sin(i * 3.1))), side = new THREE.Vector3(-Math.sin(a), 0, Math.cos(a)), r = far - near * size * .5;
      heap.forEach(([x, y, s], k) => { at.position.set(Math.cos(a) * r, high + Math.abs(Math.sin(i * 5)) * 6 + (y - low) * big, Math.sin(a) * r).addScaledVector(side, x * big); at.rotation.y = -a; at.scale.set(s * big * .5, s * big * .78, s * big); at.updateMatrix(); m.setMatrixAt(i * heap.length + k, at.matrix); });
    }
    m.frustumCulled = false; scene.add(m);
  }
}

// A world that answers: grass that the wind moves and that parts where somebody goes, larger spots of a second green, dust at the heels, smoke from the chimneys. Five draws in all.
//   const world = living(scene);
//   world.lawn({ half: 30, ground: 0x7ac74f, person: 1.6, paths: PATHS, off: [[x, z, r], ...] });
//     ground: the colour of the game's own ground, and the grass takes its greens from it; person: the height of who walks there, and the grass comes to the ankle; PATHS: the lists of points given to path(); off: houses, water, whatever has no grass;
//     shape: 'round' (half is its radius), a list of corners [[x, z], ...], or (x, z) => true where the meadow is; without it, a square
//   world.smoke([x, y, z]);                                               // the mouth of a chimney
//   each frame: world.step(dt, me.position);                              // where the one who is played stands
export function living(scene, { puffs = 60, dust = 0xf1e3bd, smoke = 0xffffff } = {}) {
  const now = { value: 0 }, who = { value: new THREE.Vector3(1e4, 0, 1e4) }, at = new THREE.Object3D(), chimneys = [], alive = [], last = new THREE.Vector3(1e4, 0, 0);
  const air = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 2), toon(0xffffff), puffs), tones = { dust: new THREE.Color(dust), smoke: new THREE.Color(smoke) }; let heel = 0, side = 1;
  air.frustumCulled = false; air.count = 0; scene.add(air);
  let seed = 7; const any = (a, b) => a + (b - a) * ((seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296);
  const puff = (o) => { if (alive.length < puffs) alive.push({ age: 0, ...o }); };

  function lawn({ half = 30, many = 1400, paths = [], wide = 1.2, off = [], y = 0, person = 1.6, tall = person * .1, ground = 0x7ac74f, shape, colors, patches = 26, patch } = {}) {
    const green_ = (light, turn = 0) => new THREE.Color(ground).offsetHSL(turn, 0, light); colors ??= [green_(-.035, .008), green_(.015), green_(.05, -.008)]; patch ??= green_(.035, -.01);
    const within = (x, z) => { let odd = false; for (let i = 0, j = shape.length - 1; i < shape.length; j = i++) { const [a, b] = shape[i], [c, d] = shape[j]; if (b > z !== d > z && x < (c - a) * (z - b) / (d - b) + a) odd = !odd; } return odd; };
    const inside = (x, z, r) => !shape || (shape === 'round' ? Math.hypot(x, z) + r < half : Array.isArray(shape) ? [[0, 0], [r, 0], [-r, 0], [0, r], [0, -r]].every(([a, b]) => within(x + a, z + b)) : shape(x, z));
    const roads = paths.flatMap((p) => new THREE.CatmullRomCurve3(p.map(([x, z]) => new THREE.Vector3(x, 0, z))).getSpacedPoints(p.length * 12));
    const road = (x, z) => { let d = 1e9; for (const p of roads) d = Math.min(d, Math.hypot(p.x - x, p.z - z)); return d - wide / 2; }, free = (x, z, r = 0) => inside(x, z, r) && off.every(([a, b, c]) => Math.hypot(a - x, b - z) > c + r);
    const v = [], n = [];                                                  // one clump: five leaves, one face each
    for (let i = 0; i < 5; i++) { const a = i * 2.4, x = Math.cos(a) * tall * .3, z = Math.sin(a) * tall * .3, t = tall * (.65 + .35 * Math.abs(Math.sin(i * 5 + 1))), w = tall * .1; v.push(x - Math.sin(a) * w, 0, z + Math.cos(a) * w, x + Math.sin(a) * w, 0, z - Math.cos(a) * w, x * 2.2, t, z * 2.2); for (let k = 0; k < 3; k++) n.push(0, 1, 0); }
    const leaf = new THREE.BufferGeometry(); leaf.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); leaf.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3));
    const green = toon(0xffffff, { side: THREE.DoubleSide });
    green.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, { now_: now, who_: who });
      s.vertexShader = 'uniform float now_; uniform vec3 who_;\n' + s.vertexShader.replace('#include <begin_vertex>', `vec3 transformed = position;
        { vec3 foot = (modelMatrix * instanceMatrix * vec4(0., 0., 0., 1.)).xyz; vec2 from = foot.xz - who_.xz; float up = position.y / ${tall.toFixed(3)}, near = (1. - smoothstep(.2, 1., length(from))) * step(abs(foot.y - who_.y), 1.2);
          float gust = sin(now_ * 1.6 + foot.x * .35 + foot.z * .22) * .6 + sin(now_ * 3.3 + foot.x * 1.4) * .25;
          vec2 lean = ${tall.toFixed(3)} * (vec2(.24, .1) * gust + from / max(length(from), .05) * near); mat3 own = mat3(instanceMatrix); float big = dot(own[0], own[0]);
          transformed.xz += vec2(dot(own[0].xz, lean), dot(own[2].xz, lean)) / big * up * up; transformed.y *= 1. - .5 * near; }`).replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3(0., 1., 0.);');
    };
    const grass = new THREE.InstancedMesh(leaf, green, many), tone = new THREE.Color(); let i = 0;
    for (let tries = 0; i < many && tries < many * 12; tries++) {
      const x = any(-half, half), z = any(-half, half), d = road(x, z), thick = d < 1.1 ? 1 : .5 + .5 * Math.sin(x * .55 + 1.7 * Math.sin(z * .31)) * Math.sin(z * .6);
      if (d < .05 || any(0, 1) > thick || !free(x, z)) continue;           // thick beside the paths, in drifts elsewhere, none on the sand
      at.position.set(x, y, z); at.rotation.set(0, any(0, 6.28), 0); at.scale.setScalar(any(.7, 1.35)); at.updateMatrix(); grass.setMatrixAt(i, at.matrix); grass.setColorAt(i++, tone.set(colors[Math.floor(any(0, colors.length))]));
    }
    grass.count = i; grass.receiveShadow = true; grass.computeBoundingSphere(); scene.add(grass);
    const round = new THREE.CircleGeometry(1, 28).rotateX(-Math.PI / 2), spots = new THREE.InstancedMesh(round, toon(patch), patches); i = 0;
    for (let tries = 0; i < patches && tries < patches * 20; tries++) { const x = any(-half, half), z = any(-half, half), r = any(1.2, 3.4); if (!free(x, z, r * .7)) continue; at.position.set(x, y + .004 + i * .0001, z); at.rotation.set(0, any(0, 3), 0); at.scale.set(r, 1, r * any(.45, .8)); at.updateMatrix(); spots.setMatrixAt(i++, at.matrix); }
    spots.count = i; spots.receiveShadow = true; spots.computeBoundingSphere(); scene.add(spots);
    return grass;
  }

  function step(dt, me) {
    now.value += dt; who.value.copy(me); follow(me);
    const gone = Math.hypot(me.x - last.x, me.z - last.z), fast = gone / Math.max(dt, .001); last.copy(me);
    if (fast > 2 && fast < 40 && (heel -= dt) < 0) { heel = .13; side = -side; for (let k = 0; k < 3; k++) puff({ x: me.x + side * .08 + any(-.09, .09), y: me.y + .03, z: me.z + any(-.09, .09), up: any(.1, .35), size: any(.03, .065), life: any(.35, .6) }); }      // three small ones in a heap: one alone is a ball
    for (const c of chimneys) if ((c.wait -= dt) < 0) { c.wait = .7; puff({ x: c.x, y: c.y, z: c.z, up: .7, size: any(.13, .22), life: 3.4, wind: .35, tone: 'smoke' }); }
    for (let i = alive.length; i--;) { const o = alive[i]; if ((o.age += dt) > o.life) alive.splice(i, 1); }
    air.count = alive.length;
    alive.forEach((o, i) => { const k = o.age / o.life; at.position.set(o.x + (o.wind ?? 0) * o.age, o.y + o.up * o.age * (1 - .35 * k), o.z); at.rotation.set(0, o.size * 90, 0); const b = o.size * (1 + 1.6 * k) * Math.min(1, (1 - k) * 2.5); at.scale.set(b, b * .78, b); at.updateMatrix(); air.setMatrixAt(i, at.matrix); air.setColorAt(i, tones[o.tone ?? 'dust']); });
    air.instanceMatrix.needsUpdate = true; if (air.instanceColor) air.instanceColor.needsUpdate = true;
  }
  return { lawn, step, smoke: ([x, y, z]) => chimneys.push({ x, y, z, wait: any(0, .7) }), puff };
}
