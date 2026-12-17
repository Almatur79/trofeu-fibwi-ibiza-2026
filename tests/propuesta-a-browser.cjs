const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { chromium, webkit } = require('playwright');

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
    id: field.id_ensayo, name: ({'Can Cantó':'Can Cantó · F11','Portmany':'Sant Antoni','Putxet 1':'Es Putxet 1','Putxet 2':'Es Putxet 2','Sant Josep':'Sant Josep · F11'})[field.etiqueta]||field.etiqueta, venue_id: field.venue_id_ensayo, formats: [7]
  })),
  groups: [],
  matchCount: demo.partidos.length
};
const assets = new Set(['/planner-core.js', '/planner-ui.js', '/lib/acta-pendiente.mjs', '/lib/actualizacion-publica.mjs', '/lib/kit-image.mjs', '/planificador/interfaz.js']);
const fixture = { ...snapshot.matches.find(match=>match.pitch_id==='kiko1' && match.phase==='group'),
  status:'live', scoring_mode:'events', home_score:1, away_score:0, home_fair_play:0, away_fair_play:0 };
const liveMatch = snapshot.matches.find(match=>match.pitch_id==='kiko1' && match.phase==='group' && match.category_id==='u10');
Object.assign(liveMatch,{status:'live',home_score:1,away_score:0});
Object.assign(snapshot.matches[0],{status:'finished',home_score:2,away_score:1});
const u9 = snapshot.teams.filter(team=>team.category_id==='u9');
for(const match of snapshot.matches.filter(match=>match.category_id==='u9' && match.phase==='group')){
  const homeWins=u9.findIndex(team=>team.id===match.home_team_id)<u9.findIndex(team=>team.id===match.away_team_id);
  Object.assign(match,{status:'finished',home_score:homeWins?2:0,away_score:homeWins?0:2,home_fair_play:0,away_fair_play:0});
}
snapshot.groups.push({category:'u9',group:'A',complete:true,confirmed:true,
  order:u9.map(team=>team.id),unresolved:[]});
const u11 = snapshot.teams.filter(team=>team.category_id==='u11');
for(const match of snapshot.matches.filter(match=>match.category_id==='u11' && match.phase==='group')){
  const homeWins=u11.findIndex(team=>team.id===match.home_team_id)<u11.findIndex(team=>team.id===match.away_team_id);
  Object.assign(match,{status:'finished',home_score:homeWins?2:0,away_score:homeWins?0:2,home_fair_play:0,away_fair_play:0});
}
snapshot.u11Second={status:'automatic',group:'B',team:u11.filter(team=>team.group_name==='B')[1].id,
  criterion:'gd',candidates:[]};
const demoSquadTeam=u9.find(team=>team.name==='PE Sant Jordi');
const demoNext=snapshot.matches.find(match=>match.id==='u9-sf2');
Object.assign(demoNext,{home_team_id:demoSquadTeam.id,away_team_id:u9[2].id});
const localIdentity = { admin:'admin-ficticio', field_operator:'operador-ficticio' };
const kits = new Map(), incidents = [], rulings = [], starts = [];
const readBody = async request=>{
  const chunks=[];
  for await (const chunk of request) chunks.push(chunk);
  return JSON.parse(Buffer.concat(chunks).toString());
};
const server = http.createServer(async (request, response) => {
  const url = new URL(request.url, 'http://localhost');
  const { pathname } = url;
  const json = body => {
    response.setHeader('content-type', 'application/json');
    response.end(JSON.stringify(body));
  };
  if (pathname === '/api/publico') {
    json(snapshot);
  } else if (pathname === '/api/plantilla-publicada') {
    json({players:[{shirt_number:7,full_name:'Jugador ficticio autorizado'}],
      coaches:[{full_name:'Técnico ficticio autorizado',role:'Entrenador'}]});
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
    json(request.headers.authorization==='Bearer field_operator'?[{ pitch_id:'kiko1' }]:snapshot.pitches.map((p,i)=>({pitch_id:p.id,user_id:'id-interno-'+i})));
  } else if (pathname === '/sandbox/rest/v1/matches') {
    if(request.method==='PATCH'){starts.push(await readBody(request));return json([{}]);}
    const match=snapshot.matches.find(match=>match.id===url.searchParams.get('id')?.slice(3) && match.id!==fixture.id) || fixture;
    json([{scoring_mode:'manual',updated_at:'2026-12-15T12:00:00Z',...match,...(match.id==='oficial-083'?{status:'scheduled',home_score:null,away_score:null}:{})}]);
  } else if (pathname === '/api/planificador/meta') {
    json({fields:snapshot.pitches.map(p=>({id:p.id,label:p.name,site:p.venue_id})),
      sites:{},categories:snapshot.categories,matches:{}});
  } else if (pathname === '/api/planificador/state') {
    json({book:{},locks:[],closures:[],conflicts:[],edit:false,sporting:false});
  } else if (pathname === '/api/equipaciones') {
    if(request.method==='POST'){
      const body=await readBody(request);
      kits.set(body.team,{...kits.get(body.team),...body,revision:String((Number(body.revision)||0)+1)});
      return json(kits.get(body.team));
    }
    json(kits.get(url.searchParams.get('team'))||{home_kit_url:null,away_kit_url:null,revision:null});
  } else if (pathname === '/api/organizacion/incidencias') {
    if(request.method==='POST'){
      const body=await readBody(request);incidents.push({...body,starts:body.start,ends:body.end});
      return json({id:incidents.length});
    }
    json(incidents);
  } else if (pathname.endsWith('/adjudicate_match')) {
    rulings.push(await readBody(request));json({});
  } else if (pathname.endsWith('/can_manage_match')) {
    json(true);
  } else if (pathname.startsWith('/sandbox/rest/v1/') || pathname.startsWith('/api/')) {
    json([]);
  } else {
    response.writeHead(404).end();
  }
});

async function enterWelcome(page){
  const welcome=page.locator('#tournament-welcome');
  if(await welcome.isVisible())await welcome.locator('.welcome-enter').click();
}
async function verify(browser, width, height, output) {
  const page = await browser.newPage({ viewport: { width, height }, isMobile: width < 720, hasTouch: width < 720 });
  page.setDefaultTimeout(9000);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/*', route => route.request().url().startsWith('http://127.0.0.1:') ? route.continue() : route.abort());
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await enterWelcome(page);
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
  await page.evaluate(()=>window.scrollTo(0,0));
  await screenshot('portada');
  await nav.getByRole('button', {name:'Partidos',exact:true}).click();
  assert(await page.locator('.match-card').count() > 0);
  assert(await page.locator('.match-card .team-crest').count() > 0);
  assert.equal(await page.locator('.stats').isVisible(),false);
  assert.equal(await page.locator('.match-card').count(),140);
  const scope=page.locator('.match-filters');
  const assertFields=async select=>{
    assert.deepEqual((await select.locator('option').allTextContents()).filter(name=>
      snapshot.pitches.some(p=>p.name===name)).sort(),snapshot.pitches.map(p=>p.name).sort());
    const options=await select.locator('option').count();
    assert.equal(options,9+(await select.locator('option[value=""]').count()));
  };
  await assertFields(scope.getByRole('combobox',{name:'Campo',exact:true}));
  await scope.getByRole('button',{name:'27 dic',exact:false}).click();
  await scope.getByRole('combobox',{name:'Categoría',exact:true}).selectOption(liveMatch.category_id);
  await scope.getByRole('combobox',{name:'Equipo',exact:true}).selectOption(liveMatch.home_team_id);
  await scope.getByRole('combobox',{name:'Campo',exact:true}).selectOption('kiko1');
  await scope.getByRole('checkbox',{name:'Solo en directo'}).check();
  const liveCard=page.locator('.result-card');
  assert.equal(await liveCard.count(),1);
  assert.equal(await liveCard.getAttribute('data-match-id'),liveMatch.id);
  assert.match(await liveCard.getByRole('link',{name:'Kiko Serra 1'}).getAttribute('href'),/^https:\/\/(?:www\.google\.com\/maps|maps\.app\.goo\.gl\/)/);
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
  const classification = page.locator('.standings-group');
  assert.equal(await classification.locator('[data-qualification="confirmed"]').count(),4);
  assert.equal(await classification.locator('table').first().locator('thead th').count(),8);
  assert(await classification.locator('table').first().evaluate(table=>table.scrollWidth<=table.clientWidth+1));
  assert.equal(await classification.locator('table').first().locator('thead th').last().textContent(),'Pts');
  await classification.getByText('Ver estadísticas completas',{exact:true}).click();
  assert(await classification.locator('.standings-extra').isVisible());
  assert.equal(await classification.locator('.standings-extra thead th').count(),4);
  await classification.getByText('Ver estadísticas completas',{exact:true}).click();
  assert(!(await page.locator('.hero-action').isVisible()));
  await screenshot('clasificacion');
  for(const [index,category] of snapshot.categories.entries()){
    await page.locator('#cat').selectOption(String(index));
    const groups = new Set(snapshot.teams.filter(team=>team.category_id===category.id).map(team=>team.group_name));
    assert.equal(await classification.count(),groups.size);
    for(const table of await classification.locator('.standings-scroll:not(.standings-extra) table').all()){
      assert(await table.evaluate(el=>el.scrollWidth<=el.clientWidth+1));
    }
  }
  await page.locator('#cat').selectOption('2');
  assert.equal(await classification.locator('[data-qualification="provisional"]').count(),4);
  assert.equal(await classification.locator('[data-qualification="confirmed"]').count(),0);
  await page.locator('#cat').selectOption('1');
  assert.equal(await classification.locator('tbody tr[data-qualification]').count(),0);
  assert.equal(await classification.locator('tbody tr').first().locator('td').first().textContent(),'–');
  await page.locator('#cat').selectOption('0');

  await nav.getByRole('button', {name:'Más',exact:true}).click();
  await page.locator('.more-screen').getByRole('button', {name:/^Eliminatorias/}).click();
  assert.equal(await page.locator('.knockout-semifinals article').count(),2);
  assert.equal(await page.locator('.grand-final').count(),1);
  assert(await page.getByText('Ganador semifinal 1',{exact:true}).isVisible());
  assert(await page.getByText('Perdedor semifinal 2',{exact:true}).isVisible());
  assert(await page.getByText('Tercer y cuarto puesto',{exact:true}).isVisible());
  assert.equal(await page.locator('.champion').count(),0);
  for(const [index,category] of snapshot.categories.entries()){
    await page.locator('#cat').selectOption(String(index));
    const matches=snapshot.matches.filter(m=>m.category_id===category.id);
    assert.equal(await page.locator('.knockout-semifinals article').count(),matches.filter(m=>m.phase==='semifinal').length);
    const consolation=matches.filter(m=>m.phase==='consolation');
    assert.equal(await page.locator('.knockout details').count(),consolation.length?1:0);
    if(consolation.length){
      await page.getByText('Partidos de consolación',{exact:true}).click();
      assert.equal(await page.locator('.knockout details article:visible').count(),consolation.length);
    }
  }
  await page.locator('#cat').selectOption('0');
  await page.evaluate(()=>window.scrollTo(0,0));
  await screenshot('eliminatorias');
  await nav.getByRole('button', {name:'Equipos',exact:true}).click();
  let totalTeams=0;
  for(const [index,category] of snapshot.categories.entries()){
    await page.locator('#cat').selectOption(String(index));
    const teams=snapshot.teams.filter(team=>team.category_id===category.id);
    assert.equal(await page.locator('.team-card').count(),teams.length);
    totalTeams+=teams.length;
  }
  assert.equal(totalTeams,51);
  await page.locator('#cat').selectOption('0');
  await screenshot('equipos');
  const search=page.getByRole('searchbox',{name:'Buscar equipo'});
  await search.fill('Sant Jordi');
  assert.equal(await page.locator('.team-card').count(),1);
  await page.locator('.team-directory .teamlink').first().click();
  await page.locator('.team-heading').waitFor();
  assert(await page.locator('.team-profile-heading .team-crest').isVisible());
  assert.equal(await page.locator('.team-metrics strong').count(),4);
  assert.equal(await page.locator('.team-metrics strong').nth(1).textContent(),'4');
  await page.getByText('Próximo partido',{exact:true}).waitFor();
  assert(await page.locator('.result-card .match-location').first().isVisible());

  await screenshot('equipo');
  await page.locator('.team-tabs').getByRole('button',{name:'Plantilla'}).click();
  await page.getByText('Jugador ficticio autorizado',{exact:true}).waitFor();
  await page.getByText('Técnico ficticio autorizado',{exact:false}).waitFor();
  const changed=snapshot.matches.find(match=>match.phase==='group'&&
    [match.home_team_id,match.away_team_id].includes(demoSquadTeam.id));
  const update=snapshot.matches.map(match=>match.id===changed.id?{...match,status:'live'}:match);
  const updatedSnapshot=route=>route.fulfill({json:{...snapshot,matches:update}});
  await page.route('**/api/publico',updatedSnapshot);
  await page.evaluate(()=>window.dispatchEvent(new CustomEvent('trofeu-planner-published',{detail:{}})));
  await page.waitForFunction(()=>document.querySelectorAll('.team-metrics strong')[1]?.textContent==='3');
  assert.equal(await page.locator('.team-tabs [aria-pressed=true]').textContent(),'Plantilla');
  await page.unroute('**/api/publico',updatedSnapshot);

  await page.locator('.team-tabs').getByRole('button',{name:'Partidos'}).click();
  assert(await page.locator('.result-card .match-location').first().isVisible());
  await page.getByRole('button',{name:'Añadir a favoritos',exact:false}).click();
  await page.getByRole('button',{name:'Volver',exact:false}).click();
  assert.equal(await page.locator('#cat').inputValue(),'0');
  assert.equal(await search.inputValue(),'Sant Jordi');
  await search.fill('');
  await page.locator('#cat').selectOption('1');
  await page.locator('.team-card .team-favourite').first().click();
  await page.reload();
  await page.waitForFunction(()=>document.querySelector('#total-matches').textContent==='140');
  await nav.getByRole('button',{name:'Más',exact:true}).click();
  await page.locator('.more-screen').getByRole('button',{name:/^Favoritos/}).click();
  assert.equal(await page.locator('#content .panel>h2').count(),2);
  assert(await page.locator('#content .match .team-crest').count() > 0);
  for (const [locale, labels] of Object.entries({
    ca:['Inici','Partits','Tots els dies','Mostra les estadístiques completes','Més','Eliminatòries','Gran final','Cerca equip'],en:['Home','Matches','All days','View full statistics','More','Knockout stage','Grand final','Find a team'],
    pt:['Início','Jogos','Todos os dias','Ver estatísticas completas','Mais','Eliminatórias','Grande final','Procurar equipa'],uz:['Bosh sahifa','O‘yinlar','Barcha kunlar','To‘liq statistikani ko‘rish','Yana','Pley-off','Katta final','Jamoani qidirish'],
    es:['Inicio','Partidos','Todos los días','Ver estadísticas completas','Más','Eliminatorias','Gran final','Buscar equipo']
  })) {
    const [home,match,all,statistics,more,bracket,final,searchName]=labels;
    await page.locator('#language').selectOption(locale);
    await nav.getByRole('button',{name:home,exact:true}).waitFor();
    await nav.getByRole('button',{name:match,exact:true}).click();
    await page.getByRole('button',{name:all,exact:true}).waitFor();
    assert.equal(await page.locator('html').getAttribute('lang'),locale);
    await nav.locator(':scope > button').nth(2).click();
    await page.getByText(statistics,{exact:true}).first().waitFor();
    await nav.getByRole('button',{name:more,exact:true}).click();
    await page.locator('.more-screen .more-option').filter({hasText:bracket}).click();
    assert.equal(await page.locator('.grand-final h3').textContent(),final);
    await nav.locator(':scope > button').nth(3).click();
    await page.getByRole('searchbox',{name:searchName}).waitFor();
  }
  await nav.getByRole('button', {name:'Inicio',exact:true}).click();
  await nav.getByRole('button',{name:'Más',exact:true}).click();
  await page.locator('.more-screen').getByRole('button', {name:'Acceso organización'}).click();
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
  assert(!await page.locator('footer').isVisible());
  const privateNav=page.locator('.private-nav');
  assert.deepEqual(await privateNav.locator('button').allTextContents(),[
    'Control de competición','Clasificaciones y eliminatorias','Responsables de campo',
    'Incidencias de campo','Equipaciones','Comité de competición'
  ]);
  assert(await page.getByRole('button',{name:'Planificador',exact:true}).isVisible());
  await page.getByRole('button',{name:'Planificador',exact:true}).click();
  await page.locator('.planner-filters').waitFor();
  await assertFields(page.locator('.planner-filters select').nth(2));
  const filter=page.locator('.private-filters:visible');
  await assertFields(filter.getByRole('combobox',{name:'Campo',exact:true}));
  await filter.getByRole('combobox',{name:'Día',exact:true}).selectOption('2026-12-29');
  await filter.getByRole('combobox',{name:'Categoría',exact:true}).selectOption('u11');
  await filter.getByRole('combobox',{name:'Campo',exact:true}).selectOption('kiko1');
  const list=page.getByLabel('Partido para gestionar en directo');
  const date=id=>Date.parse(snapshot.matches.find(m=>m.id===id).kickoff_at);
  const kiko1=await list.locator('option').evaluateAll(options=>options.map(o=>o.value));
  assert(kiko1.length>0&&kiko1.every((id,i)=>i===0||date(kiko1[i-1])<=date(id)));
  await filter.getByRole('combobox',{name:'Campo',exact:true}).selectOption('kiko2');
  const kiko2=await list.locator('option').evaluateAll(options=>options.map(o=>o.value));
  assert(kiko2.length>0&&kiko2.every(id=>!kiko1.includes(id)));
  await filter.getByRole('combobox',{name:'Campo',exact:true}).selectOption('kiko1');
  const visible=page.locator('.private-section:visible');
  const screenshotSection=async name=>{
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    if(output)await visible.screenshot({path:path.join(output,width+'-admin-'+name+'.jpg'),quality:86,style:'#nav{visibility:hidden}'});
  };
  const open=async name=>{
    await privateNav.getByRole('button',{name,exact:true}).click();
    assert.equal(await visible.count(),1);
  };
  const clickConfirm=async(button,accept,message)=>{
    await Promise.all([page.waitForEvent('dialog').then(async dialog=>{
      assert(dialog.message().includes(message));
      await (accept?dialog.accept():dialog.dismiss());
    }),button.click()]);
  };
  const start=visible.getByRole('button',{name:'Iniciar partido',exact:true});
  if(await start.count()===0){
    const select=visible.getByLabel('Partido para gestionar en directo');
    await select.selectOption('oficial-083');
  }
  await start.waitFor();
  const before=starts.length;
  await clickConfirm(start,false,'0–0');await start.waitFor();
  assert.equal(starts.length,before);
  const preview=visible.locator('.private-match-card');
  assert.equal(await preview.locator('strong').count(),2);
  assert.match(await preview.locator('.private-match-meta').innerText(),/29.*09:50.*Sub-11.*Grupo C.*Kiko Serra 1/);
  assert.equal(await visible.locator('.private-score').innerText(),'Programado');
  await screenshotSection('control');
  await clickConfirm(start,true,'0–0');await visible.getByText('Guardado confirmado',{exact:true}).waitFor();
  assert.equal(starts.length,before+1);
  await open('Clasificaciones y eliminatorias');
  await visible.getByLabel('Categoría').selectOption('cadete');
  assert(await visible.getByText('Sin partidos disputados',{exact:true}).isVisible());
  await screenshotSection('clasificaciones');
  await open('Responsables de campo');
  await visible.getByText('Responsable de Kiko Serra 1',{exact:true}).waitFor();
  assert.equal(await visible.locator('article').count(),9);
  assert(await visible.getByText('9 responsables asignados',{exact:true}).isVisible());
  assert(!(await visible.innerText()).includes('id-interno'));
  await screenshotSection('responsables');
  await open('Incidencias de campo');
  await assertFields(visible.getByLabel('Campo',{exact:true}));
  const incidentForm=visible.locator('.field-incident form');
  for(const control of await incidentForm.locator('input[type="time"]').all()){
    for(const focused of [false,true]){
      if(focused)await control.focus();else await control.blur();
      const bounds=await control.evaluate(input=>{
        const {left,right}=input.getBoundingClientRect();
        const label=input.parentElement.getBoundingClientRect();
        const form=input.form.getBoundingClientRect();
        const css=getComputedStyle(input);
        return {
          contained:left>=label.left-1&&right<=label.right+1&&right<=form.right+1,
          boxSizing:css.boxSizing,margin:[css.marginLeft,css.marginRight],
          type:input.type
        };
      });
      assert.deepEqual(bounds,{contained:true,boxSizing:'border-box',margin:['0px','0px'],type:'time'});
    }
  }
  await visible.getByLabel('Campo',{exact:true}).selectOption('kiko1');
  await visible.getByLabel('Fecha',{exact:true}).selectOption('2');
  await visible.getByLabel('Hora de inicio').fill('12:00');
  await visible.getByLabel('Hora de finalización').fill('11:00');
  await visible.getByLabel('Descripción').fill('Ensayo sin impacto en el calendario');
  const incident=visible.getByRole('button',{name:'Registrar incidencia'});
  const ni=incidents.length;
  await incident.click();await visible.getByText('Revisa los campos y las horas.').waitFor();
  await visible.getByLabel('Hora de finalización').fill('13:00');
  await screenshotSection('incidencias');
  await clickConfirm(incident,false,'calendario oficial');
  assert.equal(incidents.length,ni);
  await clickConfirm(incident,true,'calendario oficial');await visible.getByText('Incidencia registrada.',{exact:true}).waitFor();
  assert.equal(incidents.length,ni+1);incidents.pop();
  await open('Equipaciones');
  const kitSave=visible.getByRole('button',{name:'Guardar equipación'});
  const image=await page.evaluate(()=>{
    const canvas=document.createElement('canvas');canvas.width=80;canvas.height=120;
    const ctx=canvas.getContext('2d');ctx.fillStyle='#ffcc22';ctx.fillRect(0,0,80,120);
    const first=canvas.toDataURL();ctx.fillStyle='#304899';ctx.fillRect(0,0,80,120);
    return [first,canvas.toDataURL()].map(url=>url.split(',')[1]);
  });
  const put=async color=>{
    await visible.locator('input[type=file]').setInputFiles({name:'ensayo.png',mimeType:'image/png',buffer:Buffer.from(image[color],'base64')});
    await visible.getByRole('button',{name:'Sustituir imagen'}).waitFor();
    await page.waitForFunction(()=>!document.querySelector('.private-section:not([hidden]) button[type=submit]').disabled);
  };
  const teamSelect=visible.getByLabel('Equipo',{exact:true});
  const candidates=snapshot.teams.filter(t=>t.name==='SD Portmany');
  const [target,source]=candidates;
  const legacy='data:image/png;base64,'+image[0];
  const reused='data:image/png;base64,'+image[1];
  kits.set(target.id,{home_kit_url:null,away_kit_url:legacy,revision:'1'});
  kits.set(source.id,{home_kit_url:reused,away_kit_url:null,revision:'1'});
  await teamSelect.selectOption(target.id);
  await visible.getByText('Equipación pendiente',{exact:true}).waitFor();
  assert.equal(await visible.locator('input[type=file]').count(),1);
  const related=visible.getByLabel('Reutilizar camiseta de');
  await related.selectOption(source.id);
  assert(!(await related.locator('option').allTextContents()).some(label=>label.includes('PE Sant Jordi')));
  await visible.getByRole('button',{name:'Usar esta camiseta'}).click();
  await visible.locator('.kit-admin-preview img').waitFor();
  await kitSave.click();await visible.getByText('Equipación guardada.').waitFor();
  assert.equal(kits.get(target.id).home_kit_url,reused);
  assert.equal(kits.get(target.id).away_kit_url,legacy);
  await screenshotSection('equipaciones');
  await put(0);await kitSave.click();await visible.getByText('Equipación guardada.').waitFor();
  assert.notEqual(kits.get(target.id).home_kit_url,reused);
  assert.equal(kits.get(source.id).home_kit_url,reused);
  const remove=visible.getByRole('button',{name:'Quitar imagen'});
  await clickConfirm(remove,false,'imagen guardada');assert.equal(await visible.locator('.kit-admin-preview img').count(),1);
  await clickConfirm(remove,true,'imagen guardada');
  await kitSave.click();await visible.getByText('Equipación guardada.').waitFor();
  assert.equal(kits.get(target.id).home_kit_url,null);
  assert.equal(kits.get(target.id).away_kit_url,legacy);
  kits.delete(target.id);kits.delete(source.id);
  await open('Comité de competición');
  await assertFields(visible.getByLabel('Campo',{exact:true}));
  const cause=visible.getByLabel('Causa'),side=visible.getByLabel('Equipo afectado');
  assert.equal(await cause.inputValue(),'');assert.equal(await side.inputValue(),'');
  assert(!(await side.innerText()).includes('Visitante'));
  await cause.selectOption('incomparecencia');await side.selectOption('away');
  await visible.getByLabel('Referencia').fill('RES-ENSAYO-01');
  await screenshotSection('comite');
  const ruling=visible.getByRole('button',{name:'Registrar resolución del Comité'});
  const nr=rulings.length;
  await clickConfirm(ruling,false,'RES-ENSAYO-01');await ruling.waitFor();
  assert.equal(rulings.length,nr);
  await clickConfirm(ruling,true,'3–0');await visible.getByText('Resolución registrada.',{exact:true}).waitFor();
  assert.equal(rulings.length,nr+1);assert.equal(rulings.at(-1).loser,'away');rulings.pop();
  assert.deepEqual(errors,[]);
  await page.close();
}

async function verifyResolved(browser, directory, output){
  const page=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
  await page.route('**/*', route => route.request().url().startsWith('http://127.0.0.1:') ? route.continue() : route.abort());
  for(const branch of 'ABC'){
    const simulation=JSON.parse(fs.readFileSync(path.join(directory,branch+'.json'),'utf8'));
    await page.route('**/api/publico',route=>route.fulfill({json:{...snapshot,...simulation,groups:[]}}));
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await enterWelcome(page);
    await page.waitForFunction(()=>document.querySelector('#total-matches').textContent==='140');
    const nav=page.locator('#nav');
    await nav.getByRole('button',{name:'Más',exact:true}).click();
    await page.locator('.more-screen').getByRole('button',{name:/^Eliminatorias/}).click();
    for(const [index,category] of snapshot.categories.entries()){
      await page.locator('#cat').selectOption(String(index));
      const final=simulation.matches.find(match=>match.category_id===category.id&&match.phase==='final');
      const champion=snapshot.teams.find(team=>team.id===final.home_team_id);
      assert.equal(await page.locator('.champion').textContent(),'Campeón · '+champion.name);
      assert.match(await page.locator('.grand-final .match b').textContent(),/1 – 1.*6–5/);
      assert.equal(await page.locator('.grand-final .team-crest').count(),2);
      assert(await page.locator('.grand-final .match-location').isVisible());
      if(category.id==='u11'){
        await page.getByText('Partidos de consolación',{exact:true}).click();
        assert.equal(await page.locator('.knockout details article:visible').count(),9);
        assert.equal(await page.locator('.knockout details .teamlink:visible').count(),18);
        if(output&&branch==='B'){
          await page.getByText('Partidos de consolación',{exact:true}).click();
          await page.evaluate(()=>window.scrollTo(0,0));
          await page.screenshot({path:path.join(output,'390-eliminatorias-campeon.jpg'),quality:86});
        }
      }
    }
    await page.unroute('**/api/publico');
  }
  await page.close();
}

async function verifyMore(browser,width,height,output){
  const page=await browser.newPage({viewport:{width,height},isMobile:width<720,hasTouch:width<720});
  const errors=[];
  page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await enterWelcome(page);
  await page.waitForFunction(()=>document.querySelector('#total-matches').textContent==='140');
  const nav=page.locator('#nav'),screen=page.locator('.more-screen');
  const more=name=>nav.getByRole('button',{name,exact:true});
  await more('Más').click();
  assert.equal(await page.locator('header h1').textContent(),'Más');
  assert.equal(await nav.locator('.active').count(),1);
  assert.equal(await more('Más').getAttribute('aria-current'),'page');
  assert.deepEqual(await screen.locator('h2').allTextContents(),['Competición','Información del torneo','Organización']);
  assert.deepEqual(await screen.locator('strong').allTextContents(),['Eliminatorias','Grupos','Campos de juego','Favoritos','Noticias','Descubre Ibiza','Acceso organización']);
  assert.equal(await screen.locator('.more-option svg').count(),7);
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  if(output)await page.screenshot({path:path.join(output,`${width}-mas.jpg`),quality:86});
  for(const name of await screen.locator('strong').allTextContents()){
    await screen.locator('strong').getByText(name,{exact:true}).click();
    assert.equal(await page.locator('header h1').textContent(),name);
    assert.equal(await nav.locator('.active').count(),1);
    assert.equal(await more('Más').getAttribute('aria-current'),'location');
    if(name==='Acceso organización')assert(await page.getByLabel('Código personal').isVisible());
    await more('Más').click();
  }
  for(const [language,captions] of Object.entries({
    ca:['Més','Competició','Informació del torneig','Organització'],
    en:['More','Competition','Tournament information','Organisation'],
    pt:['Mais','Competição','Informação do torneio','Organização'],
    uz:['Yana','Musobaqa','Turnir haqida','Tashkilot'],
    es:['Más','Competición','Información del torneo','Organización']
  })){
    const [tab,...titles]=captions;
    await page.locator('#language').selectOption(language);
    assert.equal(await more(tab).getAttribute('aria-current'),'page');
    assert.deepEqual(await screen.locator('h2').allTextContents(),titles);
    assert.equal(await screen.locator('button').count(),7);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await nav.getByRole('button',{name:'Inicio',exact:true}).click();
  assert.equal(await nav.locator('.active').textContent(),'Inicio');
  assert.deepEqual(errors,[]);
  await page.close();
}

async function verifyPrivateLocales(browser){
  const words={
    es:['Campo','9 responsables asignados'],ca:['Camp','9 responsables assignats'],
    en:['Pitch','9 operators assigned'],pt:['Campo','9 responsáveis atribuídos'],
    uz:['Maydon','9 nafar maydon mas’uli tayinlangan']
  };
  for(const [lang,[field,count]] of Object.entries(words)){
    const page=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
    page.setDefaultTimeout(9000);
    await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
    await page.goto('http://127.0.0.1:'+server.address().port+'/');
  await enterWelcome(page);
    await page.waitForFunction(()=>document.querySelector('#total-matches').textContent==='140');
    await page.locator('#language').selectOption(lang);
    await page.locator('#nav .nav-more').click();
    await page.locator('#content button').last().click();
    await page.getByLabel('Código personal').fill(localIdentity.admin);
    await page.getByRole('button',{name:'Iniciar sesión'}).click();
    const tabs=page.locator('.private-nav button');
    const control=page.locator('.private-section:visible');
    const pitch=control.getByRole('combobox',{name:field,exact:true});
    await pitch.waitFor();
    assert.equal(await pitch.locator('option').count(),10);
    await tabs.nth(2).click();
    await control.getByText(count,{exact:true}).waitFor();
    await page.close();
    console.log('Panel privado '+lang+' OK');
  }
}

async function verifyWelcome(browser, output){
  for(const [width,height] of [[320,568],[390,844],[844,390],[1440,1000]]){
    const context=await browser.newContext({viewport:{width,height},isMobile:width<720,hasTouch:width<720});
    const page=await context.newPage();
    await page.clock.setFixedTime(new Date('2026-12-27T22:59:00Z'));
    await page.addInitScript(()=>localStorage.setItem('trofeu-welcome-2026-v1','seen'));
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
    await page.goto('http://127.0.0.1:'+server.address().port+'/');
    const welcome=page.locator('#tournament-welcome');
    await welcome.waitFor({state:'visible'});
    assert(await welcome.getByRole('button',{name:'Entrar al torneo'}).isVisible());
    assert.equal(await welcome.locator('img').count(),5);
    await page.waitForFunction(()=>[...document.querySelectorAll('#tournament-welcome img')].every(img=>img.complete&&img.naturalWidth>0));
    const bounds=await welcome.evaluate(node=>{
      const c=node.getBoundingClientRect(),button=node.querySelector('.welcome-enter').getBoundingClientRect();
      return {viewport:window.innerWidth,overflow:node.scrollWidth>node.clientWidth,buttonFits:button.left>=c.left&&button.right<=c.right,buttonHeight:button.height};
    });
    assert.equal(bounds.overflow,false);
    assert(bounds.buttonFits&&bounds.buttonHeight>=44);
    if(output)await page.screenshot({path:path.join(output,width+'x'+height+'-bienvenida.jpg'),quality:92,animations:'disabled'});
    for(const [locale,button] of [['ca','Accedeix al torneig'],['en','Enter the tournament'],['pt','Entrar no torneio'],['uz','Turnirga kirish'],['es','Entrar al torneo']]){
      await welcome.locator('#welcome-language').selectOption(locale);
      assert.equal(await welcome.locator('.welcome-enter').textContent(),button);
      assert.equal(await page.locator('#language').inputValue(),locale);
    }
    await welcome.locator('.welcome-enter').click();
    assert.equal(await welcome.isVisible(),false);
    assert.equal(await page.evaluate(()=>localStorage.getItem('trofeu-welcome-2026-day')),'2026-12-27');
    await page.locator('#nav').getByRole('button',{name:'Partidos',exact:true}).click();
    assert(await page.locator('.match-card').count()>0);
    await page.reload();
    assert.equal(await welcome.isVisible(),false);
    if(width===390){
      // A reload/new tab before 05:00 Ibiza time skips the welcome, including after midnight.
      const sameDay=await context.newPage();
      await sameDay.clock.setFixedTime(new Date('2026-12-28T03:59:00Z'));
      await sameDay.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
      await sameDay.goto('http://127.0.0.1:'+server.address().port+'/');
      assert.equal(await sameDay.locator('#tournament-welcome').isVisible(),false);
      await sameDay.close();
      await page.clock.setFixedTime(new Date('2026-12-28T03:59:59Z'));
      await page.reload();
      assert.equal(await welcome.isVisible(),false);
      await page.clock.setFixedTime(new Date('2026-12-28T04:00:00Z'));
      await page.reload();
      await welcome.waitFor({state:'visible'});
      await welcome.locator('.welcome-enter').click();
      assert.equal(await page.evaluate(()=>localStorage.getItem('trofeu-welcome-2026-day')),'2026-12-28');
      await page.reload();
      assert.equal(await welcome.isVisible(),false);
    }
    assert.deepEqual(errors,[]);
    await context.close();
    console.log('Bienvenida '+width+'x'+height+': marcas, idiomas y acceso diario OK');
  }
  const page=await browser.newPage({viewport:{width:390,height:844},reducedMotion:'reduce'});
  await page.clock.setFixedTime(new Date('2026-12-27T22:59:00Z'));
  await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
  await page.goto('http://127.0.0.1:'+server.address().port+'/');
  await page.locator('#tournament-welcome').waitFor({state:'visible'});
  assert.equal(await page.locator('.welcome-main').evaluate(e=>getComputedStyle(e).animationName),'none');
  await page.keyboard.press('Escape');
  assert.equal(await page.locator('#tournament-welcome').isVisible(),false);
  assert.equal(await page.evaluate(()=>localStorage.getItem('trofeu-welcome-2026-day')),'2026-12-27');
  await page.close();
}
async function verifyCalendar145(browser){
  const calendar=require('../docs/certificacion/calendario-145/inventario.json');
  Object.assign(snapshot,{teams:calendar.equipos,matches:calendar.partidos.map(match=>({
    ...match,status:'scheduled',home_score:null,away_score:null
  })),matchCount:145,groups:[],u11Second:null});
  const localized={
    es:['Partidos','Equipos','Más','Eliminatorias'],ca:['Partits','Equips','Més','Eliminatòries'],
    en:['Matches','Teams','More','Knockout stage'],pt:['Jogos','Equipas','Mais','Eliminatórias'],
    uz:['O‘yinlar','Jamoalar','Yana','Pley-off']
  };
  const kitText={es:['Equipación','Equipación pendiente'],ca:['Equipació','Equipació pendent'],
    en:['Kit','Kit pending'],pt:['Equipamento','Equipamento pendente'],uz:['Libos','Libos kutilmoqda']};
  for(const [width,height] of [[390,844],[820,1180],[1440,1000]]){
    const page=await browser.newPage({viewport:{width,height},isMobile:width<720,hasTouch:width<720});
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
    await page.goto('http://127.0.0.1:'+server.address().port+'/');
  await enterWelcome(page);
    await page.waitForFunction(()=>document.querySelector('#total-matches').textContent==='145');
    assert.equal(await page.locator('#total-teams').textContent(),'53');
    const nav=page.locator('#nav');
    for(const [locale,[matches,teams,more,bracket]] of Object.entries(localized)){
      await page.locator('#language').selectOption(locale);
      await nav.getByRole('button',{name:matches,exact:true}).click();
      assert.equal(await page.locator('.match-card').count(),145);
      const pitches=await page.locator('.match-filters select').last().locator('option[value]:not([value=""])').count();
      assert.equal(pitches,9);
      await nav.getByRole('button',{name:teams,exact:true}).click();
      for(const [category,id] of [[2,'u11-penya-independent'],[3,'u12-penya-independent']]){
        await page.locator('#cat').selectOption(String(category));
        const team=page.locator('#content').getByRole('button',{name:'AD Penya Independent',exact:true});
        await team.click();
        assert.equal(await page.locator('#content h1, #content h2').first().textContent(),'AD Penya Independent',id);
        assert.deepEqual(await page.locator('.team-kit h3, .team-kit-pending').allTextContents(),kitText[locale]);

        await nav.getByRole('button',{name:teams,exact:true}).click();
      }
      await nav.getByRole('button',{name:more,exact:true}).click();
      await page.locator('#content button').filter({hasText:bracket}).first().click();
      assert(await page.locator('#content').innerText());
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    assert.deepEqual(errors,[]);
    await page.close();
    console.log('Inventario 145: Chromium '+width+' px, cinco idiomas, filtros y dos fichas OK');
  }
}

async function verifyDirectories(browser,output){
  const calendar=require('../docs/certificacion/calendario-145/inventario.json');
  const venueNames={'canto':'Can Cantó','antoni':'Sant Antoni','putxet':'Es Putxet','josep':'Sant Josep','rafel':'Sant Rafel','kiko':'Kiko Serra'};
  const officialMap={
    antoni:'https://maps.app.goo.gl/c3k27EStoTjqomMh7?g_st=ic',
    rafel:'https://maps.app.goo.gl/PWieVVZTsBruk1yv7?g_st=ic',
    josep:'https://maps.app.goo.gl/R6cg3ahxRzwrRMBs5?g_st=ic',
    kiko:'https://maps.app.goo.gl/gzXPY1JYPwHLGr427?g_st=ic',
    putxet:'https://maps.app.goo.gl/66aWg6UDmqBmN3vG6?g_st=ic',
    canto:'https://maps.app.goo.gl/AHuFXCd3tjC5bdkD6?g_st=ic'
  };

  Object.assign(snapshot,{teams:calendar.equipos,matches:calendar.partidos.map(match=>({
    ...match,status:'scheduled',home_score:null,away_score:null
  })),matchCount:145,groups:[],u11Second:null,venues:[...new Set(snapshot.pitches.map(p=>p.venue_id))].map(id=>({
    id,name:venueNames[id],maps_url:'https://example.test/directions/'+id
  }))});
  const localized={
    es:['Más','Grupos','Campos de juego','Fecha','Cómo llegar'],
    ca:['Més','Grups','Camps de joc','Data','Com arribar-hi'],
    en:['More','Groups','Venues','Date','Directions'],
    pt:['Mais','Grupos','Campos de jogo','Data','Como chegar'],
    uz:['Yana','Guruhlar','Maydonlar','Sana','Yo‘l-yo‘riq']
  };
  for(const p of snapshot.pitches)p.formats=['canto-0','antoni','josep-0'].includes(p.id)?[11]:[7];
  for(const [w,h] of [[320,720],[390,844],[1440,1000]]){
    const page=await browser.newPage({viewport:{width:w,height:h},isMobile:w<720,hasTouch:w<720});
    page.setDefaultTimeout(9000);
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.route('**/*',route=>route.request().url().startsWith('http://127.0.0.1:')?route.continue():route.abort());
    await page.goto('http://127.0.0.1:'+server.address().port+'/');
    await enterWelcome(page);
    await page.waitForFunction(()=>document.querySelector('#total-matches').textContent==='145');
    const nav=page.locator('#nav');
    for(const [lang,[more,groups,fields,date,directions]] of Object.entries(localized)){
      await page.locator('#language').selectOption(lang);
      await nav.getByRole('button',{name:more,exact:true}).click();
      await page.locator('#content .more-option').filter({has:page.locator('strong',{hasText:new RegExp('^'+groups+'$')})}).click();
      let total=0;
      for(let i=0;i<6;i++){
        await page.locator('#cat').selectOption(String(i));
        const count=await page.locator('.group-members .teamlink').count();
        const categoryId=snapshot.categories[i].id;
        assert.equal(count,snapshot.teams.filter(t=>t.category_id===categoryId).length,categoryId);
        total+=count;
        assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      }
      assert.equal(total,53);
      await page.locator('#cat').selectOption('0');
      if(output&&lang==='es')await page.screenshot({path:path.join(output,w+'x'+h+'-grupos.jpg'),quality:92,animations:'disabled'});
      const first=page.locator('.group-members .teamlink').first(),name=await first.locator('.team-name').textContent();
      await first.click();
      assert.equal(await page.locator('.team-profile-heading h2').textContent(),name);
      await nav.getByRole('button',{name:more,exact:true}).click();
      await page.locator('#content .more-option').filter({has:page.locator('strong',{hasText:new RegExp('^'+fields+'$')})}).click();
      assert.equal(await page.locator('.venue-card').count(),snapshot.venues.length);
      assert.equal(await page.locator('.venue-field').count(),9);
      assert.equal(await page.locator('.venue-directions').count(),snapshot.venues.length);
      for(const id of Object.keys(officialMap)){
        const link=page.locator('.venue-card[data-venue-id="'+id+'"] .venue-directions');
        assert.equal(await link.getAttribute('href'),officialMap[id]);
      }

      assert.equal(await page.locator('.venue-map-all').getAttribute('href'),'https://maps.app.goo.gl/Mm9PNnyB1eFxcMzM6');
      assert.equal(await page.locator('#cat').isVisible(),false);
      assert.equal(await page.locator('.venue-directions').first().textContent(),directions);
      assert.equal(await page.locator('.venue-filters label').last().textContent().then(t=>t.startsWith(date)),true);
      assert.equal(await page.locator('.venue-schedule .match-card').count(),145);
      assert.equal(await page.locator('.venue-schedule .match-card:visible').count(),0);
      if(output&&lang==='es')await page.screenshot({path:path.join(output,w+'x'+h+'-campos.jpg'),quality:92,animations:'disabled'});
      const firstPitch=page.locator('.venue-field').first();
      await firstPitch.locator('summary').click();
      const id=await firstPitch.getAttribute('data-pitch-id');
      assert.equal(await firstPitch.locator('.match-card:visible').count(),snapshot.matches.filter(m=>m.pitch_id===id).length);
      assert.equal(await firstPitch.locator('.match-location').count(),0);
      if(output&&lang==='es')await page.screenshot({path:path.join(output,w+'x'+h+'-campo-abierto.jpg'),quality:92,animations:'disabled'});
      await firstPitch.locator('summary').click();
      const category=page.locator('#venue-filter-category'),day=page.locator('#venue-filter-day');
      await category.selectOption('u9');
      assert.equal(await page.locator('.venue-schedule .match-card').count(),snapshot.matches.filter(m=>m.category_id==='u9').length);
      const firstDay=await day.locator('option').nth(1).getAttribute('value');
      await day.selectOption(firstDay);
      assert.equal(await page.locator('.venue-schedule .match-card').count(),snapshot.matches.filter(m=>m.category_id==='u9'&&m.kickoff_at?.startsWith(firstDay)).length);
      await category.selectOption('');await day.selectOption('');
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      await nav.locator('button').nth(1).click();
      const anchors=await page.locator('.result-card .match-location').evaluateAll(nodes=>nodes.map(a=>[a.closest('.result-card').dataset.matchId,a.getAttribute('href')]));
      assert.equal(anchors.length,145);
      for(const [id,url] of anchors){
        const m=snapshot.matches.find(m=>m.id===id);
        const pitch=snapshot.pitches.find(p=>p.id===m.pitch_id);
        assert.equal(url,officialMap[pitch.venue_id],id);
      }
    }
    assert.deepEqual(errors,[]);
    await page.close();
    console.log('Grupos y campos '+w+'px: 53 equipos, 9 campos, 145 partidos, cinco idiomas y filtros OK');
  }
}

(async () => {
  const output = process.argv[2];
  if (output) fs.mkdirSync(output, {recursive:true});
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  let browser;
  try {
    browser = await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium'});
    if(process.env.TROFEU_DIRECTORIES){await verifyDirectories(browser,output);return;}
    if(process.env.TROFEU_WELCOME){await verifyWelcome(browser,output);return;}
    if(process.env.TROFEU_CALENDAR_145){await verifyCalendar145(browser);return;}
    const check=process.env.TROFEU_TEST_MORE?verifyMore:verify;
    for(const [w,h] of [[320,720],[375,812],[390,844],[430,932],[820,1180],[1440,1000]]){
      if(process.env.TROFEU_ONLY_WIDTH && w!==Number(process.env.TROFEU_ONLY_WIDTH))continue;
      await check(browser,w,h,output);
      console.log('Chromium '+w+' px OK');
    }
    if(process.env.TROFEU_PRIVATE_LOCALES)await verifyPrivateLocales(browser);
    if(process.env.TROFEU_BRACKET_SIMULATION)await verifyResolved(browser,process.env.TROFEU_BRACKET_SIMULATION,output);
    if(process.env.TROFEU_WEBKIT){
      const safari=await webkit.launch();
      try{await verify(safari,390,844,null);console.log('WebKit 390 px OK');}finally{await safari.close();}
    }
  } finally {
    if (browser) await browser.close();
    server.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
