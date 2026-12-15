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
const assets = new Set(['/planner-core.js', '/planner-ui.js', '/lib/acta-pendiente.mjs']);
const fixture = { ...snapshot.matches.find(match=>match.pitch_id==='kiko1' && match.phase==='group'),
  status:'live', scoring_mode:'events', home_score:1, away_score:0, home_fair_play:0, away_fair_play:0 };
const liveMatch = snapshot.matches.find(match=>match.pitch_id==='kiko1' && match.phase==='group' && match.kickoff_at.startsWith('2026-12-29'));
Object.assign(liveMatch,{status:'live',home_score:1,away_score:0});
Object.assign(snapshot.matches[0],{status:'finished',home_score:2,away_score:1});
const localIdentity = { admin:'admin-ficticio', field_operator:'operador-ficticio' };
const server = http.createServer(async (request, response) => {
  const url = new URL(request.url, 'http://localhost');
  const { pathname } = url;
  const json = body => {
    response.setHeader('content-type', 'application/json');
    response.end(JSON.stringify(body));
  };
  if (pathname === '/api/publico') {
    json(snapshot);
  } else if (pathname === '/') {
    response.setHeader('content-type', 'text/html; charset=utf-8');
    const page = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
    response.end(page.replace('<script>', '<script>window.TROFEU_SANDBOX=true;window.TROFEU_INTEGRATED=true;window.TROFEU_PERSONAL_LOGIN=true;window.TROFEU_PERSONAL_LOGIN_TRIAL=true;</script><script>'));
  } else if (assets.has(pathname)) {
    response.setHeader('content-type', 'text/javascript');
    response.end(fs.readFileSync(path.join(root, pathname.slice(1))));
  } else if (pathname === '/sandbox/auth/v1/token') {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    const { code } = JSON.parse(Buffer.concat(chunks).toString());
    const role = Object.keys(localIdentity).find(name=>localIdentity[name]===code);
    if (!role) return response.writeHead(401).end();
    json({ access_token:role, user:{ id:localIdentity[role] } });
  } else if (pathname === '/sandbox/auth/v1/logout') {
    response.writeHead(204).end();
  } else if (pathname === '/sandbox/rest/v1/user_roles') {
    const role = request.headers.authorization?.slice(7);
    json([{ role, user_id:localIdentity[role] }]);
  } else if (pathname === '/sandbox/rest/v1/field_assignments') {
    json([{ pitch_id:'kiko1' }]);
  } else if (pathname === '/sandbox/rest/v1/matches') {
    json([snapshot.matches.find(match=>match.id===url.searchParams.get('id')?.slice(3) && match.id!==fixture.id) || fixture]);
  } else if (pathname.endsWith('/can_manage_match')) {
    json(true);
  } else if (pathname.startsWith('/sandbox/rest/v1/') || pathname.startsWith('/api/')) {
    json([]);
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
  const sponsors = page.locator('.sponsor-home');
  const branding = await sponsors.evaluate(block => {
    const titleStyles = [...block.querySelectorAll('h3')].map(heading => {
      const css = getComputedStyle(heading);
      return [css.fontFamily, css.fontSize, css.fontWeight].join('|');
    });
    const logos = [...block.querySelectorAll('img')];
    return {
      titles: titleStyles.length,
      fonts: new Set(titleStyles).size,
      rows: [...block.querySelectorAll(':scope > section:not([hidden]) > .sponsor-row')].map(row=>
        [...row.querySelectorAll('img')].map(logo=>logo.alt)),
      proportional: logos.every(logo => logo.naturalWidth > 0 && Math.abs(logo.getBoundingClientRect().height
        - logo.getBoundingClientRect().width * logo.naturalHeight / logo.naturalWidth) < 1)
    };
  });
  assert.equal(branding.titles,6);
  assert.equal(branding.fonts,1);
  assert.deepEqual(branding.rows, [
    ['fibwi'],
    ['Illes Balears Sostenibles','Govern de les Illes Balears'],
    ['Consell d’Eivissa'],
    ['Ajuntament de Sant Antoni de Portmany','Ajuntament d’Eivissa','Ajuntament de Sant Josep de sa Talaia'],
    ['Air Europa','New Balance Teamsports','Hotel Florencio Ibiza'],
    ['TIRME','Graficlick','Sagalés'],
    ['Grupo Mambo','Punicauto','Focus']
  ]);
  assert(branding.proportional);
  if (output) await sponsors.screenshot({path:path.join(output,`${width}-patrocinadores.jpg`),quality:86,style:'#nav{visibility:hidden}'});
  await screenshot('portada');
  await nav.getByRole('button', {name:'Partidos',exact:true}).click();
  assert(await page.locator('.match-card').count() > 0);
  assert(await page.locator('.match-card .team-crest').count() > 0);
  assert.equal(await page.locator('.stats').isVisible(),false);
  assert.equal(await page.locator('.match-card').count(),140);
  const scope=page.locator('.match-filters');
  await scope.getByRole('button',{name:'29 dic',exact:false}).click();
  await scope.getByRole('combobox',{name:'Categoría',exact:true}).selectOption(liveMatch.category_id);
  await scope.getByRole('combobox',{name:'Equipo',exact:true}).selectOption(liveMatch.home_team_id);
  await scope.getByRole('combobox',{name:'Campo',exact:true}).selectOption('kiko1');
  await scope.getByRole('checkbox',{name:'Solo en directo'}).check();
  const liveCard=page.locator('.result-card');
  assert.equal(await liveCard.count(),1);
  assert.equal(await liveCard.getAttribute('data-match-id'),liveMatch.id);
  assert.match(await liveCard.getByRole('link',{name:'Kiko Serra 1'}).getAttribute('href'),/^https:\/\/www\.google\.com\/maps/);
  assert.equal(await liveCard.getByRole('link').getAttribute('target'),'_blank');
  await screenshot('partidos-filtrados');
  await liveCard.locator('.teamlink').first().click();
  await page.locator('.team-heading').waitFor();
  await page.getByRole('button',{name:'Volver',exact:false}).click();
  assert.equal(await page.locator('.result-card').count(),1);
  await page.getByRole('button',{name:'Restablecer'}).click();
  assert.equal(await page.locator('.result-card').count(),140);
  const ordered=await page.locator('.result-card').evaluateAll(cards=>cards.map(card=>card.querySelector('time').dateTime));
  assert(ordered.every((date,i)=>!i||Date.parse(ordered[i-1])<=Date.parse(date)));
  assert.equal(await page.locator('.match-day-title').count(),3);
  await screenshot('partidos');
  await nav.getByRole('button', {name:'Clasificación',exact:true}).click();
  assert(await page.locator('.standings-scroll table').count() > 0);
  const crest = page.locator('.standings-scroll .team-crest').first();
  assert(await crest.isVisible());
  if (width < 720) {
    const points = page.locator('.standings-scroll th').last();
    assert.equal(await points.evaluate(node => getComputedStyle(node).position), 'sticky');
    const standings = page.locator('.standings-scroll').last();
    await standings.evaluate(node => { node.scrollLeft = node.scrollWidth; });
    const bounds = await standings.boundingBox();
    const cell = await points.boundingBox();
    assert(cell.x >= bounds.x && cell.x + cell.width <= bounds.x + bounds.width + 2);
    await standings.evaluate(node => { node.scrollLeft = 0; });
  }
  await screenshot('clasificacion');
  await nav.getByRole('button', {name:'Más',exact:true}).click();
  await nav.getByRole('button', {name:'Eliminatorias',exact:true}).click();
  assert.equal(await page.locator('.bracket-round').count(), 5);
  await screenshot('eliminatorias');
  await nav.getByRole('button', {name:'Equipos',exact:true}).click();
  await page.locator('.team-directory button').first().click();
  await page.locator('.team-heading').waitFor();
  assert(await page.locator('.team-heading .team-crest').isVisible());
  await screenshot('equipo');
  await page.getByRole('button',{name:'Añadir a favoritos',exact:false}).click();
  await nav.getByRole('button',{name:'Más',exact:true}).click();
  await nav.getByRole('button',{name:'Favoritos',exact:true}).click();
  assert(await page.locator('#content .match .team-crest').count() > 0);
  for (const [locale, labels] of Object.entries({
    ca:['Inici','Partits','Tots els dies'],en:['Home','Matches','All days'],
    pt:['Início','Jogos','Todos os dias'],uz:['Bosh sahifa','O‘yinlar','Barcha kunlar'],
    es:['Inicio','Partidos','Todos los días']
  })) {
    const [home,match,all]=labels;
    await page.locator('#language').selectOption(locale);
    await nav.getByRole('button',{name:home,exact:true}).waitFor();
    await nav.getByRole('button',{name:match,exact:true}).click();
    await page.getByRole('button',{name:all,exact:true}).waitFor();
    assert.equal(await page.locator('html').getAttribute('lang'),locale);
  }
  await nav.getByRole('button', {name:'Inicio',exact:true}).click();
  await nav.getByRole('button',{name:'Más',exact:true}).click();
  await nav.getByRole('button', {name:'Acceso organización'}).click();
  assert(await page.getByLabel('Código personal').isVisible());
  assert(!(await page.getByLabel('Correo electrónico').isVisible()));
  await screenshot('codigo');
  await page.getByRole('button', {name:'Acceso con correo y contraseña'}).click();
  assert(await page.getByLabel('Correo electrónico').isVisible());
  await page.getByRole('button', {name:'Usar código personal'}).click();
  await page.getByLabel('Código personal').fill(localIdentity.field_operator);
  await page.getByRole('button', {name:'Iniciar sesión'}).click();
  await page.getByRole('button', {name:'Actualizar mis partidos'}).waitFor();
  await page.getByRole('button', {name:'Descanso',exact:true}).waitFor();
  await page.locator('.organization').scrollIntoViewIfNeeded();
  await screenshot('operador');
  await page.getByRole('button', {name:'Cerrar sesión'}).click();
  await page.getByLabel('Código personal').fill(localIdentity.admin);
  await page.getByRole('button', {name:'Iniciar sesión'}).click();
  await page.getByRole('heading', {name:'Panel privado'}).waitFor();
  await page.locator('.organization').scrollIntoViewIfNeeded();
  await screenshot('direccion');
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
    await verify(browser,820,1180,output);
    await verify(browser,1440,1000,output);
    console.log('3 recorridos Chromium, 5 idiomas, sin desbordamiento ni errores de JavaScript.');
  } finally {
    if (browser) await browser.close();
    server.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
