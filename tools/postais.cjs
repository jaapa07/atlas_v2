/**
 * A postcard of every place, for the map of the Atlas, the notebooks and the routes: assets/plates/postal/<room>.webp.
 * Run it again when a room changes, with the dev server up (npm run dev):
 *   [PORT=5173] [CHROMIUM=path of the browser] node tools/postais.cjs [k/n] [room …]
 * `k/n` does only one room in every n, to share the work between processes. Then `node tools/plates.mjs`.
 */
const { chromium } = require('playwright'), sharp = require('sharp'), fs = require('fs'), path = require('path');
const OUT = path.join(__dirname, '../assets/plates/postal/'), PORT = process.env.PORT || 5173, args = process.argv.slice(2);
const [k, n] = /^\d+\/\d+$/.test(args[0] ?? '') ? args.shift().split('/').map(Number) : [0, 1];
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch({ executablePath: process.env.CHROMIUM || undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const c = await b.newContext({ viewport: { width: 1280, height: 720 }, locale: 'pt-BR', serviceWorkers: 'block' }), p = await c.newPage();
  p.on('pageerror', (e) => console.log('erro', e.message.slice(0, 200)));
  await p.addInitScript(() => localStorage.setItem('atlas.options', JSON.stringify({ lang: 'pt', quality: 'alta', weather: 1 })));
  await p.goto(`http://localhost:${PORT}/?nointro&noenc`);
  await p.waitForSelector('.menu-title-screen', { timeout: 120000 });
  // no interface, no scenes: only the place
  const rooms = await p.evaluate(async () => {
    const s = document.createElement('style'); s.textContent = '#ui,.weather-toast,.lang-switch{display:none!important}'; document.head.append(s);
    const { ROOMS } = await import('/src/data/rooms.ts'), live = performance.getEntriesByType('resource').map((r) => r.name).filter((n) => n.includes('/src/core/state.ts')).pop(), { game } = await import(live), a = window.atlas, w = a.world;
    w.checkTriggers = w.checkExits = w.rollEvent = () => {}; w.onEnterRoom = async () => {};
    a.G = Object.fromEntries(Object.values(ROOMS).map((r) => [r.id, (r.cam[0] + r.cam[1]) / 2]));
    Object.assign(game.state.flags, { ponte_rua: 1, ponte_clareira: 1 });      // the two bridges over the big holes, already mended
    return Object.keys(ROOMS);
  });
  for (const id of (args.length ? args : rooms).filter((_, i) => i % n === k)) {
    await p.evaluate((id) => {
      const a = window.atlas, w = a.world;
      w.load(id, [a.G[id], 1.5], 1); a.view.scene = w.scene; a.mode = 'world'; a.view.page.visible = false; w.snapCamera();
      for (const q of [w.player, w.buddy, w.rosinha, ...w.enemies.map((e) => e.puppet)]) if (q) q.root.traverse((o) => { o.layers.disableAll(); });
      if (w.rosShade) w.rosShade.layers.disableAll();
      for (const m of w.exitMarks) m.arrows.visible = false;
    }, id);
    await p.waitForTimeout(+(process.env.WAIT || 2200));
    const shot = await p.screenshot({ type: 'png' });
    await sharp(shot).resize({ width: 400, kernel: 'lanczos3' }).sharpen({ sigma: 0.6 }).webp({ quality: 78, effort: 6 }).toFile(`${OUT}${id}.webp`);
    console.log(id);
  }
  await b.close();
})();
