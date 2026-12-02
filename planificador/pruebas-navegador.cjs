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
  await page.locator('#language').selectOption('en');
  await planner.getByRole('heading',{name:'Scheduler',exact:true}).waitFor();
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
  await planner.getByRole('button',{name:'Publicar en pruebas',exact:true}).click();
  await planner.getByRole('status').filter({hasText:'Publicado en el calendario de pruebas'}).waitFor();
  const publicRows=await page.evaluate(async()=>await (await fetch('/sandbox/rest/v1/matches')).json());
  assert.equal(publicRows.length,146);
  assert.ok(publicRows.every(r=>r.kickoff_at));
  await page.getByRole('button',{name:'Cerrar sesión',exact:true}).click();
  await page.locator('input[type=email]').fill('campo@trofeu.test');
  await page.locator('input[type=password]').fill(process.env.TROFEU_TEST_PASSWORD||'test-password-123');
  await page.getByRole('button',{name:'Iniciar sesión',exact:true}).click();
  await page.getByRole('button',{name:'Planificador',exact:true}).click();
  await planner.getByText('Solo lectura',{exact:false}).waitFor();
  assert.equal(await planner.getByRole('button',{name:'Publicar en pruebas',exact:true}).count(),0);
  assert.deepEqual(errors,[]);

  console.log('Chromium: inicio de sesión, idiomas, arrastrar, deshacer, tablet, móvil y publicación local correctos');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
