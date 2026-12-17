/* Local browser acceptance: all network intercepted; fixtures are fictional.
 * Run from repo root: node tests/mi-trofeu-browser.cjs */
const {chromium}=require('playwright');
const fs=require('node:fs');const path=require('node:path');
const assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const index=fs.readFileSync(path.join(root,'index.html'),'utf8').replace('<script>','<script>window.TROFEU_SANDBOX=true;window.TROFEU_INTEGRATED=true;</script><script>');
const cats=JSON.parse(index.match(/const data=(\{[^\n]*?\});/)[1]).categories.map(c=>({id:c.id,name:c.name}));
const ids=cats.map(c=>c.id);
const time='2026-12-27T13:00:00Z';
const venue={id:'fixture-venue',name:'Campo ficticio',maps_url:'https://example.invalid/maps'};
const pitch={id:'fixture-pitch',name:'Campo ficticio 1',venue_id:venue.id,formats:[7,8,11],active:true};
const teams=ids.flatMap(id=>[1,2].map(n=>({id:id+'-fiction-'+n,name:'Equipo ficticio '+id+' '+n,category_id:id,group_name:'A'})));
const fixtures=ids.flatMap((id,i)=>['group','final'].map((phase,j)=>({id:id+'-fixture-'+j,category_id:id,phase,group_name:'A',home_team_id:id+'-fiction-1',away_team_id:id+'-fiction-2',pitch_id:pitch.id,venue:pitch.name,
 kickoff_at:new Date(Date.parse(time)+(i*10+j*120)*60000).toISOString(),status:'scheduled',home_score:null,away_score:null,home_penalties:null,away_penalties:null,updated_at:null})));
const notice={id:'fixture-notice',kind:'notice',title:'Aviso ficticio de ensayo',body:'Información de prueba sin datos reales.',url:null};
const modes=['scheduled','event','complete'];
(async()=>{
 const browser=await chromium.launch({...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),headless:true,args:['--no-sandbox']});
 try{
 for(const mode of modes){
  const page=await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:1});
  const errors=[];const network=[];page.on('pageerror',err=>errors.push(err.message));
  const when= mode==='scheduled'?'2026-12-17T22:00:00Z':mode==='event'?'2026-12-27T13:25:00Z':'2026-12-30T12:00:00Z';
  await page.clock.install({time:new Date(when)});
  await page.addInitScript(({fav})=>{
    localStorage.setItem('trofeu-favorites',JSON.stringify(fav));localStorage.setItem('trofeu-welcome-2026-day','2026-12-17');
  },{fav:[ids[0]+'-fiction-1']});
  let matches=structuredClone(fixtures);
  if(mode==='event'){
   Object.assign(matches[0],{status:'live',home_score:2,away_score:1});
   Object.assign(matches[2],{status:'halftime',home_score:0,away_score:0});
   Object.assign(matches[4],{status:'finished',home_score:1,away_score:3,updated_at:when});
   Object.assign(matches[6],{status:'cancelled'});
  }else if(mode==='complete'){
   for(const m of matches)Object.assign(m,{status:'finished',home_score:2,away_score:1,updated_at:when});
   Object.assign(matches[1],{home_score:1,away_score:1,home_penalties:3,away_penalties:4});
  }
  await page.route('**/*',async route=>{
   const url=new URL(route.request().url());if(url.hostname!=='trofeu.test')return route.abort();
   const p=url.pathname;network.push([route.request().method(),p]);
   if(p==='/')return route.fulfill({contentType:'text/html',body:index});
   if(p==='/api/publico')return route.fulfill({json:{categories:cats,teams,matches,matchCount:matches.length,venues:[venue],pitches:[pitch],groups:[]}});
   if(p==='/api/contenidos')return route.fulfill({json:[notice]});
   if(p==='/api/audiencia/visita')return route.fulfill({status:204});
   const file=path.join(root,p);if(fs.existsSync(file)&&fs.statSync(file).isFile())return route.fulfill({path:file,contentType:p.endsWith('.mjs')||p.endsWith('.js')?'application/javascript':undefined});
   return route.fulfill({status:404});
  });
  await page.goto('http://trofeu.test/');
  const enter=page.locator('#tournament-welcome[open] .welcome-enter');
  if(await enter.count())await enter.click();
  await page.locator('#my-trofeu-news').getByText('Aviso ficticio de ensayo',{exact:true}).waitFor();
  await page.locator('#my-trofeu-clock').waitFor();
  await page.waitForFunction(()=>document.querySelector('#my-trofeu-clock').textContent!=='Conectando con el calendario…');
  assert.equal(await page.locator('header h1').textContent(),'Mi Trofeu');
  assert.equal(await page.locator('#nav>button').first().textContent(),'Mi Trofeu');
  assert.equal(await page.locator('.sponsor-home').count(),1);
  assert.equal(await page.locator('#my-trofeu-news').isVisible(),true);
  assert.equal(await page.locator('.my-trofeu [data-state="cancelled"]').count(),0);
  if(mode==='scheduled'){
   assert.match(await page.locator('#my-trofeu-clock').textContent(),/Empieza en/);
   assert.equal(await page.locator('.my-trofeu-live').count(),0);
   assert.equal(await page.locator('.my-trofeu-champion').count(),0);
   assert.ok(await page.locator('.my-trofeu [data-state="scheduled"]').count()>0);
   assert.ok(await page.locator('.my-trofeu-panel').filter({hasText:'Tus equipos favoritos'}).getByText('Equipo ficticio '+ids[0]+' 1',{exact:true}).count()>0);
   for(const [lang,label] of [['ca','El meu Trofeu'],['en','My Trofeu'],['pt','O meu Trofeu'],['uz','Mening Trofeum'],['es','Mi Trofeu']]){
    await page.selectOption('#language',lang);
    assert.equal(await page.locator('header h1').textContent(),label);
    assert.equal(await page.locator('#nav>button').first().textContent(),label);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'horizontal overflow '+lang);
   }
   await page.locator('#my-trofeu-news').getByRole('button',{name:'Ver todos'}).click();
   await page.locator('#nav>button').first().click();
   await page.locator('.my-trofeu-panel').filter({hasText:'Tus equipos favoritos'}).getByRole('button',{name:'Ver todos los favoritos'}).click();
   assert.ok(await page.locator('#content').getByText('Equipo ficticio '+ids[0]+' 1',{exact:true}).count()>0);
   await page.locator('#nav>button').first().click();
  }
  if(mode==='event'){
   assert.equal(await page.locator('.my-trofeu-live [data-state="live"]').count(),1);
   assert.equal(await page.locator('.my-trofeu-live [data-state="halftime"]').count(),1);
   assert.ok(await page.locator('.my-trofeu [data-state="finished"]').count()>0);
   await page.locator('.my-trofeu-live').getByRole('button',{name:'Ver todos'}).click();
   assert.equal(await page.locator('.result-card[data-state="live"]').count(),1);
   assert.equal(await page.locator('.result-card[data-state="halftime"]').count(),1);
   assert.equal(await page.locator('.result-card[data-state="scheduled"]').count(),0);
   await page.locator('#nav>button').first().click();
  }
  if(mode==='complete'){
   assert.match(await page.locator('#my-trofeu-clock').textContent(),/finalizada/);
   assert.equal(await page.locator('.my-trofeu-champion').count(),6);
   assert.ok(await page.locator('.my-trofeu-champion').first().getByText('Equipo ficticio '+ids[0]+' 2',{exact:true}).count());
   await page.locator('.my-trofeu-champion').nth(1).getByRole('button',{name:'Ver clasificación final'}).click();
   assert.notEqual(await page.locator('header h1').textContent(),'Mi Trofeu');
   assert.equal(await page.locator('#cat').inputValue(),'1');
   await page.locator('#nav>button').first().click();
  }
  assert.equal(errors.length,0,errors.join('\n'));
  assert.ok(network.every(([method,p])=>method==='GET'||method==='POST'&&p==='/api/audiencia/visita'),'unexpected request');
  for(const width of [320,390,768,1280]){
   await page.setViewportSize({width,height:900});
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'horizontal overflow '+mode+' '+width);
  }
  if(process.env.MI_TROFEU_CAPTURE){await page.setViewportSize({width:390,height:844});await page.screenshot({path:path.join(process.env.MI_TROFEU_CAPTURE,mode+'.png'),fullPage:true});}
  console.log(mode+': OK');await page.close();
 }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1;});
