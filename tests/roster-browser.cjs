const { createServer } = require('node:http');
const { readFile } = require('node:fs/promises');
const { resolve } = require('node:path');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

const entry = `<!doctype html><main id="root"></main><script type="module">
import {mountRosterAdmin} from '/lib/roster-admin.mjs';
window.importCalls=[];
mountRosterAdmin(document.querySelector('main'),{
 teams:[{id:'u9-demo',name:'Equipo ficticio',category_id:'u9'}],
 isPreproduction:true,isAuthorized:()=>true,
 readWorkbook:async bytes=>({
   Jugadores:[['team_id','category_id','full_name','shirt_number'],['u9-demo','u9','Persona ficticia',bytes[0]]],
   Entrenadores:[['team_id','category_id','full_name','role'],['u9-demo','u9','Técnico ficticio','Ayudante']]
 }),
 loadExisting:async()=>({players:[],coaches:[]}),
 downloadTemplate:async()=>{document.querySelector('main').dataset.download='requested'},
 client:{rpc:async(name,body)=>{window.importCalls.push([name,body]);return {data:{players_inserted:1,coaches_inserted:1}}}}
});
</script>`;

(async()=>{
 const server=createServer(async(req,res)=>{
  if(req.url==='/'){res.setHeader('content-type','text/html');return res.end(entry);}
  if(!/^\/lib\/[a-z-]+\.mjs$/.test(req.url)){res.writeHead(404);return res.end();}
  res.setHeader('content-type','text/javascript');
  res.end(await readFile(resolve(__dirname,'..','.'+req.url)));
 });
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 let browser;
 try {
  browser=await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
  await page.goto('http://127.0.0.1:'+server.address().port);
  const save=page.getByRole('button',{name:'Guardar plantilla'});
  await page.getByRole('button',{name:'Descargar plantilla Excel'}).click();
  assert.equal(await page.locator('main').getAttribute('data-download'),'requested');
  await page.getByRole('combobox',{name:'Equipo'}).selectOption('u9-demo');
  const file=page.getByLabel('Plantilla Excel');
  await file.setInputFiles({name:'plantilla.xlsx',mimeType:'application/octet-stream',buffer:Buffer.from([100])});
  await page.getByText('Corrige los errores antes de guardar').waitFor();
  assert.equal(await save.isDisabled(),true);
  await file.setInputFiles({name:'plantilla.xlsx',mimeType:'application/octet-stream',buffer:Buffer.from([7])});
  await page.getByText('Plantilla validada').waitFor();
  assert.equal(await save.isDisabled(),true);
  assert.deepEqual(await page.evaluate(()=>window.importCalls),[]);
  await page.getByRole('checkbox').check();
  await save.click();
  await page.getByText('Guardados: 1 jugadores y 1 entrenadores').waitFor();
  const [[name,body]]=await page.evaluate(()=>window.importCalls);
  assert.equal(name,'import_roster');
  assert.equal(body.p_players[0].shirt_number,7);
  assert.equal(body.p_coaches[0].category_id,'u9');
  assert.equal('published' in body.p_players[0],false);
  console.log('1 recorrido Chromium móvil: montaje, descarga, rechazo por fila, confirmación y envío privado.');
  await page.getByText('Importar varias plantillas (JSON)',{exact:true}).click();
  const bulk=page.getByLabel('Lote de plantillas JSON');const bulkSave=page.getByRole('button',{name:'Guardar lote'});
  const data={format:'trofeu-rosters-v1',teams:[{p_team:'u9-demo',p_category:'u9',p_players:[{team_id:'u9-demo',category_id:'u9',full_name:'Jugador ficticio',shirt_number:8}],p_coaches:[{team_id:'u9-demo',category_id:'u9',full_name:'Técnico ficticio',role:'Técnico'}]}]};
  await bulk.setInputFiles({name:'lote.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(data))});
  await page.getByText('Lote validado: 1 equipos',{exact:true}).waitFor();assert.equal(await bulkSave.isDisabled(),true);
  assert.equal((await page.evaluate(()=>window.importCalls)).length,1);
  await page.getByRole('checkbox',{name:'Confirmo importar todos los equipos validados sin publicar'}).check();
  await bulkSave.click();await page.getByText('Confirmados: 1 de 1 equipos.',{exact:false}).waitFor();
  const calls=await page.evaluate(()=>window.importCalls);assert.equal(calls.length,2);assert.equal(calls[1][1].p_players[0].shirt_number,8);assert.equal(calls[1][1].p_coaches[0].role,'Técnico');
  assert.equal('published' in calls[1][1].p_players[0],false);
  console.log('1 recorrido Chromium móvil de carga masiva JSON con datos ficticios.');
 } finally {
  if(browser) await browser.close();
  server.close();
 }
})().catch(error=>{console.error(error);process.exitCode=1;});

