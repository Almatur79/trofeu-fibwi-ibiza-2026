const {readFileSync}=require('node:fs');
const {chromium}=require('playwright');
const assert=require('node:assert/strict');

(async()=>{
 const {accounts}=JSON.parse(readFileSync(process.argv[2],'utf8'));
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox']});
 try{
  for(const [role,account] of Object.entries(accounts)){
   const page=await browser.newPage({viewport:{width:role==='field_operator'?390:1280,height:840}});
   const errors=[];
   page.on('pageerror',error=>errors.push(error.message));
   await page.goto('http://127.0.0.1:3010/');
   await page.getByRole('button',{name:'Acceso organización',exact:true}).click();
   await page.locator('input[type=email]').fill(account.email);
   await page.locator('input[type=password]').fill(account.password);
   await page.getByRole('button',{name:'Iniciar sesión',exact:true}).click();
   if(['communication','advertising'].includes(role)){
    await page.getByRole('button',{name:'Guardar contenido',exact:true}).waitFor();
    assert.equal(await page.getByRole('button',{name:'Planificador',exact:true}).count(),0);
   }else{
    await page.getByRole('button',{name:'Planificador',exact:true}).click();
    const planner=page.locator('.schedule-tool');
    await planner.locator('.planner-match').first().waitFor();
    assert.equal(await planner.getByRole('button',{name:'Publicar calendario',exact:true}).count(),
                 ['superadmin','admin'].includes(role)?1:0);
    if(role==='admin'){
     for(const [code,label] of [['es','Planificador'],['ca','Planificador'],['en','Scheduler'],['pt','Planeador'],['uz','Jadval tuzuvchi']]){
      await page.locator('#language').selectOption(code);
      await planner.getByRole('heading',{name:label,exact:true}).waitFor();
     }
     assert.ok((await page.locator('img').evaluateAll(nodes=>nodes.map(img=>img.complete&&img.naturalWidth>0))).every(Boolean));
    }
   }
   assert.deepEqual(errors,[]);
   console.log(role+': interfaz verificada');
   await page.close();
  }
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1;});
