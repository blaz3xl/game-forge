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
// turn in radians; size 1 as it was made; tint multiplies its colours (white: none). One that is given no turn or size gets its own, always the same one.
export async function scatter(scene, name, spots, { shadow = true } = {}) {
  const { scene: root } = await load(name), all = new THREE.Group(), at = new THREE.Object3D(), m4 = new THREE.Matrix4(), white = new THREE.Color(0xffffff); all.name = name;
  const own = (i, k) => { const s = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); };
  const where = spots.map((s, i) => {
    const { x, y = 0, z, turn = own(i, 1) * Math.PI * 2, size = .88 + own(i, 2) * .24, tint } = Array.isArray(s) ? { x: s[0], z: s[1] } : s;
    at.position.set(x, y, z); at.rotation.y = turn; at.scale.setScalar(size); at.updateMatrix();
    return [at.matrix.clone(), tint === undefined ? white : new THREE.Color(tint)];
  });
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    if (!o.isMesh) return;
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
  const puff = new THREE.SphereGeometry(1, 16, 10), heap = [[0, 1, 1], [-.95, .2, .72], [.95, .25, .76], [1.75, -.1, .48], [-1.7, -.12, .45], [.35, .1, .85]], at = new THREE.Object3D();
  for (const [tone, low, near] of [[shade, .22, 0], [color, 0, 1]]) {
    const m = new THREE.InstancedMesh(puff, new THREE.MeshBasicMaterial({ color: tone, fog: false }), count * heap.length);
    for (let i = 0; i < count; i++) {
      const a = i * Math.PI * 2 / count + Math.sin(i * 7) * .2, big = size * (.8 + .5 * Math.abs(Math.sin(i * 3.1))), side = new THREE.Vector3(-Math.sin(a), 0, Math.cos(a)), r = far - near * size * .5;
      heap.forEach(([x, y, s], k) => { at.position.set(Math.cos(a) * r, high + Math.abs(Math.sin(i * 5)) * 6 + (y - low) * big, Math.sin(a) * r).addScaledVector(side, x * big); at.rotation.y = -a; at.scale.set(s * big * .5, s * big * .78, s * big); at.updateMatrix(); m.setMatrixAt(i * heap.length + k, at.matrix); });
    }
    m.frustumCulled = false; scene.add(m);
  }
}
