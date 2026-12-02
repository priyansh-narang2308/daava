// Render the README figures (and the YouTube thumbnail) from HTML with headless Chrome at 2x.
// Usage: node docs/assets/readme/src/render.mjs [file.html] [outDir]
// Every <section class="board" id="..."> becomes <outDir>/<id>.png
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const HERE = path.dirname(new URL(import.meta.url).pathname);
const file = path.resolve(process.argv[2] ?? path.join(HERE, 'diagrams.html'));
const outDir = path.resolve(process.argv[3] ?? path.join(HERE, '..'));
const PORT = 9335;
const profile = path.join(HERE, '.chrome-profile');
fs.rmSync(profile, { recursive: true, force: true });
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
  '--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, '--hide-scrollbars',
  '--force-color-profile=srgb', '--no-first-run', '--allow-file-access-from-files', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let wsUrl;
for (let i = 0; i < 60 && !wsUrl; i++) {
  try { wsUrl = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find(p => p.type === 'page')?.webSocketDebuggerUrl; }
  catch { await sleep(200); }
}
const ws = new WebSocket(wsUrl);
await new Promise(r => ws.addEventListener('open', r, { once: true }));
let seq = 0; const pending = new Map();
ws.addEventListener('message', ev => { const m = JSON.parse(ev.data); if (m.id && pending.has(m.id)) {
  const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(new Error(m.error.message)) : p.res(m.result); } });
const send = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; pending.set(id, { res, rej });
  ws.send(JSON.stringify({ id, method, params })); });
const evaluate = async e => (await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })).result.value;

await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1700, height: 1000, deviceScaleFactor: 2, mobile: false });
await send('Page.navigate', { url: 'file://' + file });
await sleep(1500);
await evaluate('document.fonts.ready.then(() => Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => i.onload = i.onerror = r))))');
const boards = await evaluate(`[...document.querySelectorAll('section.board')].map(b => { const r = b.getBoundingClientRect();
  return { id: b.id, x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height }; })`);
for (const b of boards) {
  const r = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true,
    clip: { x: b.x, y: b.y, width: b.w, height: b.h, scale: 1 } });
  fs.writeFileSync(path.join(outDir, `${b.id}.png`), Buffer.from(r.data, 'base64'));
  console.log(`${b.id}.png ${b.w * 2}x${b.h * 2}`);
}
ws.close(); chrome.kill();
await new Promise(r => chrome.once('exit', r));
try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch {}
process.exit(0);
