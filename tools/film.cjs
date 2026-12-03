// Filmstrip of the running playground: node tools/film.cjs out.png "query" frames intervalMs [w h] [js-to-run-after-load]
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const ROOT = path.join(__dirname, '..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png', '.json': 'application/json' };
(async () => {
  const [out, query = '', n = '8', iv = '250', w = '480', h = '760', js = ''] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w + 380, height: +h }, deviceScaleFactor: 1 });
  await p.route('http://demi.local/**', (route) => {
    const rel = decodeURIComponent(new URL(route.request().url()).pathname).replace(/^\/+/, '');
    const file = path.join(ROOT, rel);
    if (!file.startsWith(ROOT) || !fs.existsSync(file)) return route.fulfill({ status: 404, body: 'nf' });
    route.fulfill({ status: 200, body: fs.readFileSync(file), contentType: TYPES[path.extname(file)] || 'application/octet-stream' });
  });
  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://demi.local/index.html?' + query);
  await p.waitForTimeout(900);
  if (js) await p.evaluate(js);
  const dir = out.replace(/\.png$/, '_f');
  fs.mkdirSync(dir, { recursive: true });
  for (let i = 0; i < +n; i++) {
    await p.locator('#stage').screenshot({ path: `${dir}/${String(i).padStart(2, '0')}.png` });
    await p.waitForTimeout(+iv);
  }
  if (errs.length) console.log(errs.join('\n'));
  await b.close();
})();
