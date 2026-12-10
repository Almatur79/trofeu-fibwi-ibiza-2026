import {previewWorkbook} from './roster-workbook.mjs';
import {confirmRoster} from './roster-confirm.mjs';
export function mountRosterAdmin(host,{teams,XLSX,readWorkbook,loadExisting,downloadTemplate,client,isAuthorized,isPreproduction}){
 if(isPreproduction!==true || !isAuthorized()) throw new Error('Entorno o permisos incorrectos');
 const el=(tag,text='')=>{const n=document.createElement(tag);n.textContent=text;return n};
 const select=el('select'),file=el('input'),status=el('p'),output=el('div'),check=el('input'),label=el('label','Confirmo la importación sin publicación automática '),save=el('button','Guardar plantilla');
 select.setAttribute('aria-label','Equipo');file.type='file';file.accept='.xlsx';file.setAttribute('aria-label','Plantilla Excel');check.type='checkbox';label.append(check);save.type='button';save.disabled=true;status.setAttribute('role','status');
 select.append(new Option('Selecciona equipo',''));for(const t of teams)select.append(new Option(t.name+' · '+t.category_id,t.id));
 const download=el('button','Descargar plantilla Excel');download.type='button';
 download.onclick=async()=>{
  if(!isAuthorized()||!host.isConnected)return;
  download.disabled=true;
  try{await downloadTemplate();}
  catch(e){if(host.isConnected)status.textContent=e.message}
  finally{download.disabled=false}
 };
 host.replaceChildren(el('h3','Importar plantilla'),download,select,file,status,output,label,save);
 let current=null,revision=0,busy=false;
 const update=()=>{save.disabled=busy||!current?.preview.canConfirm||!check.checked||!isAuthorized()};
 async function refresh(){
  const rev=++revision;current=null;check.checked=false;output.replaceChildren();update();
  const team=teams.find(t=>t.id===select.value),f=file.files[0];if(!team||!f)return;
  try{
   if(!isAuthorized()||!host.isConnected)throw new Error('Sesión no válida');
   if(!/\.xlsx$/i.test(f.name)||f.size>2097152)throw new Error('Archivo incorrecto');
   status.textContent='Validando…';
   const existing=await loadExisting(team.id);
   const bytes=new Uint8Array(await f.arrayBuffer());
   let decoder=XLSX;
   if(readWorkbook){
    const matrices=await readWorkbook(bytes);
    const Sheets=Object.fromEntries(['Jugadores','Entrenadores'].map(name=>{
     const matrix=matrices[name];
     if(!Array.isArray(matrix)||matrix.length<1||matrix.length>1001||matrix.some(row=>!Array.isArray(row)||row.length!==4))throw new Error('Respuesta Excel inválida');
     return [name,{'!ref':'A1:D'+matrix.length,matrix}];
    }));
    decoder={read:()=>({Sheets}),utils:{decode_range:ref=>({s:{r:0,c:0},e:{r:Number(ref.split('D')[1])-1,c:3}}),sheet_to_json:sheet=>sheet.matrix}};
   }
   const preview=previewWorkbook(bytes,decoder,team,existing.players,existing.coaches);
   if(rev!==revision||!host.isConnected)return;
   current={team,preview};
   for(const e of preview.errors)output.append(el('p',e.sheet+' · fila '+e.row+': '+(e.issues||[e.issue]).join(', ')));
   for(const p of preview.players)output.append(el('p',p.shirt_number+' · '+p.full_name+' · '+p.action));
   for(const c of preview.coaches)output.append(el('p',c.full_name+' · '+c.role+' · '+c.action));
   status.textContent=preview.canConfirm?'Plantilla validada':'Corrige los errores antes de guardar';
  }catch(e){if(rev===revision)status.textContent=e.message}
  update();
 }
 select.onchange=file.onchange=refresh;check.onchange=update;
 save.onclick=async()=>{
  if(busy||!current?.preview.canConfirm||!check.checked||!isAuthorized()||!host.isConnected)return;
  busy=true;select.disabled=file.disabled=check.disabled=true;update();
  try{const result=await confirmRoster(client,current.team,current.preview,true);current=null;output.replaceChildren();file.value='';status.textContent='Guardados: '+result.players_inserted+' jugadores y '+result.coaches_inserted+' entrenadores';}
  catch(e){status.textContent=e.message}
  finally{busy=false;check.checked=false;select.disabled=file.disabled=check.disabled=false;update()}
 };
}
