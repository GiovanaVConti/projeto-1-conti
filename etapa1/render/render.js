// Renderiza as vistas com Chromium headless + three.js.
// Uso: node render.js <dir_node_modules_com_three> <dir_etapa1> <arquivo_vistas.json>
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [, , NM, ETAPA, VISTAS] = process.argv;
const tipos = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary' };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const vistas = JSON.parse(fs.readFileSync(VISTAS));
  for (const v of vistas) {
    const page = await b.newPage({ viewport: { width: v.w, height: v.h } });
    page.on('console', m => console.log('  [pagina]', m.text()));
    page.on('pageerror', e => console.log('  [erro]', e.message));
    await page.route('http://atlas.local/**', r => {
      const u = new URL(r.request().url()).pathname;
      let f = u.startsWith('/three/') ? path.join(NM, u) : u.startsWith('/saida/') ? path.join(ETAPA, u) : path.join(ETAPA, 'render', u);
      if (!fs.existsSync(f)) return r.fulfill({ status: 404, body: '' });
      r.fulfill({ status: 200, body: fs.readFileSync(f), contentType: tipos[path.extname(f)] || 'application/octet-stream' });
    });
    const q = new URLSearchParams({ w: v.w, h: v.h, vista: v.vista, legendas: v.legendas ? '1' : '0',
      rotulos: JSON.stringify(v.rotulos || []), fov: v.fov || '', meia: v.meia || '', dist: v.dist || '', titulo: v.titulo || '', subtitulo: v.subtitulo || '', rodape: v.rodape || '' });
    await page.goto('http://atlas.local/cena.html?' + q);
    await page.waitForFunction('window.__pronto === true', null, { timeout: 300000 });
    const png = await page.evaluate('window.__png');
    fs.writeFileSync(path.join(ETAPA, 'saida', v.arquivo), Buffer.from(png.split(',')[1], 'base64'));
    console.log('ok', v.arquivo);
    await page.close();
  }
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
