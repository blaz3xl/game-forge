/**
 * Effects made of code only: no pictures, no library but three.js. Every effect is a pure function of its age, so a film can stop at
 * any moment and always see the same thing. Colours come from the skill's card as four tones: core (hottest), body, edge, ash.
 *
 *   trail(points, tones)            what the edge or the head of a weapon leaves in the air
 *   shatter(at, tones, options)     the ground itself breaks: plates that jump, tilt, stay raised and close again
 *   cracks(at, tones, options)      thin cuts that run farther out than the plates, glow and go out little by little
 *   dust(at, options)               what the blow lifts: it rolls out low, rises and thins
 *   burst(at, tones, options)       flash, sparks and stones at the end of a skill
 *   charge(object, tones, options)  the weapon lights up while a skill is held
 *   swarm(geometry, path, tones, options)   things that come out: ravens, leaves, bones, petals, runes
 *
 * Each returns { object, life, at(age, camera) }. Stage keeps them, moves them and throws them away.
 */
import * as THREE from 'three';

const NOISE = `
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float cloud(vec2 p) { return .5 * noise(p) + .3 * noise(p * 2.03 + 7.1) + .2 * noise(p * 4.01 + 3.7); }
// From ash to core. heat 0..1; what is cold covers, what is hot adds light: that is why alpha falls as heat rises.
uniform vec3 core, body, edge, ash;
vec4 ember(float heat, float cover) {
  vec3 c = heat < .33 ? mix(ash, edge, heat * 3.) : heat < .66 ? mix(edge, body, heat * 3. - 1.) : mix(body, core, heat * 3. - 2.);
  return vec4(c * cover, cover * (1. - .85 * smoothstep(.25, .8, heat)));
}`;

const tone = (tones) => {
  const [core, body, edge, ash] = Array.isArray(tones) ? tones : [tones.core, tones.body, tones.edge, tones.ash];
  return Object.fromEntries(Object.entries({ core, body, edge: edge ?? body, ash: ash ?? '#1a1518' }).map(([k, c]) => [k, { value: new THREE.Color(c) }]));
};
const paint = (tones, uniforms, vertexShader, fragmentShader, more = {}) => new THREE.ShaderMaterial({
  uniforms: { age: { value: 0 }, ...tone(tones), ...uniforms }, vertexShader, fragmentShader: NOISE + fragmentShader,
  transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, ...more,
});
/** The same dice for the same seed: an effect filmed twice is the same effect. */
export const dice = (seed) => () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const smooth = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };

/**
 * points: [{ t, a: [x,y,z], b: [x,y,z] }], the two ends of the edge (or two sides of a hammer's head) at even, small steps of time:
 * sample the CLIP with follow(), never the frames of the screen: the end of a weapon passes 50 m/s, and one point every 1/120 s is already a polygon.
 */
export const trail = (points, tones, { life = .2, torn = .5 } = {}) => {
  const n = points.length, place = new Float32Array(n * 6), born = new Float32Array(n * 2), across = new Float32Array(n * 2), index = [];
  points.forEach((p, i) => {
    place.set(p.a, i * 6); place.set(p.b, i * 6 + 3);
    born.fill(p.t, i * 2, i * 2 + 2); across[i * 2 + 1] = 1;
    if (i) index.push(i * 2 - 2, i * 2 - 1, i * 2, i * 2 - 1, i * 2 + 1, i * 2);
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(place, 3)); g.setAttribute('born', new THREE.BufferAttribute(born, 1)); g.setAttribute('across', new THREE.BufferAttribute(across, 1)); g.setIndex(index);
  const m = paint(tones, { life: { value: life }, torn: { value: torn } },
    'attribute float born, across; uniform float age, life; varying float old, side, when; void main() { old = (age - born) / life; side = across; when = born; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    `uniform float torn; varying float old, side, when;
    void main() {
      if (old < 0. || old > 1.) discard;
      float fibre = cloud(vec2(when * 14., side * 9.)) * .7 + cloud(vec2(when * 40., side * 22.)) * .3, eaten = old * 1.1 + (1. - side) * .5 * old;
      float body_ = smoothstep(eaten - .12, eaten + .12, 1. - torn * (1. - fibre) - .12 * old);
      float lip = smoothstep(.62, .98, side) * (1. - old);
      float a = body_ * smoothstep(0., .12, side) * (1. - old * old);
      gl_FragColor = ember(clamp(lip * 1.1 + (1. - old) * .55 * fibre + .12, 0., 1.), a);
    }`);
  const object = new THREE.Mesh(g, m); object.frustumCulled = false;
  return { object, life: points[n - 1].t + life, at: (age) => { m.uniforms.age.value = age; } };
};

/** Real cuts in the ground, each its own crooked line, not a round decal: they run out from the blow, glow, and the dark stays last. */
export const cracks = (at, tones, { radius = 1.6, arms = 9, seed = 1, open = .09, glow = .9, life = 3, ground = () => at[1] } = {}) => {
  const r = dice(seed), place = [], far = [], side = [], index = [];
  const run = (x, z, way, long, wide, from) => {
    // Stone breaks in straight pieces, now to one side, now to the other.
    const steps = Math.max(3, Math.round(long / .11)); let px = x, pz = z, w = way, base = -1, turn = r() < .5 ? -1 : 1;
    for (let i = 0; i <= steps; i++) {
      const f = i / steps, half = wide * (1 - f) ** .8 * (.45 + 1.1 * r()) + .0015, nx = -Math.sin(w), nz = Math.cos(w);
      for (const s of [-1, 1]) { place.push(px + nx * half * s, ground(px, pz) + .015, pz + nz * half * s); far.push(from + f * long); side.push(s); }
      const k = place.length / 3 - 2; if (base >= 0) index.push(base, base + 1, k, base + 1, k + 1, k); base = k;
      if (i > 1 && i < steps - 1 && r() < .34) run(px, pz, w + (r() < .5 ? -1 : 1) * (.6 + .6 * r()), long * (1 - f) * (.35 + .4 * r()), wide * .6, from + f * long);
      turn = -Math.sign(turn) * (.15 + .75 * r()); w = way + turn + (w - way) * .35; px += Math.cos(w) * long / steps; pz += Math.sin(w) * long / steps;
    }
  };
  for (let i = 0; i < arms; i++) run(at[0], at[2], (i + r() * .7) / arms * Math.PI * 2, radius * (.45 + .6 * r()), radius * .021, 0);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(place, 3)); g.setAttribute('far', new THREE.Float32BufferAttribute(far, 1)); g.setAttribute('side', new THREE.Float32BufferAttribute(side, 1)); g.setIndex(index);
  const m = paint(tones, { radius: { value: radius }, open: { value: open }, glow: { value: glow }, life: { value: life } },
    'attribute float far, side; varying float d, s; varying vec2 p; void main() { d = far; s = side; p = position.xz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    `uniform float age, radius, open, glow, life; varying float d, s; varying vec2 p;
    void main() {
      float reach = age / open * radius * 1.3; if (d > reach) discard;
      float cool = exp(-(age + d * .25) / glow * 2.2), deep = 1. - abs(s);
      float heat = cool * (.35 + .9 * deep) * (.75 + .5 * cloud(p * 5. - age * .4));
      gl_FragColor = ember(clamp(heat, 0., 1.), (1. - smoothstep(life * .55, life, age + .3 * cloud(p * 3.))) * smoothstep(0., .5, deep + .25));
    }`, { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const object = new THREE.Mesh(g, m); object.renderOrder = 1; object.frustumCulled = false;
  return { object, life, at: (age) => { m.uniforms.age.value = age; } };
};

/** Cuts a flat piece of ground into the cells of its sites: stone breaks like this, in few straight sides, small where it was hit. */
const cells = (sites, keep, wide) => sites.slice(0, keep).map(([sx, sz], i) => {
  let poly = [[sx - wide, sz - wide], [sx + wide, sz - wide], [sx + wide, sz + wide], [sx - wide, sz + wide]];
  sites.forEach(([ox, oz], j) => {
    if (i === j || !poly.length) return;
    const nx = ox - sx, nz = oz - sz, c = (ox * ox + oz * oz - sx * sx - sz * sz) / 2, side = (p) => p[0] * nx + p[1] * nz - c, next = [];
    poly.forEach((p, k) => {
      const q = poly[(k + 1) % poly.length], a = side(p), b = side(q);
      if (a <= 0) next.push(p);
      if (a * b < 0) next.push([p[0] + (q[0] - p[0]) * a / (a - b), p[1] + (q[1] - p[1]) * a / (a - b)]);
    });
    poly = next;
  });
  return poly;
});
const PLATE = `
attribute vec3 mid, move; attribute vec4 turn; attribute float part; uniform float age, life, gap; varying float vPart, vHot; varying vec2 vSeat;
vec3 spun(vec3 v, vec4 q) { return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
float open() { float t = age - move.y; if (t <= 0.) return 0.; return (1. - exp(-t * 22.) * cos(t * 34.)) * (1. - smoothstep(life * .68, life * .94, age + .5 * fract(mid.x * 7.3 + mid.z * 3.1))); }
vec4 leant(float k) { return normalize(vec4(turn.xyz * k, mix(1., turn.w, k))); }`;
/**
 * The ground breaks where the blow lands: plates that jump with the wave, tilt, stay raised and at last lie down again. They wear the ground's own
 * material (skin), so before and after they cannot be told from it: a painted star on the floor is what makes a blow look cheap. way = where the
 * force goes (the break is longer there); lift = how high the plates stand; close: they lie down in the last third of life.
 */
export const shatter = (at, tones, { radius = 1.2, plates = 44, lift = .11, tilt = .42, seed = 5, skin = null, stone = '#5b5248', way = [0, 0, 1], reach = .16, wave = .09, glow = .6, gap = .13, life = 4.5 } = {}) => {
  const r = dice(seed), to = Math.atan2(way[2], way[0]), lobes = [0, 1, 2].map(() => [r() * 6.283, .05 + .08 * r()]);
  const edge = (a) => radius * (.82 + lobes.reduce((s, [p, h], i) => s + h * Math.sin(a * (i + 2) + p), 0)) * (1 + reach * Math.cos(a - to));
  const sites = [];
  while (sites.length < plates) { // small near the blow, large far from it, and never two on top of each other
    let best = null, score = -1;
    for (let k = 0; k < 9; k++) {
      const a = r() * 6.283, f = r() ** .72, d = f * edge(a), p = [at[0] + Math.cos(a) * d, at[2] + Math.sin(a) * d];
      const free = Math.min(9, ...sites.map((q) => Math.hypot(q[0] - p[0], q[1] - p[1]))) / (.22 + f);
      if (free > score) { score = free; best = p; }
    }
    sites.push(best);
  }
  for (let k = 0; k < 26; k++) { const a = (k + .8 * r()) / 26 * 6.283, d = edge(a) * (1.08 + .22 * r()); sites.push([at[0] + Math.cos(a) * d, at[2] + Math.sin(a) * d]); }
  const place = [], normal = [], mid = [], move = [], turn = [], part = [], pit = [], far = [];
  const h1 = (x) => { const s = Math.sin(x * 127.1) * 43758.5453; return s - Math.floor(s); };
  for (const poly of cells(sites, plates, radius * 3)) {
    if (poly.length < 3) continue;
    // Each long side gets a broken point in its middle: the same for both neighbours, because it comes from where it is.
    const ring = poly.flatMap((p, k) => { const q = poly[(k + 1) % poly.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]), m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2], j = (h1(m[0] * 3.1 + m[1] * 5.7) - .5) * .22 * l; return l < .05 ? [p] : [p, [m[0] + Math.abs(q[1] - p[1]) / l * j, m[1] + Math.abs(q[0] - p[0]) / l * j]]; });
    const c = ring.reduce((s, p) => [s[0] + p[0] / ring.length, s[1] + p[1] / ring.length], [0, 0]), y = at[1], dx = c[0] - at[0], dz = c[1] - at[2], d = Math.hypot(dx, dz) || 1e-3, f = Math.min(1, d / edge(Math.atan2(dz, dx)));
    const high = Math.sin(Math.min(1, f * 1.25 + .12) * Math.PI) ** 1.2, lean = tilt * high * (.45 + .9 * r()), s = Math.sin(lean / 2), off = (r() - .5) * 1.1, ax = [Math.sin(Math.atan2(dz, dx) + off), 0, -Math.cos(Math.atan2(dz, dx) + off)];
    const own = [[c[0], y, c[1]], [lift * high * (.35 + .9 * r()) + .02, wave * f, 1 - f], [-ax[0] * s, 0, -ax[2] * s, Math.cos(lean / 2)]], deep = .07 + .13 * r();
    const put = (tri, n, kind) => tri.forEach((p, i) => { place.push(...p); normal.push(...n); mid.push(...own[0]); move.push(...own[1]); turn.push(...own[2]); part.push(kind[i] ?? kind); });
    const inner = ring.map((p) => { const l = Math.hypot(p[0] - c[0], p[1] - c[1]) || 1, k = Math.max(.6, 1 - .016 / l); return [c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k]; });
    ring.forEach((p, k) => {
      const q = ring[(k + 1) % ring.length], a = inner[k], b = inner[(k + 1) % ring.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, nx = -(q[1] - p[1]) / l, nz = (q[0] - p[0]) / l, o = (p[0] - c[0]) * nx + (p[1] - c[1]) * nz < 0 ? -1 : 1, n = [nx * o, 0, nz * o];
      const under = (v) => [c[0] + (v[0] - c[0]) * .78, y - deep, c[1] + (v[1] - c[1]) * .78], A = [a[0], y, a[1]], B = [b[0], y, b[1]], P = [p[0], y - .012, p[1]], Q = [q[0], y - .012, q[1]];
      put([[c[0], y, c[1]], B, A], [0, 1, 0], 0); put([A, B, Q, A, Q, P], [n[0] * .6, .8, n[2] * .6], .25); put([P, Q, under(q), P, under(q), under(p)], n, [.5, .5, 1, .5, 1, 1]);
      pit.push(c[0], y + .005, c[1], q[0], y + .005, q[1], p[0], y + .005, p[1]); for (const v of [c, q, p]) far.push(Math.hypot(v[0] - at[0], v[1] - at[2]) / edge(Math.atan2(v[1] - at[2], v[0] - at[0])));
    });
  }
  const g = new THREE.BufferGeometry(), give = (n, a, k) => g.setAttribute(n, new THREE.Float32BufferAttribute(a, k));
  give('position', place, 3); give('normal', normal, 3); give('mid', mid, 3); give('move', move, 3); give('turn', turn, 4); give('part', part, 1);
  const uniforms = { age: { value: 0 }, life: { value: life }, gap: { value: gap }, glow: { value: glow }, ...tone(tones) }, m = skin ? skin.clone() : new THREE.MeshStandardMaterial({ color: stone, roughness: .95 }), first = skin?.onBeforeCompile;
  const moved = '#include <begin_vertex>\n{ float k = open(); vPart = part; vHot = move.z; vSeat = position.xz; vec3 o = position - mid; o.xz *= 1. - gap * k * smoothstep(-.05, .6, move.z); transformed = mid + spun(o, leant(k)) + vec3(0., move.x * k, 0.); }';
  m.side = THREE.DoubleSide;
  m.onBeforeCompile = (s, gl) => {
    first?.call(skin, s, gl); Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + PLATE).replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nobjectNormal = spun(objectNormal, leant(open()));').replace('#include <begin_vertex>', moved);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float age, glow; uniform vec3 body, edge; varying float vPart, vHot; varying vec2 vSeat;\nfloat toss(vec2 p) { vec3 q = fract(p.xyx * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); } float grit(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); vec4 h = vec4(toss(i), toss(i + vec2(1, 0)), toss(i + vec2(0, 1)), toss(i + 1.)); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }')
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= mix(1., .42 + .3 * grit(vSeat * 31. + vPart * 9.), smoothstep(.3, .6, vPart)) * mix(1., 1.2, step(.1, vPart) * step(vPart, .45));')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n{ float low = smoothstep(.5, 1., vPart), hot = exp(-age / glow * 1.3) * smoothstep(.2, 1., vHot + .3) * low * low * (.35 + 1.1 * grit(vSeat * 13. + vec2(vPart * 5., 0.))); totalEmissiveRadiance += mix(edge * .6, body, clamp(hot, 0., 1.)) * hot * 1.5; }');
  };
  m.customProgramCacheKey = () => 'shatter ' + (skin ? skin.customProgramCacheKey() + skin.uuid : '');
  const plate = new THREE.Mesh(g, m), object = new THREE.Group(); plate.castShadow = plate.receiveShadow = true; m.shadowSide = THREE.BackSide; // flat tops would draw stripes on themselves
  plate.frustumCulled = false;
  plate.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
  plate.customDepthMaterial.onBeforeCompile = (s) => { Object.assign(s.uniforms, uniforms); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + PLATE).replace('#include <begin_vertex>', moved); };
  const hole = new THREE.BufferGeometry(); hole.setAttribute('position', new THREE.Float32BufferAttribute(pit, 3)); hole.setAttribute('far', new THREE.Float32BufferAttribute(far, 1));
  const below = paint(tones, { life: { value: life }, glow: { value: glow }, wave: { value: wave } }, 'attribute float far; varying float d; varying vec2 p; void main() { d = far; p = position.xz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    `uniform float age, life, glow, wave; varying float d; varying vec2 p;
    void main() {
      float t = age - wave * d; if (t < 0.) discard;
      float heat = exp(-t / glow * 1.5) * (1.15 - .75 * d) * (.55 + .8 * cloud(p * 6. - age * .5)) + .22 * exp(-t / (glow * 3.)) * smoothstep(.5, .75, cloud(p * 9. + age * .3)) * (1. - d);
      gl_FragColor = ember(clamp(heat, 0., 1.), smoothstep(0., .035, t) * (1. - smoothstep(.72, 1., d + .2 * cloud(p * 5.))) * (1. - smoothstep(life * .72, life * .93, age)));
    }`);
  const under = new THREE.Mesh(hole, below); under.frustumCulled = false; under.renderOrder = 1; object.add(under, plate);
  return { object, life, at: (age) => { uniforms.age.value = below.uniforms.age.value = age; } };
};

/** What the blow lifts: it rolls out along the ground, rises slowly and thins. Lit from above, so that it has a body. */
export const dust = (at, { colour = '#a8a4a3', dark = '#504c4b', many = 46, reach = 1.5, high = .6, size = .52, life = 2.2, seed = 8, way = [0, 0, 0], thick = .62 } = {}) => {
  const r = dice(seed), quad = new THREE.InstancedBufferGeometry(); quad.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0], 3)); quad.setIndex([0, 1, 2, 1, 3, 2]); quad.instanceCount = many;
  const go = new Float32Array(many * 3), lot = new Float32Array(many * 4);
  for (let i = 0; i < many; i++) {
    const a = r() * 6.283, d = reach * (.35 + .75 * r()), core_ = i % 4 === 0;
    go.set([Math.cos(a) * d * (core_ ? .35 : 1) + way[0] * reach * r(), high * (core_ ? .8 + .9 * r() : .12 + .4 * r()), Math.sin(a) * d * (core_ ? .35 : 1) + way[2] * reach * r()], i * 3);
    lot.set([r() * .05, .6 + .4 * r(), size * (.6 + .8 * r()), r() * 40], i * 4);
  }
  quad.setAttribute('go', new THREE.InstancedBufferAttribute(go, 3)); quad.setAttribute('lot', new THREE.InstancedBufferAttribute(lot, 4));
  const m = paint([colour, colour, dark, dark], { from: { value: new THREE.Vector3(...at) }, life: { value: life }, thick: { value: thick } },
    `uniform float age, life; uniform vec3 from; attribute vec3 go; attribute vec4 lot; varying vec2 q; varying float f, own, high;
    void main() {
      float t = max(0., age - lot.x); f = t / (life * lot.y); q = position.xy; own = lot.w; float out_ = 1. - exp(-t * 5.5);
      vec3 c = from + vec3(go.x * out_, go.y * (1. - exp(-t * 2.4)) + .05, go.z * out_); float s = lot.z * (.25 + .95 * (1. - exp(-t * 3.2)) + .25 * t), a = own + t * .5 * (fract(own) - .5);
      vec4 p = viewMatrix * vec4(c, 1.); vec2 o = mat2(cos(a), sin(a), -sin(a), cos(a)) * position.xy * s; p.xy += o; p.z += .25 * s;
      high = c.y - from.y + o.y * viewMatrix[1][1] + .25 * s * viewMatrix[1][2]; // how far above the ground this corner really is: there the cloud must end softly, never in a line gl_Position = f < 1. && age > 0. ? projectionMatrix * p : vec4(2., 2., 2., 1.);
    }`,
    `uniform float thick; varying vec2 q; varying float f, own, high;
    void main() {
      float r = length(q), n = cloud(q * 1.7 + own), fine = cloud(q * 4.3 + own * 1.7 + f);
      float a = smoothstep(1., .25, r + .75 * (1. - n) * (.5 + .7 * f)) * (.55 + .6 * fine) * pow(1. - f, 1.4) * thick * smoothstep(-.02, .16, high);
      if (a < .004) discard;
      gl_FragColor = vec4(pow(mix(edge, body, clamp(.25 + .45 * q.y + .75 * (n - .3), 0., 1.)), vec3(.4545)) * a, a);
    }`);
  const object = new THREE.Mesh(quad, m); object.frustumCulled = false; object.renderOrder = 3;
  return { object, life, at: (age) => { m.uniforms.age.value = age; } };
};

/** Flash, sparks and stones. way = where the force goes; the stones fall, bounce once and lie. */
export const burst = (at, tones, { way = [0, 1, 0], sparks = 46, stones = 12, size = 1, seed = 2, life = 1.6, floor = at[1], stone = '#6f675d', flash = true } = {}) => {
  const r = dice(seed), object = new THREE.Group(), out = new THREE.Vector3(...way).normalize();
  const aim = (open) => new THREE.Vector3(r() * 2 - 1, r() * 2 - 1, r() * 2 - 1).normalize().multiplyScalar(open).add(out).normalize();
  const quad = new THREE.InstancedBufferGeometry(); quad.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, -1, 1, 0, 1, 1, 0], 3)); quad.setIndex([0, 1, 2, 1, 3, 2]); quad.instanceCount = sparks;
  const speed = new Float32Array(sparks * 3), lot = new Float32Array(sparks * 2);
  for (let i = 0; i < sparks; i++) { aim(1.1).multiplyScalar(size * (2.5 + 6 * r() ** 2)).toArray(speed, i * 3); lot[i * 2] = .25 + .55 * r(); lot[i * 2 + 1] = .6 + .8 * r(); }
  quad.setAttribute('speed', new THREE.InstancedBufferAttribute(speed, 3)); quad.setAttribute('lot', new THREE.InstancedBufferAttribute(lot, 2));
  const spark = paint(tones, { from: { value: new THREE.Vector3(...at) }, floor: { value: floor } },
    `uniform float age, floor; uniform vec3 from; attribute vec3 speed; attribute vec2 lot; varying float old, along; varying vec2 q;
    vec3 where(float t) { vec3 p = from + speed * (1. - exp(-t * 3.)) / 3. - vec3(0., 4.9 * t * t, 0.); p.y = max(p.y, floor + .02); return p; }
    void main() {
      old = age / lot.x; along = position.y; q = vec2(position.x, position.y);
      vec4 a = viewMatrix * vec4(where(age), 1.), b = viewMatrix * vec4(where(max(0., age - .035)), 1.);
      vec2 d = a.xy - b.xy; float l = length(d); d = l > 1e-4 ? d / l : vec2(0., 1.);
      vec4 p = mix(b, a, position.y); p.xy += vec2(-d.y, d.x) * position.x * .014 * lot.y * (1. - old);
      gl_Position = old < 1. ? projectionMatrix * p : vec4(2., 2., 2., 1.);
    }`,
    'varying float old, along; varying vec2 q; void main() { float a = (1. - abs(q.x)) * smoothstep(0., .6, along) * (1. - old * old); gl_FragColor = ember(clamp(1.1 - old * .8, 0., 1.), a); }');
  const flying = new THREE.Mesh(quad, spark); flying.frustumCulled = false; object.add(flying);
  let light = null, glare = null;
  if (flash) {
    light = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), paint(tones, { seed: { value: seed } }, 'varying vec2 q; void main() { q = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      `uniform float age, seed; varying vec2 q;
      void main() {
        // Low and wide, torn by smoke, gone in a tenth of a second. Never rays round a point: that is a comic's star.
        float f = age / .13; vec2 p = q + .45 * (vec2(cloud(q * 2.3 + seed), cloud(q * 2.3 + seed + 9.)) - .45);
        float e = length(p * vec2(1., 1.25)) / (.42 + .4 * sqrt(f)), torn = cloud(q * 5. + seed - f);
        float c = (1. - smoothstep(.25, 1., e + .7 * f * torn)) * (1. - smoothstep(.35, 1., f));
        if (f > 1. || c <= .003) discard;
        gl_FragColor = ember(clamp(1.15 - e * .75 - f * .55, 0., 1.), c * .9);
      }`, { depthTest: false }));
    light.position.set(...at).addScaledVector(out, .12); light.scale.set(1.7 * size, .95 * size, 1); object.add(light);
    // What the flash lights on the ground: without it the fire hangs in front of the picture.
    glare = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), paint(tones, {}, 'varying vec2 q; void main() { q = uv * 2. - 1.; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      'uniform float age; varying vec2 q; void main() { float r = length(q); if (r > 1.) discard; float a = (1. - r) * (1. - r) * exp(-age * 7.) * (.7 + .5 * cloud(q * 7.)); gl_FragColor = vec4(mix(edge, body, a) * a * .8, 0.); }', { depthTest: false }));
    glare.position.set(at[0], floor + .02, at[2]); glare.scale.setScalar(4.2 * size); glare.renderOrder = 1; object.add(glare);
  }
  const rock = new THREE.IcosahedronGeometry(.05 * size, 0), spot = rock.attributes.position;
  for (let i = 0; i < spot.count; i++) { const k = .7 + .6 * dice(Math.round((spot.getX(i) + 2 * spot.getY(i) + 3 * spot.getZ(i)) * 1e5))(); spot.setXYZ(i, spot.getX(i) * k, spot.getY(i) * k, spot.getZ(i) * k); }
  rock.computeVertexNormals();
  const heap = new THREE.InstancedMesh(rock, new THREE.MeshStandardMaterial({ color: stone, roughness: .95, flatShading: true }), stones); heap.frustumCulled = false; heap.castShadow = heap.receiveShadow = true; object.add(heap);
  // Many crumbs and a few that weigh; each cut its own way, or a heap of stones is one stone many times.
  const bits = Array.from({ length: stones }, () => { const big = r() ** 3; return { v: aim(.9).multiplyScalar(size * (1.5 + 2.7 * r()) * (1 - .35 * big)), axis: new THREE.Vector3(r() - .5, r() - .5, r() - .5).normalize(), spin: (6 + 14 * r()) * (1 - .5 * big), s: .24 + 1.15 * big, cut: [.7 + .7 * r(), .55 + .5 * r(), .7 + .7 * r()] }; });
  const m = new THREE.Matrix4(), p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
  return {
    object, life,
    at: (age, camera) => {
      spark.uniforms.age.value = age;
      if (light) { light.visible = age < .13; light.material.uniforms.age.value = glare.material.uniforms.age.value = age; glare.visible = age < .7; if (camera) light.quaternion.copy(camera.quaternion); }
      bits.forEach((b, i) => {
        const h = at[1] - floor, vy = Math.max(.6, b.v.y), land = (vy + Math.sqrt(vy * vy + 19.6 * Math.max(0, h))) / 9.8, up = vy * .28, t2 = Math.max(0, age - land), back = Math.min(t2, up / 4.9), t = Math.min(age, land);
        const slide = t + .3 * Math.min(t2, .4);
        p.set(at[0] + b.v.x * slide, age < land ? at[1] + vy * t - 4.9 * t * t : floor + up * back - 4.9 * back * back, at[2] + b.v.z * slide);
        p.y = Math.max(p.y, floor + .022 * b.s * size) - .09 * b.s * size * smooth((age - life * .75) / (life * .25)); // at the end they sink: nothing shrinks in the air
        q.setFromAxisAngle(b.axis, b.spin * Math.min(age, land + .3)); s.set(...b.cut).multiplyScalar(age < life ? b.s : 0);
        heap.setMatrixAt(i, m.compose(p, q, s));
      });
      heap.instanceMatrix.needsUpdate = true;
    },
  };
};

/** The weapon lights up while the skill is held: heat climbs from the grip to the head and motes of light are drawn into it. */
export const charge = (weapon, tones, { hold = 1, fade = .25, motes = 26, along = 'y', seed = 3, reach = 1.1, thick = .008 } = {}) => {
  const object = new THREE.Group(), box = new THREE.Box3(), skins = [], r = dice(seed);
  weapon.updateWorldMatrix(true, true); const inv = weapon.matrixWorld.clone().invert(), m4 = new THREE.Matrix4();
  weapon.traverse((o) => { if (o.isMesh && o.material?.name !== 'line') { const g = o.geometry.clone().applyMatrix4(m4.multiplyMatrices(inv, o.matrixWorld)); g.computeBoundingBox(); box.union(g.boundingBox); skins.push(g); } });
  const lo = box.min[along], hi = box.max[along], heat = paint(tones, { lo: { value: lo }, hi: { value: hi }, hold: { value: hold }, fade: { value: fade }, thick: { value: thick } },
    `uniform float lo, hi, thick; varying float h; varying vec3 n, e, w; void main() { h = (position.${along} - lo) / (hi - lo); w = position; vec4 p = modelViewMatrix * vec4(position + normal * thick, 1.); n = normalize(normalMatrix * normal); e = normalize(-p.xyz); gl_Position = projectionMatrix * p; }`,
    `uniform float age, hold, fade; varying float h; varying vec3 n, e, w;
    void main() {
      float k = clamp(age / hold, 0., 1.), rim = pow(1. - abs(dot(n, e)), 1.6), vein = cloud(vec2(w.x * 9. + w.z * 7., w.y * 7. - age * 2.4));
      float up = smoothstep(1. - k * 1.25, 1.15 - k * 1.1, h + .25 * (vein - .5)), out_ = 1. - smoothstep(hold, hold + fade, age);
      float a = up * out_ * clamp(rim * 1.1 + smoothstep(.45, .75, vein) * .75, 0., 1.) * (.45 + .55 * k);
      if (a < .004) discard;
      gl_FragColor = ember(clamp(.3 + .55 * k * vein + .5 * rim * k, 0., 1.), a);
    }`, { side: THREE.FrontSide });
  for (const g of skins) { const o = new THREE.Mesh(g, heat); o.frustumCulled = false; object.add(o); }
  const quad = new THREE.InstancedBufferGeometry(); quad.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0], 3)); quad.setIndex([0, 1, 2, 1, 3, 2]); quad.instanceCount = motes;
  const from = new Float32Array(motes * 3), to = new Float32Array(motes * 3), lot = new Float32Array(motes * 2), c = box.getCenter(new THREE.Vector3());
  for (let i = 0; i < motes; i++) {
    const v = new THREE.Vector3(r() - .5, r() - .5, r() - .5).normalize().multiplyScalar(reach * (.5 + .6 * r())), goal = c.clone(); goal[along] = lo + (hi - lo) * (.6 + .4 * r());
    goal.toArray(to, i * 3); v.add(goal).toArray(from, i * 3); lot[i * 2] = r() * Math.max(.1, hold - .3); lot[i * 2 + 1] = .3 + .35 * r();
  }
  quad.setAttribute('from', new THREE.InstancedBufferAttribute(from, 3)); quad.setAttribute('to', new THREE.InstancedBufferAttribute(to, 3)); quad.setAttribute('lot', new THREE.InstancedBufferAttribute(lot, 2));
  const mote = paint(tones, {}, `uniform float age; attribute vec3 from, to; attribute vec2 lot; varying vec2 q; varying float f;
    void main() { f = (age - lot.x) / lot.y; q = position.xy; float k = f * f; vec3 d = to - from, side = normalize(cross(d, vec3(.3, 1., .2)));
      vec4 p = modelViewMatrix * vec4(from + d * k + side * sin(f * 3.14) * .16, 1.); p.xy += q * .02 * (1.2 - f); gl_Position = f > 0. && f < 1. ? projectionMatrix * p : vec4(2., 2., 2., 1.); }`,
    'varying vec2 q; varying float f; void main() { float d = 1. - length(q); if (d < 0.) discard; gl_FragColor = ember(clamp(.4 + .6 * f, 0., 1.), d * smoothstep(0., .25, f)); }');
  const cloud_ = new THREE.Mesh(quad, mote); cloud_.frustumCulled = false; object.add(cloud_);
  return { object, on: weapon, life: hold + fade, at: (age) => { heat.uniforms.age.value = mote.uniforms.age.value = age; } };
};

/**
 * Things that come out of a skill: many of one geometry, each on its own way. path(k, f, r) gives the place of the k-th at f 0..1 (r = its own
 * dice); they look where they go, or turn over and over if they tumble (radians a second: feathers, leaves, pages) and lie flat where the way ends.
 * flap bends what is far from the middle: wings. Model the thing with shape.py: a raven is a body and two plates.
 */
const PLUMES = `
uniform vec3 wrist; uniform float vanes;
float plume() {
  vec2 p = vec2(abs(vOwn.x), vOwn.z); if (p.x < wrist.z) return 1.;
  vec2 d = p - wrist.xy; float l = length(d), way = atan(d.y, d.x) / 3.1416 * vanes, k = fract(way), n = floor(way);
  float lie = mix(.34, 1.25, smoothstep(.0, .85, k)) * (1. - .55 * smoothstep(.86, 1., k)), shaft = 1. - smoothstep(.0, .07, abs(k - .52));
  float barbs = .82 + .18 * sin(l * 520. + abs(k - .52) * 24.);
  vec2 q = p * vec2(46., 58.); q.x += .5 * mod(floor(q.y), 2.); float scale = mix(.45, 1.2, fract(q.y)) * (1. - .4 * smoothstep(.3, .5, abs(fract(q.x) - .5)));
  float near = smoothstep(.075, .045, l);
  return mix(lie * barbs + .5 * shaft * smoothstep(.02, .06, l), scale, near) * (.82 + .3 * fract(n * .618));
}`;
export const swarm = (geometry, path, tones, { many = 9, life = 1.2, flap = 0, beat = 9, size = 1, seed = 4, stagger = .35, colour = '#17131a', tumble = 0, plumes = null } = {}) => {
  const r = dice(seed), each = Array.from({ length: many }, (_, k) => ({ dice: [r(), r(), r(), r()], wait: r() * stagger, s: size * (.75 + .5 * r()), k, axis: new THREE.Vector3(r() - .5, r() - .5, r() - .5).normalize(), yaw: r() * 6.283 }));
  const uniforms = { age: { value: 0 }, flap: { value: flap }, beat: { value: beat }, rim: { value: tone(tones).edge.value } };
  // plumes: { wrist: [x, z], many, from } draws feathers on flat wings: fanned out from the wrist beyond `from`, in overlapping scales before it.
  if (plumes) Object.assign(uniforms, { wrist: { value: new THREE.Vector3(...plumes.wrist, plumes.from) }, vanes: { value: plumes.many } });
  const m = new THREE.MeshStandardMaterial({ color: colour, roughness: .8, side: THREE.DoubleSide });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float age, flap, beat; varying vec3 vOwn;').replace('#include <begin_vertex>', 'vOwn = position; vec3 transformed = vec3(position); float own = float(gl_InstanceID) * 1.7; transformed.y += abs(position.x) * flap * sin(age * beat * 6.283 + own); transformed.x *= 1. - .25 * flap * abs(sin(age * beat * 6.283 + own));');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 rim; varying vec3 vOwn;' + (plumes ? PLUMES : 'float plume() { return 1.; }')).replace('#include <color_fragment>', '#include <color_fragment>\nfloat vane = plume(); diffuseColor.rgb *= vane;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += rim * vane * pow(1. - abs(dot(normalize(vNormal), normalize(vViewPosition))), 2.5) * .5;');
  };
  m.customProgramCacheKey = () => (plumes ? 'swarm plumed' : 'swarm');
  const object = new THREE.InstancedMesh(geometry, m, many); object.frustumCulled = false;
  const at = new THREE.Vector3(), next = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(), M = new THREE.Matrix4(), up = new THREE.Vector3(0, 1, 0);
  return {
    object, life: life + stagger,
    at: (age) => {
      uniforms.age.value = age;
      for (const e of each) {
        const f = (age - e.wait) / life, on = f > 0 && f < 1;
        if (on) {
          at.set(...path(e.k, f, e.dice)); next.set(...path(e.k, Math.min(1, f + .02), e.dice));
          const going = at.distanceTo(next);
          if (tumble && going < 1e-3) q.setFromAxisAngle(up, e.yaw);                                              // it lies flat, each its own way
          else if (tumble) q.setFromAxisAngle(e.axis, e.yaw + (age - e.wait) * tumble * (1 + .6 * Math.sin(e.yaw)));
          else { M.lookAt(next, at, up); q.setFromRotationMatrix(M); } s.setScalar(e.s * smooth(f / .12) * (1 - smooth((f - .85) / .15)));
        } else s.setScalar(0);
        object.setMatrixAt(e.k, M.compose(at, q, s));
      }
      object.instanceMatrix.needsUpdate = true;
    },
  };
};

/** Keeps what is going on. seek(t) puts everything at a moment, forwards or backwards: that is how a film is taken frame by frame. */
export class Stage {
  constructor(scene) { this.scene = scene; this.all = []; }
  add(when, fx) { fx.when = when; fx.object.visible = false; (fx.on ?? this.scene).add(fx.object); this.all.push(fx); return fx; }
  seek(t, camera) { for (const fx of this.all) { const age = t - fx.when; fx.object.visible = age >= 0 && age <= fx.life; if (fx.object.visible) fx.at(age, camera); } }
  /** In play: drop what is over, so that a long fight does not pile up. */
  tidy(t) { this.all = this.all.filter((fx) => { if (t - fx.when <= fx.life) return true; fx.object.removeFromParent(); fx.object.traverse((o) => { o.geometry?.dispose(); [o.material].flat().forEach((m) => m?.dispose()); }); return false; }); }
}

/**
 * The two ends of a weapon through a clip, at even steps: what trail() eats. mixer and action must be of the character that holds it;
 * from and to are seconds of the clip; a and b two objects (or bones) at the ends of what cuts the air.
 */
export const follow = (mixer, action, root, a, b, from, to, step = 1 / 600) => {
  const keep = action.time, p = new THREE.Vector3(), clip = action.getClip();
  // Clips keep few poses and go straight from one to the next: a fast blow read from them has corners. So it is read at the clip's own poses and a curve is laid through them.
  const track = clip.tracks.reduce((x, y) => (y.times.length > x.times.length ? y : x)), apart = Math.min(1 / 24, Math.max(1 / 60, (track.times.at(-1) - track.times[0]) / Math.max(1, track.times.length - 1)));
  const first = Math.floor(from / apart) - 1, many = Math.ceil(to / apart) + 2 - first, poses = [];
  for (let i = 0; i <= many; i++) {
    action.time = Math.min(clip.duration, Math.max(0, (first + i) * apart)); mixer.update(0); root.updateWorldMatrix(true, true);
    poses.push([a.getWorldPosition(p).toArray(), b.getWorldPosition(p).toArray()]);
  }
  action.time = keep; mixer.update(0);
  const points = [];
  for (let t = from; t <= to + 1e-6; t += step) {
    const x = t / apart - first, i = Math.min(poses.length - 3, Math.max(1, Math.floor(x))), f = x - i;
    const at = (end) => [0, 1, 2].map((k) => { const [q, r, s, u] = [i - 1, i, i + 1, i + 2].map((j) => poses[j][end][k]); return .5 * (2 * r + (s - q) * f + (2 * q - 5 * r + 4 * s - u) * f * f + (3 * r - q - 3 * s + u) * f ** 3); });
    points.push({ t: t - from, a: at(0), b: at(1) });
  }
  return points;
};
