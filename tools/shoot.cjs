// Screenshot the playground stage for visual checks (no web server needed:
// requests to http://demi.local/ are answered from the demi/ folder on disk).
// usage: node tools/shoot.js out.png "query-string" [stageWidth stageHeight]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const ROOT = path.join(__dirname, '..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png', '.json': 'application/json' };
(async () => {
  const [out, query = '', w = '600', h = '900'] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +w + 380, height: +h }, deviceScaleFactor: 1 });
  await p.route('http://demi.local/**', (route) => {
    const rel = decodeURIComponent(new URL(route.request().url()).pathname).replace(/^\/+/, '');
    const file = path.join(ROOT, rel);
    if (!file.startsWith(ROOT) || !fs.existsSync(file)) return route.fulfill({ status: 404, body: 'nf' });
    route.fulfill({ status: 200, body: fs.readFileSync(file), contentType: TYPES[path.extname(file)] || 'application/octet-stream' });
  });
  const errs = [];
  p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.text()); });
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://demi.local/index.html?' + query);
  await p.waitForTimeout(+(process.env.WAIT || 1200));
  await p.locator('#stage').screenshot({ path: out });
  if (errs.length) console.log(errs.join('\n'));
  await b.close();
})();
