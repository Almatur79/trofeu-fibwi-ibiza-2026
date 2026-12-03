const {readFileSync}=require('node:fs');
const {chromium,request}=require('playwright');
const assert=require('node:assert/strict');

(async()=>{
 const {db,accounts}=JSON.parse(readFileSync(process.argv[2],'utf8'));
 if(new URL(db).hostname!=='127.0.0.1'||!['/trofeu_fiabilidad_c','/trofeu_cert_regresion'].includes(new URL(db).pathname))throw Error('Se requiere la copia local desechable.');
 const base='http://127.0.0.1:3015';
 const client=await request.newContext({baseURL:base});
 async function token(role){
  const {email,password}=accounts[role];
  const res=await client.post('/sandbox/auth/v1/token',{data:{email,password}});
  assert.equal(res.status(),200);
  return 'Bearer '+(await res.json()).access_token;
 }
 const admin={Authorization:await token('admin')};
 const state=await (await client.get('/api/planificador/state',{headers:admin})).json();
 assert.equal(state.published,false);
 assert.equal((await client.post('/api/planificador/change',{headers:admin,data:{action:'publish',confirm:true,revision:state.revision}})).status(),200);
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox']});
 try{
  const page=await browser.newPage({viewport:{width:390,height:850}});
  page.on('dialog',d=>d.accept());
  async function login(){
   await page.getByRole('button',{name:'Acceso organización',exact:true}).click();
   await page.locator('input[type=email]').fill(accounts.field_operator.email);
   await page.locator('input[type=password]').fill(accounts.field_operator.password);
   await page.getByRole('button',{name:'Iniciar sesión',exact:true}).click();
   await page.locator('.operator-panel select').first().waitFor();
  }
  await page.goto(base);
  await login();
  const field=page.locator('.operator-panel');
  await field.getByRole('button',{name:'Iniciar partido',exact:true}).click();
  const fixture=await field.locator('select').first().inputValue();
  const player=field.getByRole('button',{name:'⚽ Gol',exact:true}).first();
  let firstId;
  await page.route('**/rpc/operator_add_event',async route=>{
   firstId=route.request().postDataJSON().p_request_id;
   const response=await route.fetch();
   assert.equal(response.status(),200);
   await route.abort('internetdisconnected');
  },{times:1});
  await player.click();
  await field.getByText('Revisa el historial antes de repetir.',{exact:false}).waitFor();
  await page.reload();
  await login();
  const repeated=page.waitForRequest(r=>r.url().endsWith('/rpc/operator_add_event'));
  await player.click();
  assert.equal((await repeated).postDataJSON().p_request_id,firstId);
  await field.getByText('Operación guardada',{exact:true}).waitFor();
  const rows=await (await client.get('/sandbox/rest/v1/matches',{params:{id:'eq.'+fixture}})).json();
  assert.equal(rows[0].home_score,1);
  const items=await (await client.get('/sandbox/rest/v1/match_events',{params:{match_id:'eq.'+fixture},headers:admin})).json();
  assert.equal(items.length,1);
  console.log('Chromium: la respuesta se perdió después del guardado, se recargó la página y el reenvío conservó un solo gol.');
 }finally{await browser.close();await client.dispose()}
})().catch(err=>{console.error(err);process.exitCode=1;});
