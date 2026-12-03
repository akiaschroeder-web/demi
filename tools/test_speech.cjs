// Headless check: lip sync drives the mouth, then returns to idle. node tools/test_speech.cjs
const { chromium } = require('playwright');
const path = require('path'), fs = require('fs');
const ROOT = path.join(__dirname, '..');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1000, height: 800 } });
  await p.route('http://demi.local/**', (r) => {
    const f = path.join(ROOT, decodeURIComponent(new URL(r.request().url()).pathname));
    if (!fs.existsSync(f)) return r.fulfill({ status: 404, body: '' });
    r.fulfill({ body: fs.readFileSync(f), contentType: f.endsWith('.js') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : 'image/png' });
  });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://demi.local/index.html');
  await p.waitForFunction(() => window.demi);
  await p.evaluate(() => window.demi.beh.speak('Hello there, I am Demi. Your room is ready!', { voice: false }));
  const samples = [];
  for (let i = 0; i < 30; i++) { samples.push(await p.evaluate(() => [window.demi.beh.state, +window.demi.P.Mouth_Open.toFixed(2), window.demi.rig.nodes.mouth.meta.state.sprite])); await p.waitForTimeout(100); }
  await p.waitForTimeout(2500);
  const end = await p.evaluate(() => [window.demi.beh.state, +window.demi.P.Mouth_Open.toFixed(2)]);
  const opens = samples.map(s => s[1]);
  console.log('mouth open range', Math.min(...opens), Math.max(...opens), 'distinct sprites', new Set(samples.map(s => s[2])).size);
  console.log('during:', samples[5][0], ' after:', end, ' errors:', errs.length ? errs : 'none');
  for (const st of ['idle','activated','listening','thinking','processing','speaking','explaining','presenting','confirming','success','error','apologizing','surprised','unimpressed','waiting','sleepy','sleeping','waking','farewell'])
    await p.evaluate(s => window.demi.beh.setState(s), st), await p.waitForTimeout(60);
  console.log('cycled all states, errors:', errs.length);
  await b.close();
})();
