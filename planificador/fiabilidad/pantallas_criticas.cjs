const {readFileSync}=require('node:fs');
const {chromium}=require('playwright');
const assert=require('node:assert/strict');

(async()=>{
 const {db,accounts}=JSON.parse(readFileSync(process.argv[2],'utf8'));
 if(new URL(db).hostname!=='127.0.0.1'||new URL(db).pathname!=='/trofeu_certificacion')throw Error('Solo copia local');
 const axe=process.argv[3];
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox']});
 try{
  for(const [role,account] of Object.entries(accounts)){
   const width=['field_operator','advertising'].includes(role)?390:1280;
   const page=await browser.newPage({viewport:{width,height:900}});
   const errors=[];
   page.on('pageerror',error=>errors.push(error.message));
   if(axe)await page.addInitScript({path:axe});
   await page.goto('http://127.0.0.1:3017/');
   await page.getByText('Supabase conectado',{exact:false}).waitFor();
   await page.getByRole('button',{name:'Acceso organización',exact:true}).click();
   await page.locator('input[type=email]').fill(account.email);
   await page.locator('input[type=password]').fill(account.password);
   await page.getByRole('button',{name:'Iniciar sesión',exact:true}).click();
   if(['communication','advertising'].includes(role)){
    await page.getByRole('button',{name:'Guardar contenido',exact:true}).waitFor();
   }else{
    await page.getByRole('button',{name:'Planificador',exact:true}).click();
    await page.locator('.schedule-tool .planner-match').first().waitFor();
    assert.equal(await page.getByRole('button',{name:'Publicar calendario',exact:true}).count(),
                 ['superadmin','admin'].includes(role)?1:0);
   }
   assert.deepEqual(errors,[]);
   const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2);
   const audit=axe?await page.evaluate(async ()=>(await window.axe.run()).violations.map(v=>({
     regla:v.id,impacto:v.impact,elementos:v.nodes.map(n=>n.target)
   }))):null;
   console.log(JSON.stringify({rol:role,ancho:width,desbordamiento:overflow,axe:audit}),null);
   await page.close();
  }
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1;});
