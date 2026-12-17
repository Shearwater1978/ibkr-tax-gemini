// gui/scripts/record-demo.js
// Records docs/demo.gif: a tour of the portal on the generated sample
// statements. Run it before merging UI changes:  make demo  (or: cd gui && npm run demo)
//
// Needs Docker, ffmpeg and the Electron dev dependency. It never touches your
// own data: the image runs with sample_statements/ mounted read-only, a
// throwaway key, and in-memory database and output folders.
// DEMO_KEEP=1 keeps the raw frames for inspection; DEMO_YEAR picks the year shown.

const { app, BrowserWindow, session } = require('electron');
const { execFileSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const ROOT = path.resolve(__dirname, '..', '..');
// The portal's theme for the recording (light by default); the terminal and browser
// frame drawn around it follow it.
const THEME = process.env.DEMO_THEME === 'dark' ? 'dark' : 'light';
const OUT = path.join(ROOT, 'docs', 'demo.gif');
const IMAGE = 'ibkr-tax-assistant:demo';
const CONTAINER = 'ibkr-tax-demo';
const PORT = process.env.DEMO_PORT || '8011';
const URL = `http://127.0.0.1:${PORT}/`;
const YEAR = process.env.DEMO_YEAR || String(new Date().getFullYear() - 1);
const FPS = 8;
const WIDTH = 1280;
const HEIGHT = 800;
// The PDF part: how many window heights of the report to render, and the share of a
// page kept out of view at its bottom (the footer with the version: 25 mm of 297 mm).
const PDF_SCREENS = 4;
const PDF_FOOTER_SHARE = 25 / 297;
// Height of the drawn browser bar (tabs + address) above the page.
const CHROME_H = 84;
// What a reader would type and see; the demo itself runs on DEMO_PORT.
const SHOWN_URL = 'http://127.0.0.1:8000/';

const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
const run = (cmd, args, opts = {}) => execFileSync(cmd, args, { stdio: 'inherit', ...opts });

function startBackend() {
  run('docker', ['build', '-t', IMAGE, ROOT]);
  try { execFileSync('docker', ['rm', '-f', CONTAINER], { stdio: 'ignore' }); } catch { /* not running */ }
  run('docker', [
    'run', '-d', '--rm', '--name', CONTAINER,
    '-p', `127.0.0.1:${PORT}:8000`,
    '-v', `${path.join(ROOT, 'sample_statements')}:/app/data:ro`,
    '--tmpfs', '/app/db:uid=1000,gid=1000',
    '--tmpfs', '/app/output:uid=1000,gid=1000',
    '-e', 'SQLCIPHER_KEY=demo-only-key',
    IMAGE,
  ]);
  const output = execFileSync('docker', ['exec', CONTAINER, 'python', 'main.py', '--import-data'], { encoding: 'utf8' });
  process.stdout.write(output);
  return output;
}

function stopBackend() {
  try { execFileSync('docker', ['rm', '-f', CONTAINER], { stdio: 'ignore' }); } catch { /* already gone */ }
}

async function waitForHealth() {
  for (let i = 0; i < 60; i++) {
    try {
      const res = await fetch(`${URL}health`);
      if (res.ok) return;
    } catch { /* not up yet */ }
    await wait(500);
  }
  throw new Error('Backend did not become ready');
}

// Captures frames of whichever window is on screen at a fixed rate. `chrome`
// describes the browser bar drawn above the frame (null: the frame is full size).
class Recorder {
  constructor(dir) {
    this.dir = dir;
    this.count = 0;
    this.chrome = null;
    this.segments = [];
    this.win = null;
    this.timer = null;
    this.busy = false;
  }
  start() {
    this.timer = setInterval(async () => {
      if (this.busy || !this.win) return;
      this.busy = true;
      try {
        this.write(await this.win.webContents.capturePage());
      } finally {
        this.busy = false;
      }
    }, 1000 / FPS);
  }
  async stop() {
    clearInterval(this.timer);
    while (this.busy) await wait(20);
  }
  write(image) {
    const key = this.chrome && JSON.stringify(this.chrome);
    const last = this.segments[this.segments.length - 1];
    if (!last || last.key !== key) this.segments.push({ start: this.count, key });
    const frame = image.resize({ width: WIDTH, height: this.chrome ? HEIGHT : HEIGHT + CHROME_H });
    fs.writeFileSync(path.join(this.dir, `f${String(this.count++).padStart(5, '0')}.png`), frame.toPNG());
  }
}

// A drawn pointer, because captured pages do not show the system cursor.
const CURSOR = `
  (() => {
    if (document.getElementById('demoCursor')) return;
    const c = document.createElement('div');
    c.id = 'demoCursor';
    c.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24"><path d="M4 2l16 9-7 2-3 7z" fill="#fff" stroke="#111" stroke-width="1.5"/></svg>';
    c.style.cssText = 'position:fixed;left:-50px;top:-50px;z-index:9999;pointer-events:none;';
    document.body.appendChild(c);
    document.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  })(); 1`;

function tour(win) {
  const js = code => win.webContents.executeJavaScript(code);
  let pos = { x: WIDTH / 2, y: HEIGHT / 2 };

  async function moveTo(x, y, ms = 600) {
    const steps = Math.max(1, Math.round(ms / 30));
    for (let i = 1; i <= steps; i++) {
      const t = i / steps;
      const e = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
      win.webContents.sendInputEvent({
        type: 'mouseMove',
        x: Math.round(pos.x + (x - pos.x) * e),
        y: Math.round(pos.y + (y - pos.y) * e),
      });
      await wait(30);
    }
    pos = { x, y };
  }

  async function center(selector) {
    const r = await js(`(() => { const el = document.querySelector(${JSON.stringify(selector)});
      if (!el) return null; el.scrollIntoView({ block: 'nearest' }); const b = el.getBoundingClientRect();
      return [b.left + b.width / 2, b.top + b.height / 2]; })()`);
    if (!r) throw new Error(`Not found: ${selector}`);
    return r;
  }

  async function click(selector, ms = 600) {
    const [x, y] = await center(selector);
    await moveTo(x, y, ms);
    await wait(150);
    win.webContents.sendInputEvent({ type: 'mouseDown', x: Math.round(x), y: Math.round(y), button: 'left', clickCount: 1 });
    win.webContents.sendInputEvent({ type: 'mouseUp', x: Math.round(x), y: Math.round(y), button: 'left', clickCount: 1 });
  }

  async function scrollBy(dy, ms = 900) {
    const steps = Math.round(ms / 40);
    for (let i = 0; i < steps; i++) {
      await js(`window.scrollBy(0, ${dy / steps}); 1`);
      await wait(40);
    }
  }

  return { js, moveTo, center, click, scrollBy };
}

const LIGHT_TERMINAL = `
  html, body { background: #e9ecf2; } .win { background: #ffffff; box-shadow: 0 20px 60px rgba(16,24,40,.18); }
  .bar { background: #eef0f4; color: #687085; } pre { color: #1d2230; } .c { color: #000; } .o { color: #5b6275; }
  .p, .ok { color: #128458; } a { color: #1673cf; } .caret { background: #1d2230; }`;
const LIGHT_CHROME = `
  html, body { background: #e3e6ec; color: #3b4152; } .tab { color: #5b6275; } .tab.on { background: #fff; color: #1d2230; }
  .bar { background: #fff; border-bottom: 1px solid #e2e5ec; } .nav { color: #8a90a0; }
  .url { background: #f0f2f6; color: #1d2230; } .url span { color: #687085; }`;
const themed = (html, light) => (THEME === 'light' ? html.replace('</style>', `${light}</style>`) : html);

const esc = text => String(text).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const htmlUrl = html => `data:text/html;charset=utf-8,${encodeURIComponent(html)}`;

const TERMINAL = `<!DOCTYPE html><html><head><style>
  html, body { margin: 0; height: 100%; background: #1b1f2a; font: 15px/1.5 Menlo, Consolas, monospace; overflow: hidden; }
  .win { position: absolute; inset: 36px 56px; background: #0f1218; border-radius: 10px;
    box-shadow: 0 20px 60px rgba(0,0,0,.5); display: flex; flex-direction: column; overflow: hidden; }
  .bar { height: 34px; background: #262b36; display: flex; align-items: center; padding: 0 14px; gap: 8px;
    color: #9aa3b2; font: 13px -apple-system, Segoe UI, sans-serif; }
  .dot { width: 12px; height: 12px; border-radius: 50%; } .bar span { margin-left: auto; margin-right: auto; }
  pre { margin: 0; padding: 18px 22px; color: #d6dbe4; white-space: pre-wrap; flex: 1; overflow: hidden;
    display: flex; flex-direction: column; justify-content: flex-end; font: inherit; }
  .p { color: #7ee787; } .c { color: #fff; } .o { color: #9aa3b2; } .ok { color: #7ee787; }
  a { color: #79c0ff; text-decoration: none; } a.hover { text-decoration: underline; }
  .caret { display: inline-block; width: 9px; height: 17px; background: #d6dbe4; vertical-align: text-bottom; }
</style></head><body><div class="win">
  <div class="bar"><i class="dot" style="background:#ff5f57"></i><i class="dot" style="background:#febc2e"></i>
    <i class="dot" style="background:#28c840"></i><span>ibkr-tax-gemini — zsh</span></div>
  <pre id="t"></pre></div>
<script>
  const t = document.getElementById('t');
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const caret = document.createElement('span'); caret.className = 'caret';
  window.prompt$ = () => { const d = document.createElement('div'); d.innerHTML = '<span class="p">➜</span> '; d.appendChild(caret); t.appendChild(d); };
  window.typeCmd = async text => {
    const c = document.createElement('span'); c.className = 'c'; caret.before(c);
    for (const ch of text) { c.textContent += ch; await sleep(45); }
    await sleep(350); caret.remove(); return 1;
  };
  window.out = async (lines, ms) => { for (const l of lines) { const d = document.createElement('div'); d.innerHTML = l || '&nbsp;'; t.appendChild(d); await sleep(ms); } return 1; };
</script></body></html>`;

// The commands a reader runs, from the README, ending on a link to the portal.
async function recordTerminal(rec, importOutput) {
  const win = new BrowserWindow({ show: false, width: WIDTH, height: HEIGHT + CHROME_H, useContentSize: true });
  await win.loadURL(htmlUrl(themed(TERMINAL, LIGHT_TERMINAL)));
  const t = tour(win);
  await t.js(CURSOR);
  const o = text => `<span class="o">${esc(text)}</span>`;
  const step = async (cmd, lines, ms = 90, pause = 500) => {
    await t.js('prompt$(); 1');
    await t.js(`typeCmd(${JSON.stringify(cmd)})`);
    await t.js(`out(${JSON.stringify(lines)}, ${ms})`);
    await wait(pause);
  };
  const imported = importOutput.split('\n').filter(l => l.trim()).map(o);

  rec.chrome = null;
  rec.win = win;
  rec.start();
  await wait(600);
  await step('cp sample_statements/*.csv data/', []);
  await step('make build', [o('[+] Building ibkr-tax-assistant:local'), '<span class="ok">✔</span> ' + o('Image ibkr-tax-assistant:local  Built')], 250);
  await step('make import', imported, 70, 900);
  await step('make up', ['<span class="ok">✔</span> ' + o('Container ibkr-tax-gemini-app-1  Started'),
    `Portal: <a id="link">${SHOWN_URL}</a>`], 300, 700);
  await t.moveTo(...(await t.center('#link')), 900);
  await t.js(`document.getElementById('link').classList.add('hover'); 1`);
  await wait(900);
  await rec.stop();
  win.destroy();
}

function chromeHtml({ tabs, url }) {
  const tabHtml = tabs.map(tab => `<div class="tab${tab.active ? ' on' : ''}"><i></i><b>${esc(tab.title)}</b><s>×</s></div>`).join('');
  return `<!DOCTYPE html><html><head><style>
    html, body { margin: 0; height: ${CHROME_H}px; overflow: hidden; background: #1f232b; font: 12.5px -apple-system, Segoe UI, sans-serif; color: #c9ced8; }
    .tabs { height: 40px; display: flex; align-items: flex-end; padding-left: 84px; position: relative; }
    .dots { position: absolute; left: 16px; top: 15px; display: flex; gap: 8px; } .dots i { width: 12px; height: 12px; border-radius: 50%; }
    .tab { width: 220px; height: 32px; display: flex; align-items: center; gap: 8px; padding: 0 12px; box-sizing: border-box;
      border-radius: 9px 9px 0 0; color: #9aa3b2; }
    .tab.on { background: #2c313c; color: #e8ebf0; }
    .tab i { width: 14px; height: 14px; border-radius: 4px; background: #3b82f6; flex: none; }
    .tab b { font-weight: 400; flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .tab s { text-decoration: none; opacity: .6; }
    .bar { height: ${CHROME_H - 40}px; background: #2c313c; display: flex; align-items: center; gap: 14px; padding: 0 14px; box-sizing: border-box; }
    .nav { color: #8b93a3; font-size: 16px; letter-spacing: 10px; }
    .url { flex: 1; height: 30px; border-radius: 15px; background: #1b1f26; display: flex; align-items: center; padding: 0 14px; font-size: 13.5px; color: #e8ebf0; }
    .url span { color: #8b93a3; }
  </style></head><body>
    <div class="tabs"><div class="dots"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></div>${tabHtml}</div>
    <div class="bar"><div class="nav">← → ↻</div><div class="url">${esc(url.replace(/^(https?:\/\/)/, '')).replace(/^([^/]+)/, '$1<span>') + '</span>'}</div></div>
  </body></html>`;
}

async function renderChrome(key, file) {
  const win = new BrowserWindow({ show: false, width: WIDTH, height: CHROME_H, useContentSize: true });
  await win.loadURL(htmlUrl(themed(chromeHtml(JSON.parse(key)), LIGHT_CHROME)));
  await wait(200);
  const image = await win.webContents.capturePage();
  win.destroy();
  fs.writeFileSync(file, image.resize({ width: WIDTH, height: CHROME_H }).toPNG());
}

// Puts each recorded frame of the browser under its drawn browser bar.
async function composeFrames(rec) {
  const dir = path.join(rec.dir, 'c');
  fs.mkdirSync(dir);
  for (const [i, seg] of rec.segments.entries()) {
    const count = (rec.segments[i + 1]?.start ?? rec.count) - seg.start;
    const name = n => `${String(n).padStart(5, '0')}.png`;
    if (!seg.key) {
      for (let n = seg.start; n < seg.start + count; n++) fs.copyFileSync(path.join(rec.dir, `f${name(n)}`), path.join(dir, `c${name(n)}`));
      continue;
    }
    const bar = path.join(rec.dir, `bar${i}.png`);
    await renderChrome(seg.key, bar);
    run('ffmpeg', [
      '-y', '-loglevel', 'error', '-start_number', String(seg.start), '-i', path.join(rec.dir, 'f%05d.png'), '-i', bar,
      '-frames:v', String(count), '-filter_complex', `[0]pad=${WIDTH}:${HEIGHT + CHROME_H}:0:${CHROME_H}[p];[p][1]overlay=0:0,format=rgb24`,
      '-start_number', String(seg.start), path.join(dir, 'c%05d.png'),
    ]);
  }
  return dir;
}

const shownUrl = url => SHOWN_URL + url.replace(/^https?:\/\/[^/]+\//, '');

async function recordPortal(rec, pdfPath, importOutput) {
  const win = new BrowserWindow({
    show: false, width: WIDTH, height: HEIGHT, useContentSize: true,
    webPreferences: { sandbox: true, contextIsolation: true },
  });
  win.webContents.setZoomFactor(1);
  let tickerTab = null;
  win.webContents.setWindowOpenHandler(({ url }) => {
    tickerTab = new BrowserWindow({
      show: false, width: WIDTH, height: HEIGHT, useContentSize: true,
      webPreferences: { sandbox: true, contextIsolation: true },
    });
    tickerTab.pendingUrl = url;
    return { action: 'deny' };
  });
  // The theme is the portal's own setting, kept in its localStorage.
  await win.loadURL(URL);
  await win.webContents.executeJavaScript(`localStorage.setItem('taxTheme', '${THEME}'); 1`);
  await win.loadURL(URL);
  const t = tour(win);
  await t.js(CURSOR);
  // Stored results and the start-up import settle first.
  for (let i = 0; i < 60; i++) {
    if (await t.js(`!document.getElementById('resultsCard').classList.contains('hidden')
      && !document.getElementById('yearSelect').disabled`)) break;
    await wait(500);
  }
  await t.js(`(() => { const s = document.getElementById('yearSelect'); s.value = '${YEAR}';
    s.dispatchEvent(new Event('change')); })(); 1`);
  await wait(2500);
  const portalTab = { title: win.getTitle() };

  await recordTerminal(rec, importOutput);
  rec.chrome = { tabs: [{ ...portalTab, active: true }], url: SHOWN_URL };
  rec.win = win;
  rec.start();
  await wait(1500);

  // Dashboard: chart hover, scrolling the ticker table, a ticker card.
  const [dx, dy] = await t.center('#donut');
  await t.moveTo(dx + 60, dy - 95, 700); await wait(1200);
  await t.moveTo(dx + 100, dy + 10, 500); await wait(1000);
  await t.moveTo(dx - 95, dy + 40, 600); await wait(1200);
  await t.click('#tickerMore'); await wait(1100);
  await t.click('#tickerMore', 300); await wait(1100);
  await t.js(`document.getElementById('tickerScroll').scrollTo({ top: 0, behavior: 'smooth' }); 1`);
  await wait(700);
  await t.moveTo(...(await t.center('#tickerTable tbody tr:nth-child(2) a.tk')), 600); await wait(1500);

  // The ticker page opens in a new browser tab; show it, then return.
  await t.click('#tickerTable tbody tr:nth-child(2) a.tk', 200);
  for (let i = 0; i < 40 && !tickerTab; i++) await wait(100);
  if (tickerTab) {
    await tickerTab.loadURL(tickerTab.pendingUrl);
    const tab = tour(tickerTab);
    await wait(400);
    rec.chrome = { tabs: [portalTab, { title: tickerTab.getTitle(), active: true }], url: shownUrl(tickerTab.pendingUrl) };
    rec.win = tickerTab;
    await wait(1800);
    await tab.scrollBy(420); await wait(1400);
    rec.chrome = { tabs: [{ ...portalTab, active: true }], url: SHOWN_URL };
    rec.win = win;
    tickerTab.destroy();
    await wait(800);
  }

  // Currency switch.
  await t.moveTo(...(await t.center('#currencySelect')), 600);
  await t.js(`setCurrency('USD'); 1`); await wait(1600);
  await t.js(`setCurrency('PLN'); 1`); await wait(600);

  // Theme switch, there and back.
  await t.click('#themeBtn'); await wait(1300);
  await t.click('#themeBtn', 200); await wait(700);

  // Reports.
  for (const page of ['page-dividends', 'page-analytics', 'page-portfolio']) {
    await t.click('#reportsBtn'); await wait(600);
    await t.click(`.menu-item[data-page="${page}"]`, 400); await wait(1400);
    await t.scrollBy(350); await wait(1000);
    await t.scrollBy(-350, 400); await wait(300);
  }
  await t.click('#pfTable tbody tr'); await wait(1600);

  // Workspace, then the PDF report.
  await t.click('.tab[data-page="page-workspace"]'); await wait(1500);
  await t.click('.tab[data-page="page-dashboard"]'); await wait(900);
  await t.click('#btnPdf'); await wait(300);
  for (let i = 0; i < 120 && !fs.existsSync(pdfPath); i++) await wait(250);
  await wait(1200);
  await rec.stop();
  const title = win.getTitle();
  win.destroy();
  return title;
}

async function recordPdf(rec, pdfPath, portalTitle) {
  // The PDF viewer ignores synthetic wheel events in a hidden window, so render the first
  // pages in one tall window, capture it once and scroll by cropping that image.
  const tall = HEIGHT * PDF_SCREENS;
  const win = new BrowserWindow({
    show: false, width: WIDTH, height: tall, useContentSize: true,
    webPreferences: { plugins: true, partition: 'pdf-view' }, // away from the download handler
  });
  await win.loadURL(`file://${pdfPath}#toolbar=0&navpanes=0&view=FitH`).catch(() => {}); // the viewer can report ERR_FAILED and still render
  await wait(3000);
  const page = await win.webContents.capturePage();
  win.destroy();
  // Opened from the browser's downloads, next to the portal tab.
  const name = path.basename(fs.readFileSync(`${pdfPath}.name`, 'utf8'));
  rec.chrome = { tabs: [{ title: portalTitle }, { title: name, active: true }], url: `file:///Users/demo/Downloads/${name}` };
  const scale = page.getSize().width / WIDTH;
  const shot = y => rec.write(page.crop({ x: 0, y: Math.round(y * scale), width: page.getSize().width, height: Math.round(HEIGHT * scale) }));
  const hold = (y, seconds) => { for (let i = 0; i < seconds * FPS; i++) shot(y); };
  const glide = (from, to, seconds) => {
    const steps = Math.round(seconds * FPS);
    for (let i = 1; i <= steps; i++) {
      const t = i / steps;
      shot(from + (to - from) * (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2));
    }
  };
  // Each page is shown above its footer, which carries the app version, so the GIF
  // does not go stale with every release. Pages are found as white runs in the
  // left page margin; between pages the view cuts instead of scrolling past a footer.
  const pages = pdfPages(page).map(p => ({ top: p.top / scale, bottom: p.bottom / scale, whole: p.whole }));
  if (!pages.length) throw new Error('No PDF pages found in the capture');
  for (const [i, p] of pages.entries()) {
    const visible = p.whole ? p.bottom - (p.bottom - p.top) * PDF_FOOTER_SHARE : p.bottom;
    const last = Math.max(p.top, visible - HEIGHT);
    hold(p.top, i ? 1.2 : 2);
    // The first page is the title page: its top is all there is to see.
    if (i && last - p.top > 40) {
      glide(p.top, last, 1.2);
      hold(last, 1.6);
    }
  }
}

// Page spans (device pixels) of a captured PDF view: runs of white in the left margin.
function pdfPages(image) {
  const { width, height } = image.getSize();
  const bitmap = image.toBitmap(); // BGRA
  const x = Math.round(width * 0.03);
  const white = y => {
    const i = (y * width + x) * 4;
    return bitmap[i] > 235 && bitmap[i + 1] > 235 && bitmap[i + 2] > 235;
  };
  const spans = [];
  let start = null;
  for (let y = 0; y <= height; y++) {
    if (y < height && white(y)) {
      if (start === null) start = y;
    } else if (start !== null) {
      if (y - start > 300) spans.push({ top: start, bottom: y, whole: y < height });
      start = null;
    }
  }
  return spans;
}

function encodeGif(dir) {
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  run('ffmpeg', [
    '-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(dir, 'c%05d.png'),
    '-vf', 'scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=112:stats_mode=diff[p];'
      + '[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle',
    '-loop', '0', OUT,
  ]);
  const kb = Math.round(fs.statSync(OUT).size / 1024);
  console.log(`Wrote ${path.relative(ROOT, OUT)} (${kb} KB)`);
  if (kb > 5000) throw new Error('demo.gif is larger than the 5 MB limit');
}

// The script closes its own windows between scenes; do not quit when that happens.
app.on('window-all-closed', () => {});

app.whenReady().then(async () => {
  const frames = fs.mkdtempSync(path.join(os.tmpdir(), 'ibkr-demo-'));
  const pdfPath = path.join(frames, 'report.pdf');
  session.defaultSession.on('will-download', (_event, item) => {
    const partial = `${pdfPath}.part`;
    item.setSavePath(partial);
    fs.writeFileSync(`${pdfPath}.name`, item.getFilename());
    item.once('done', (_e, state) => { if (state === 'completed') fs.renameSync(partial, pdfPath); });
  });
  let code = 0;
  try {
    const importOutput = startBackend();
    await waitForHealth();
    const rec = new Recorder(frames);
    const portalTitle = await recordPortal(rec, pdfPath, importOutput);
    await recordPdf(rec, pdfPath, portalTitle);
    encodeGif(await composeFrames(rec));
  } catch (err) {
    console.error(err);
    code = 1;
  } finally {
    stopBackend();
    if (process.env.DEMO_KEEP) console.log(`Frames kept in ${frames}`); else fs.rmSync(frames, { recursive: true, force: true });
    app.exit(code);
  }
});
