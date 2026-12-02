const {chromium}=require('playwright');
const assert=require('node:assert/strict');

(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox']});
 try{
  for(const width of [390,768,1280]){
   const page=await browser.newPage({viewport:{width,height:850}});
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   if(width===390&&process.argv[2])await page.addInitScript({path:process.argv[2]});
   await page.goto('http://127.0.0.1:3013/');
   await page.getByText('Supabase conectado',{exact:false}).waitFor();
   const lang=page.locator('#language');
   await lang.focus();
   await lang.press('Home');
   for(const [index,code] of ['es','ca','en','pt','uz'].entries()){
    if(index)await lang.press('ArrowDown');
    assert.equal(await lang.inputValue(),code);
    await page.waitForFunction(value=>document.documentElement.lang===value,code);
   }
   await page.locator('#language').selectOption('es');
   const toggle=page.getByRole('button',{name:'Acceso organización',exact:true});
   await toggle.focus();
   await toggle.press('Enter');
   await page.locator('input[type=email]').waitFor({state:'visible'});
   await toggle.press('Enter');
   await page.locator('input[type=email]').waitFor({state:'hidden'});
   assert.ok((await page.locator('img').evaluateAll(nodes=>nodes.map(img=>img.complete&&img.naturalWidth>0))).every(Boolean));
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'horizontal overflow at '+width);
   assert.deepEqual(errors,[]);
   if(width===390&&process.argv[2]){
    const axe=await page.evaluate(()=>window.axe.run());
    console.log(JSON.stringify({width,axe:axe.violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>n.target)}))}));
   }
   console.log(width+' px: navegación por teclado, cinco idiomas, acceso, imágenes y anchura verificados.');
   await page.close();
  }
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
