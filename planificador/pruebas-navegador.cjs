const { chromium }=require('playwright');
const assert=require('node:assert/strict');

(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox']});
 try{
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('dialog',dialog=>dialog.accept());
  await page.goto(process.env.TROFEU_TEST_URL||'http://127.0.0.1:8090/');
  await page.getByRole('button',{name:'Acceso organización',exact:true}).click();
  await page.locator('input[type=email]').fill('admin@trofeu.test');
  await page.locator('input[type=password]').fill(process.env.TROFEU_TEST_PASSWORD||'test-password-123');
  await page.getByRole('button',{name:'Iniciar sesión',exact:true}).click();
  await page.getByRole('button',{name:'Planificador',exact:true}).click();
  const planner=page.locator('.schedule-tool');
  await planner.locator('.planner-match').first().waitFor();
  for(const [language,label] of [['en','Scheduler'],['ca','Planificador'],['pt','Planeador'],['uz','Jadval tuzuvchi']]){
   await page.locator('#language').selectOption(language);
   await planner.getByRole('heading',{name:label,exact:true}).waitFor();
  }
  await page.locator('#language').selectOption('es');
  const cards=planner.locator('.planner-match');
  const firstName=await cards.first().innerText();
  await cards.first().dragTo(cards.nth(1));
  await planner.getByRole('status').filter({hasText:'Cambio guardado'}).waitFor();
  await planner.getByRole('button',{name:'Deshacer',exact:true}).click();
  await planner.getByRole('status').filter({hasText:'Cambio guardado'}).waitFor();
  assert.equal(await planner.locator('.planner-match').first().innerText(),firstName);
  const transfer=await page.evaluateHandle(()=>new DataTransfer());
  await cards.first().dispatchEvent('dragstart',{dataTransfer:transfer});
  const slot=planner.locator('.planner-drop button').filter({hasText:/^14:35$/}).first();
  await slot.waitFor();
  await slot.dispatchEvent('drop',{dataTransfer:transfer});
  await planner.getByRole('status').filter({hasText:'Cambio guardado'}).waitFor();
  await planner.getByRole('button',{name:'Deshacer',exact:true}).click();
  await planner.getByRole('status').filter({hasText:'Cambio guardado'}).waitFor();
  assert.equal(await planner.locator('.planner-match').first().innerText(),firstName);
  for(const width of [768,390]){
   await page.setViewportSize({width,height:844});
   await planner.locator('.planner-match').first().click();
   await planner.getByRole('button',{name:'Mover',exact:true}).waitFor();
   const dims=await planner.evaluate(e=>[e.scrollWidth,e.clientWidth]);
   assert.ok(dims[0]<=dims[1]+2,`Planner overflow at ${width}px: ${dims}`);
  }
  await page.route('**/api/planificador/change',route=>route.abort('internetdisconnected'),{times:1});
  await planner.getByRole('button',{name:'Publicar en pruebas',exact:true}).click();
  await planner.locator('.planner-status.planner-error').waitFor();
  assert.ok((await page.evaluate(async()=>await (await fetch('/sandbox/rest/v1/matches')).json())).every(r=>!r.kickoff_at));
  await planner.getByRole('button',{name:'Publicar en pruebas',exact:true}).click();
  await planner.getByRole('status').filter({hasText:'Publicado en el calendario de pruebas'}).waitFor();
  const publicRows=await page.evaluate(async()=>await (await fetch('/sandbox/rest/v1/matches')).json());
  assert.equal(publicRows.length,146);
  assert.ok(publicRows.every(r=>r.kickoff_at));
  const direction=planner.locator('.planner-direction');
  await direction.getByText('Centro de control deportivo',{exact:true}).click();
  await direction.getByLabel('Goles local',{exact:true}).fill('2');
  await direction.getByLabel('Goles visitante',{exact:true}).fill('0');
  await direction.getByRole('button',{name:'Registrar resultado',exact:true}).click();
  await direction.getByText(/Finalizados 1\/146/).waitFor();
  const finishedRows=await page.evaluate(async()=>await (await fetch('/sandbox/rest/v1/matches')).json());
  assert.equal(finishedRows.filter(r=>r.status==='finished').length,1);
  await page.getByRole('button',{name:'Cerrar sesión',exact:true}).click();
  await page.locator('input[type=email]').fill('campo@trofeu.test');
  await page.locator('input[type=password]').fill(process.env.TROFEU_TEST_FIELD_PASSWORD||process.env.TROFEU_TEST_PASSWORD||'test-password-123');
  await page.getByRole('button',{name:'Iniciar sesión',exact:true}).click();
  await page.getByRole('button',{name:'Planificador',exact:true}).click();
  await planner.getByText('Solo lectura',{exact:false}).waitFor();
  assert.equal(await planner.getByRole('button',{name:'Publicar en pruebas',exact:true}).count(),0);
  const operator=page.locator('.operator-panel');
  await operator.getByRole('button',{name:'Iniciar partido',exact:true}).waitFor();
  await operator.getByRole('button',{name:'Iniciar partido',exact:true}).click();
  await operator.getByRole('button',{name:'⚽ Gol',exact:true}).first().click();
  await operator.getByText('Operación guardada',{exact:true}).waitFor();
  await operator.getByRole('button',{name:'Anular acontecimiento',exact:true}).first().click();
  await operator.getByText(/ANULADO/).waitFor();
  const desktop=await browser.newContext({viewport:{width:1280,height:900}});
  const mobile=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
  const base=new URL(page.url()).origin;
  async function session(context){
   const response=await context.request.post(base+'/sandbox/auth/v1/token',{
    data:{email:'admin@trofeu.test',password:process.env.TROFEU_TEST_PASSWORD||'test-password-123'},
   });
   assert.equal(response.status(),200);
   return {Authorization:'Bearer '+(await response.json()).access_token};
  }
  const headers=await Promise.all([session(desktop),session(mobile)]);
  const state=await (await desktop.request.get(base+'/api/planificador/state',{headers:headers[0]})).json();
  const unlocked=Object.keys(state.book).find(id=>!state.locks.includes(id));
  const edits=await Promise.all([desktop,mobile].map((context,i)=>context.request.post(base+'/api/planificador/change',{
   headers:headers[i],data:{action:'lock',match:unlocked,revision:state.revision},
  })));
  assert.deepEqual(edits.map(response=>response.status()).sort(),[200,409]);
  await desktop.close();
  await mobile.close();
  assert.deepEqual(errors,[]);

  console.log('Chromium: cinco idiomas, planificación, tablet, móvil, pérdida de conexión, publicación, acta y ediciones simultáneas correctos');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
