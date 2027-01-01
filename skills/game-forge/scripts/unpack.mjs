#!/usr/bin/env node
/**
 * Opens clips packed with meshopt (Mesh2Motion's are): the forge reads plain .glb files.
 *   node unpack.mjs <folder of the bank's clips> <out folder> <clip>...      (without clips: all of them)
 * Needs nothing installed: the decoder of meshoptimizer travels with the skill.
 */
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { MeshoptDecoder } from '../vendor/three/examples/jsm/libs/meshopt_decoder.module.js';

const [from, to, ...asked] = process.argv.slice(2);
if (!from || !to) { console.error('node unpack.mjs <folder of clips> <out folder> [clip...]'); process.exit(1); }
const names = asked.length ? asked.map((x) => basename(x, '.glb')) : readdirSync(from).filter((x) => x.endsWith('.glb')).map((x) => basename(x, '.glb'));
await MeshoptDecoder.ready;
mkdirSync(to, { recursive: true });
for (const name of names) {
  const file = join(from, `${name}.glb`);
  if (!existsSync(file)) { console.error(`${file} is not there`); process.exitCode = 1; continue; }
  const raw = readFileSync(file), wide = raw.readUInt32LE(12), doc = JSON.parse(raw.toString('utf8', 20, 20 + wide)), packed = raw.subarray(28 + wide), out = [];
  let at = 0;
  for (const view of doc.bufferViews) {
    const m = view.extensions?.EXT_meshopt_compression, bytes = new Uint8Array(view.byteLength);
    if (m) MeshoptDecoder.decodeGltfBuffer(bytes, m.count, m.byteStride, packed.subarray(m.byteOffset ?? 0, (m.byteOffset ?? 0) + m.byteLength), m.mode, m.filter ?? 'NONE');
    else bytes.set(packed.subarray(view.byteOffset ?? 0, (view.byteOffset ?? 0) + view.byteLength));
    delete view.extensions;
    Object.assign(view, { buffer: 0, byteOffset: at });
    out.push(bytes, new Uint8Array(-bytes.length & 3));
    at += bytes.length + (-bytes.length & 3);
  }
  doc.buffers = [{ byteLength: at }];
  for (const k of ['extensionsUsed', 'extensionsRequired']) { doc[k] = doc[k]?.filter((x) => x !== 'EXT_meshopt_compression'); if (!doc[k]?.length) delete doc[k]; }
  let text = JSON.stringify(doc); while (Buffer.byteLength(text) % 4) text += ' ';
  const json = Buffer.from(text), head = Buffer.alloc(20), mid = Buffer.alloc(8);
  head.write('glTF'); [2, 28 + json.length + at, json.length, 0x4E4F534A].forEach((x, i) => head.writeUInt32LE(x, 4 + i * 4));
  mid.writeUInt32LE(at, 0); mid.writeUInt32LE(0x004E4942, 4);
  writeFileSync(join(to, `${name}.glb`), Buffer.concat([head, json, mid, ...out]));
  console.log(join(to, `${name}.glb`));
}
