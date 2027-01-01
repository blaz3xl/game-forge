// The finished pieces, turning: the same file that will go into the game, on its own bones, in the game's light and at the size it is played.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const told = JSON.parse(document.querySelector('#trial').textContent), canvas = document.querySelector('.stage canvas'), note = document.querySelector('.stage .say');
const LIGHT = {
  day: { back: '#a9bcc4', sky: '#e6f0f5', soil: '#6d6558', sun: '#fff3dc', power: 2.7, fill: 2.1, from: [-3, 6, 4], floor: '#8b8a7c' },
  dusk: { back: '#5c4d58', sky: '#b7a3c0', soil: '#4a3a33', sun: '#ffb070', power: 2.8, fill: 1.7, from: [-6, 2.4, 3], floor: '#6b5c55' },
  night: { back: '#171b25', sky: '#8296c8', soil: '#2b2830', sun: '#b9ccff', power: 1.8, fill: 1.5, from: [-3, 6, 3], floor: '#39404a' },
  ...told.light,
};
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

let gl;
try { gl = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true }); } catch { canvas.hidden = true; note.textContent = told.say.no3d; document.querySelector('.film')?.removeAttribute('hidden'); throw new Error('no WebGL'); }
gl.setPixelRatio(Math.min(devicePixelRatio, 2)); gl.shadowMap.enabled = true; gl.toneMapping = THREE.NeutralToneMapping;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, .05, 200), turn = new OrbitControls(camera, canvas);
canvas.style.touchAction = 'pan-y'; // the page still scrolls under a finger, and under the wheel until the piece has been pressed
turn.enableZoom = false; canvas.addEventListener('pointerdown', () => { turn.enableZoom = true; }); canvas.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') turn.enableZoom = false; });
turn.enableDamping = !calm; turn.enablePan = false; turn.minDistance = .6; turn.maxDistance = 40; turn.maxPolarAngle = 1.6; turn.autoRotate = !calm; turn.autoRotateSpeed = 1.1;
scene.environment = new THREE.PMREMGenerator(gl).fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .3;
const sky = new THREE.HemisphereLight(), sun = new THREE.DirectionalLight();
sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.normalBias = .02;
const floor = new THREE.Mesh(new THREE.CircleGeometry(60, 64).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ roughness: 1 })); floor.receiveShadow = true;
scene.add(sky, sun, sun.target, floor);

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), rad = THREE.MathUtils.degToRad;
const askew = new THREE.Quaternion();
let now = null, bones = null, playing = false;

// A drawn game gives each tone two steps and no more, by its own light; lines and eyes stay as they are.
const steps = new THREE.DataTexture(new Uint8Array([120, 120, 255, 255]), 4, 1, THREE.RedFormat); steps.minFilter = steps.magFilter = THREE.NearestFilter; steps.needsUpdate = true;
const drawn = (m) => (m.isMeshStandardMaterial ? new THREE.MeshToonMaterial({ color: m.color, map: m.map, vertexColors: m.vertexColors, side: m.side, alphaTest: m.alphaTest, transparent: m.transparent, opacity: m.opacity, emissive: m.emissive, emissiveIntensity: m.emissiveIntensity, gradientMap: steps }) : m);

const clay = new THREE.MeshStandardMaterial({ color: '#b9b4ac', roughness: .85, side: THREE.DoubleSide });
async function put(piece) {
  note.textContent = told.say.loading;
  const hung = [], file = await loader.loadAsync(piece.file), root = new THREE.Group(); root.add(file.scene);
  file.scene.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.frustumCulled = false; if (told.cel) o.material = drawn(o.material); } });
  if (told.grey) file.scene.traverse((o) => { if (o.isMesh) { if (o.material.isMeshBasicMaterial) o.visible = false; else o.material = clay; } }); // the shape and its movement, no colour: lines and what is drawn are left out
  for (const w of piece.with ?? []) { // what it carries hangs from a bone, as hold.json says
    const thing = (await loader.loadAsync(w.file)).scene, h = w.hold, bone = file.scene.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(h.hand));
    if (!bone) throw new Error('no bone ' + h.hand);
    const palm = new THREE.Group(), grip = new THREE.Group();
    palm.position.set(...(h.palm ?? [0, .08, 0])); palm.rotation.set(...(h.turn ?? [0, 0, 0]).map(rad), 'ZYX'); grip.position.set(...(h.grip ?? [0, 0, 0]).map((x) => -x));
    bone.add(palm); palm.add(grip); grip.add(thing); thing.traverse((o) => { if (o.isMesh) o.castShadow = true; }); if (h.hang) hung.push(palm);
  }
  const mixer = new THREE.AnimationMixer(file.scene), size = new THREE.Box3().setFromObject(file.scene, true);
  return { piece, root, mixer, hung, clips: file.animations, tall: piece.height || size.max.y - size.min.y, wide: Math.max(size.max.x - size.min.x, size.max.z - size.min.z), action: null };
}
function move(name) {
  const clip = now.clips.find((c) => c.name === name) ?? now.clips[0]; if (!clip) return;
  const next = now.mixer.clipAction(clip); next.reset().play(); if (now.action && now.action !== next) now.action.crossFadeTo(next, .18); now.action = next; now.name = clip.name;
}
function look() {
  const t = now.tall, mid = t * .5, room = Math.max(t * 1.24, now.wide * 1.12 / Math.min(1, camera.aspect));
  turn.target.set(0, mid, 0);
  if (playing) { // the height on the screen that the game gives it, from the game's angle
    const far = told.game.person * canvas.clientHeight / told.game.pixels / (2 * Math.tan(rad(camera.fov / 2))), a = rad(told.game.pitch);
    camera.position.set(0, mid + Math.sin(a) * far, Math.cos(a) * far); turn.autoRotate = false;
  } else { const far = room / (2 * Math.tan(rad(camera.fov / 2))); camera.position.set(Math.sin(.5) * far, mid + far * .16, Math.cos(.5) * far); }
  const s = Math.max(t, now.wide) * 1.5; Object.assign(sun.shadow.camera, { left: -s, right: s, top: s, bottom: -s, near: .1, far: 60 }); sun.shadow.camera.updateProjectionMatrix();
}
function light(name) {
  const l = LIGHT[name]; scene.background = new THREE.Color(l.back); scene.fog = new THREE.Fog(l.back, 9, 34);
  sky.color.set(l.sky); sky.groundColor.set(l.soil); sky.intensity = l.fill; sun.color.set(l.sun); sun.intensity = l.power; sun.position.set(...l.from).multiplyScalar(2); floor.material.color.set(l.floor);
}
function frame() { if (bones) { scene.remove(bones); bones.dispose(); bones = null; } if (document.querySelector('[data-bones]').ariaPressed === 'true') { bones = new THREE.SkeletonHelper(now.root); bones.material.depthTest = false; bones.material.linewidth = 2; scene.add(bones); } }

const press = (group, b) => { for (const x of group.querySelectorAll('button')) x.setAttribute('aria-pressed', x === b); };
const groups = Object.fromEntries([...document.querySelectorAll('[data-group]')].map((g) => [g.dataset.group, g]));
const ready = new Map();
// The face from near and the gesture at its height, in the same light: what a whole figure that turns does not let one judge.
const taken = new Set();
function takeLooks(i) {
  const box = document.querySelector(`[data-looks="${i}"]`), many = told.pieces[i].looks ?? []; if (!box || taken.has(i) || !many.length) return; taken.add(i);
  const at = new THREE.Vector3(), eye = new THREE.PerspectiveCamera(24, .8, .02, 200), ratio = gl.getPixelRatio(); gl.setPixelRatio(1); gl.setSize(720, 900, false); now.mixer.stopAllAction();
  let head = null; now.root.traverse((o) => { if (o.isBone && /head/i.test(o.name) && !/leaf|end|top/i.test(o.name)) head ??= o; });
  for (const l of many) {
    const clip = now.clips.find((c) => c.name === l.clip) ?? now.clips[0], action = now.mixer.clipAction(clip); now.mixer.stopAllAction(); action.reset().play(); now.mixer.setTime(Math.min(l.at ?? clip.duration / 2, clip.duration - .001)); now.root.updateMatrixWorld(true); plumb();
    const t = now.tall, near = l.of === 'face'; at.set(0, t * .52, 0); if (near && head) { head.getWorldPosition(at); at.y += t * .045; }
    const high = l.near ?? (near ? t * .31 : Math.max(t * 1.3, now.wide * 1.3)), far = high / (2 * Math.tan(rad(eye.fov / 2))), a = rad(l.yaw ?? (near ? 24 : 0));
    eye.position.set(at.x + Math.sin(a) * far, at.y + far * .05, at.z + Math.cos(a) * far); eye.lookAt(at); gl.render(scene, eye);
    const f = document.createElement('figure'), im = new Image(), c = document.createElement('figcaption'); im.src = canvas.toDataURL('image/jpeg', .9); im.alt = c.textContent = l.label; f.append(im, c); box.append(f);
  }
  now.mixer.stopAllAction(); now.action = null; gl.setPixelRatio(ratio); fit();
}
async function choose(i) {
  const piece = told.pieces[i];
  try { if (!ready.has(i)) ready.set(i, await put(piece)); } catch (e) { note.textContent = String(e.message ?? e); window.failed = String(e); return; }
  if (now) scene.remove(now.root);
  now = ready.get(i); scene.add(now.root); note.textContent = told.say.drag;
  document.querySelectorAll('.piece').forEach((p, k) => { p.hidden = k !== i; });
  groups.moves.replaceChildren(...piece.clips.map((c, k) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = c.label; b.setAttribute('aria-pressed', k === 0); b.onclick = () => { press(groups.moves, b); move(c.name); }; return b; }));
  look(); takeLooks(i); move(piece.clips[0]?.name); frame();
}
groups.pieces?.querySelectorAll('button').forEach((b, i) => { b.onclick = () => { press(groups.pieces, b); choose(i); }; });
groups.light.querySelectorAll('button').forEach((b) => { b.onclick = () => { press(groups.light, b); light(b.dataset.light); }; });
document.querySelectorAll('[data-view]').forEach((b) => { b.onclick = () => { press(b.parentElement, b); playing = b.dataset.view === 'playing'; look(); }; });
for (const [k, fn] of [['bones', frame], ['turn', (on) => { turn.autoRotate = on; }]]) { const b = document.querySelector(`[data-${k}]`); b.onclick = () => { const on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', on); fn(on); }; }
if (calm) document.querySelector('[data-turn]').setAttribute('aria-pressed', 'false');

const fit = () => { const w = canvas.clientWidth, h = canvas.clientHeight; gl.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); if (now) look(); };
addEventListener('resize', fit); fit(); light(Object.keys(LIGHT)[0]); await choose(0);
function plumb() { for (const p of now?.hung ?? []) { p.parent.updateWorldMatrix(true, false); p.parent.getWorldQuaternion(askew); p.quaternion.copy(askew.invert()); } } // what hangs, hangs straight down
const clock = new THREE.Timer();
const draw = (t) => { clock.update(t); now?.mixer.update(Math.min(.1, clock.getDelta())); plumb(); turn.update(); gl.render(scene, camera); };
gl.setAnimationLoop(draw);
window.forge = { seek: (t) => { gl.setAnimationLoop(null); now.mixer.setTime(t); plumb(); gl.render(scene, camera); }, choose, move, light };
window.ready = true;
