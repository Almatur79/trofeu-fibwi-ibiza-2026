const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '..');
const demo = require('../docs/certificacion/calendario-oficial/integracion.json');
const snapshot = {
  categories: Object.values(demo.categorias),
  teams: demo.equipos,
  matches: demo.partidos.map(match => ({
    ...match, status: 'scheduled', home_score: null, away_score: null
  })),
  venues: [],
  pitches: demo.campos.map(field => ({
    id: field.id_ensayo, name: field.etiqueta, venue_id: field.venue_id_ensayo, formats: [7]
  })),
  groups: [],
  matchCount: demo.partidos.length
};
const assets = new Set(['/planner-core.js', '/planner-ui.js']);
const server = http.createServer((request, response) => {
  const { pathname } = new URL(request.url, 'http://localhost');
  if (pathname === '/api/publico') {
    response.setHeader('content-type', 'application/json');
    response.end(JSON.stringify(snapshot));
  } else if (pathname === '/') {
    response.setHeader('content-type', 'text/html; charset=utf-8');
    const page = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
    response.end(page.replace('<script>', '<script>window.TROFEU_SANDBOX=true;window.TROFEU_INTEGRATED=true;window.TROFEU_PERSONAL_LOGIN=true;</script><script>'));
  } else if (assets.has(pathname)) {
    response.setHeader('content-type', 'text/javascript');
    response.end(fs.readFileSync(path.join(root, pathname.slice(1))));
  } else {
    response.writeHead(404).end();
  }
});

async function verify(browser, width, height, output) {
  const page = await browser.newPage({ viewport: { width, height }, isMobile: width < 720, hasTouch: width < 720 });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/*', route => route.request().url().startsWith('http://127.0.0.1:') ? route.continue() : route.abort());
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await page.waitForFunction(() => document.querySelector('#total-matches').textContent === '140');
  const nav = page.locator('#nav');
  const screenshot = async label => {
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    if (output) await page.screenshot({path:path.join(output,`${width}-${label}.jpg`), quality:86});
  };
  assert.equal(await nav.evaluate(node => getComputedStyle(node).position), width < 720 ? 'fixed' : 'static');
  await screenshot('portada');
  await nav.getByRole('button', {name:'Partidos',exact:true}).click();
  assert(await page.locator('.match-card').count() > 0);
  await screenshot('partidos');
  await nav.getByRole('button', {name:'Clasificación',exact:true}).click();
  assert(await page.locator('.standings-scroll table').count() > 0);
  await screenshot('clasificacion');
  await nav.getByRole('button', {name:'Más',exact:true}).click();
  await nav.getByRole('button', {name:'Eliminatorias',exact:true}).click();
  assert.equal(await page.locator('.bracket-round').count(), 5);
  await screenshot('eliminatorias');
  await nav.getByRole('button', {name:'Equipos',exact:true}).click();
  await page.locator('.team-directory button').first().click();
  await page.locator('.team-heading').waitFor();
  await screenshot('equipo');
  for (const [locale, word] of Object.entries({ca:'Inici',en:'Home',pt:'Início',uz:'Bosh sahifa',es:'Inicio'})) {
    await page.locator('#language').selectOption(locale);
    await nav.getByRole('button', {name:word,exact:true}).waitFor();
  }
  await nav.getByRole('button', {name:'Inicio',exact:true}).click();
  await page.getByRole('button', {name:'Acceso organización'}).click();
  assert(await page.getByLabel('Código personal').isVisible());
  assert(!(await page.getByLabel('Correo electrónico').isVisible()));
  await screenshot('codigo');
  await page.getByRole('button', {name:'Acceso de superadministración y otros perfiles'}).click();
  assert(await page.getByLabel('Correo electrónico').isVisible());
  assert.deepEqual(errors,[]);
  await page.close();
}

(async () => {
  const output = process.argv[2];
  if (output) fs.mkdirSync(output, {recursive:true});
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  let browser;
  try {
    browser = await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium'});
    await verify(browser,390,844,output);
    await verify(browser,1440,1000,output);
    console.log('2 recorridos Chromium, 5 idiomas, sin desbordamiento ni errores de JavaScript.');
  } finally {
    if (browser) await browser.close();
    server.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
