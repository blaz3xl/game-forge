#!/usr/bin/env node
/**
 * The stage: a character with its weapon doing a clip with its effects, in a browser.
 *   node stage.mjs <project folder> <scene.json, relative to it> [--port 5210]           serves it and prints the address
 *   node stage.mjs <project folder> <scene.json> --film <folder> [--frames 16] [--size 640x480] [--from 0 --to 2]
 * Filming needs playwright (or playwright-core with a Chrome on the machine) in the project or in NODE_PATH; three comes from the project, or from the copy in vendor/.
 */
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { mkdir, readFile, readdir, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, extname, join, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const [root, scene, ...rest] = process.argv.slice(2);
if (!root || !scene) { console.error('node stage.mjs <project folder> <scene.json> [--film folder]'); process.exit(1); }
const opt = (k, d) => { const i = rest.indexOf('--' + k); return i < 0 ? d : rest[i + 1]; };
const project = resolve(root), skill = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const up = (d) => existsSync(join(d, 'node_modules/three')) ? join(d, 'node_modules/three') : dirname(d) === d ? null : up(dirname(d));
const three = opt('three', null) ?? up(project) ?? up(process.cwd()) ?? (existsSync(join(skill, 'vendor/three')) ? join(skill, 'vendor/three') : null);
if (!three) { console.error('three.js is not in this project: npm install three, or --three <its folder>'); process.exit(1); }
const kinds = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png', '.webp': 'image/webp', '.wav': 'audio/wav' };
const places = { project, skill, three };
const server = createServer(async (req, res) => {
  const path = decodeURIComponent(new URL(req.url, 'http://x').pathname), [, first, ...more] = path.split('/'), base = places[first];
  const file = path === '/' ? join(skill, 'assets/effects/stage.html') : base && normalize(join(base, ...more));
  if (!file || (path !== '/' && !file.startsWith(base))) { res.writeHead(404).end(); return; }
  try { const body = await readFile(file); res.writeHead(200, { 'content-type': kinds[extname(file)] ?? 'application/octet-stream', 'cache-control': 'no-store' }).end(body); } catch { res.writeHead(404).end(); }
});
await new Promise((ok) => server.listen(+opt('port', rest.includes('--film') ? 0 : 5210), '127.0.0.1', ok));
const address = `http://127.0.0.1:${server.address().port}/?scene=${encodeURIComponent(scene)}`;
console.log(address);
if (rest.includes('--film')) {
  const need = createRequire(join(project, 'x.js')), pick = () => { for (const n of ['playwright', 'playwright-core']) { try { return need(n); } catch { /* the next */ } } return null; };
  const pw = pick();
  if (!pw) { console.error('no playwright here: open the address above and take the pictures with whatever browser tool there is (window.seek(seconds) stops time)'); process.exit(1); }
  const [width, height] = opt('size', '640x480').split('x').map(Number), out = resolve(opt('film')), many = +opt('frames', 16);
  await mkdir(out, { recursive: true });
  for (const f of await readdir(out)) if (/^\d{3}_[\d.]+\.png$/.test(f)) await rm(join(out, f)); // the film of before would be judged as this one
  const args = ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
  const browser = await pw.chromium.launch({ args }).catch(() => pw.chromium.launch({ args, channel: 'chrome' }));
  try {
    const page = await browser.newPage({ viewport: { width, height } }); page.on('console', (m) => { if (m.type() === 'error') console.error(m.text()); });
    await page.goto(address + '&t=0'); await page.waitForFunction(() => window.ready || window.failed, null, { timeout: 60000 });
    const bad = await page.evaluate(() => window.failed); if (bad) throw new Error(bad);
    const from = +opt('from', 0), to = +opt('to', await page.evaluate(() => window.length));
    for (let i = 0; i < many; i++) {
      const t = from + (to - from) * i / Math.max(1, many - 1);
      await page.evaluate((x) => window.seek(x), t);
      await page.screenshot({ path: join(out, `${String(i).padStart(3, '0')}_${t.toFixed(2)}.png`) });
    }
    console.log(`${many} pictures in ${out}`);
  } finally { await browser.close(); server.close(); }
}
