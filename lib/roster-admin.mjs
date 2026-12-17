import {previewWorkbook} from './roster-workbook.mjs';
import {confirmRoster} from './roster-confirm.mjs';
import {previewRoster} from './roster-preview.mjs';
import {previewCoaches} from './coach-preview.mjs';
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
 let current=null,revision=0,busy=false,batchBusy=false,batchControl;
 const update=()=>{save.disabled=busy||batchBusy||!current?.preview.canConfirm||!check.checked||!isAuthorized();select.disabled=file.disabled=check.disabled=busy||batchBusy;batchControl?.update()};
 batchControl=mountRosterBatchAdmin(host,{teams,loadExisting,client,isAuthorized,isOtherBusy:()=>busy,onBusyChange:value=>{batchBusy=value;update()}});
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
  if(busy||batchBusy||!current?.preview.canConfirm||!check.checked||!isAuthorized()||!host.isConnected)return;
  busy=true;select.disabled=file.disabled=check.disabled=true;update();
  try{const result=await confirmRoster(client,current.team,current.preview,true);current=null;output.replaceChildren();file.value='';status.textContent='Guardados: '+result.players_inserted+' jugadores y '+result.coaches_inserted+' entrenadores';}
  catch(e){status.textContent=e.message}
  finally{busy=false;check.checked=false;select.disabled=file.disabled=check.disabled=false;update()}
 };
}



export const batchFormat='trofeu-rosters-v1';
const maxBytes=2097152;
const exact=(value,keys)=>value!==null&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).length===keys.length&&keys.every(k=>Object.hasOwn(value,k));
const validTeam=t=>t&&typeof t.id==='string'&&typeof t.category_id==='string';

// The file contains roster rows only. Never accept publication flags or unknown fields.
export function parseRosterBatch(text,teams){
 if(typeof text!=='string'||new TextEncoder().encode(text).length>maxBytes)throw new Error('Archivo JSON demasiado grande');
 let raw;try{raw=JSON.parse(text.replace(/^\uFEFF/,''))}catch{throw new Error('JSON no válido')}
 if(!exact(raw,['format','teams'])||raw.format!==batchFormat||!Array.isArray(raw.teams)||!raw.teams.length||raw.teams.length>teams.length)throw new Error('Formato o número de equipos incorrecto');
 const inventory=new Map(teams.filter(validTeam).map(t=>[t.id,t])),seen=new Set(),entries=[];
 let rows=0;
 for(const entry of raw.teams){
  if(!exact(entry,['p_team','p_category','p_players','p_coaches'])||typeof entry.p_team!=='string'||typeof entry.p_category!=='string'||!Array.isArray(entry.p_players)||!Array.isArray(entry.p_coaches))throw new Error('Entrada de equipo incorrecta');
  const team=inventory.get(entry.p_team);
  if(!team||team.category_id!==entry.p_category||seen.has(team.id))throw new Error('Equipo desconocido, categoría incorrecta o equipo repetido');
  seen.add(team.id);
  if(!entry.p_players.length||entry.p_players.length>99||entry.p_coaches.length>100)throw new Error('Número de filas incorrecto');
  rows+=entry.p_players.length+entry.p_coaches.length;if(rows>6000)throw new Error('Límite de registros excedido');
  const safeName=v=>typeof v==='string'&&v.trim().length>0&&v.length<=150&&!/^[=+@-]/.test(v.normalize('NFKC').replace(/^[\p{White_Space}\p{Cf}\p{Cc}]+/u,''));
  const base=(r,keys)=>exact(r,keys)&&r.team_id===team.id&&r.category_id===team.category_id&&safeName(r.full_name);
  if(entry.p_players.some(r=>!base(r,['team_id','category_id','full_name','shirt_number'])||!Number.isSafeInteger(r.shirt_number)))throw new Error('Fila de jugador incorrecta');
  if(entry.p_coaches.some(r=>!base(r,['team_id','category_id','full_name','role'])||r.role!=='Técnico'))throw new Error('Fila de técnico incorrecta: utiliza el rol Técnico');
  entries.push({team,players:entry.p_players,coaches:entry.p_coaches});
 }
 return entries;
}
export async function previewRosterBatch(entries,loadExisting,isAuthorized){
 const errors=[],items=[];
 for(const entry of entries){
  if(!isAuthorized())throw new Error('Sesión no válida');
  const {team}=entry;
  const existing=await loadExisting(team.id);
  if(!isAuthorized())throw new Error('Sesión no válida');
  if(!existing||!Array.isArray(existing.players)||!Array.isArray(existing.coaches))throw new Error('Respuesta de plantillas incorrecta');
  const p=previewRoster(entry.players,team,existing.players);
  const c=previewCoaches(entry.coaches,team,existing.coaches);
  const issueList=[...p.errors.map(e=>({sheet:'Jugadores',...e})),...c.errors.map(e=>({sheet:'Técnicos',...e}))];
  if(!p.canConfirm||!c.canConfirm){errors.push({team,issues:issueList.map(e=>e.sheet+' · fila '+(e.row??'—')+': '+e.issues.join(', '))});}
  items.push({team,preview:{canConfirm:p.canConfirm&&c.canConfirm,errors:issueList,players:p.valid,coaches:c.valid}});
 }
 return {items,errors,canConfirm:items.length>0&&errors.length===0};
}
export async function confirmRosterBatch(client,batch,confirmed,isAuthorized,onProgress=()=>{}){
 if(confirmed!==true||batch?.canConfirm!==true||!Array.isArray(batch.items)||!batch.items.length||!Array.isArray(batch.errors)||batch.errors.length)throw new Error('Confirmación o validación pendiente');
 const results=[];
 for(const {team,preview} of batch.items){
  if(!isAuthorized())return {results,stopped:team,reason:'Sesión no válida; selecciona el archivo de nuevo'};
  try{
   const hasNew=[...preview.players,...preview.coaches].some(r=>r.action==='insert');
   const result=hasNew?await confirmRoster(client,team,preview,true):{players_inserted:0,coaches_inserted:0};
   if(!result||!Number.isSafeInteger(result.players_inserted)||!Number.isSafeInteger(result.coaches_inserted)||result.players_inserted<0||result.coaches_inserted<0||result.players_inserted>preview.players.length||result.coaches_inserted>preview.coaches.length)throw new Error('Respuesta de guardado no verificable');
   results.push({team,players:result.players_inserted,coaches:result.coaches_inserted,alreadyLoaded:!hasNew});
   onProgress(results.length,batch.items.length);
  }catch{
   // A transport failure may conceal a committed write. Never auto-retry.
   return {results,stopped:team,reason:'Guardado no confirmado; vuelve a seleccionar el archivo para cotejar lo guardado antes de continuar'};
  }
 }
 return {results,stopped:null};
}

export function mountRosterBatchAdmin(host,{teams,loadExisting,client,isAuthorized,isOtherBusy=()=>false,onBusyChange=()=>{}}){
 const el=(tag,text='')=>{const n=document.createElement(tag);n.textContent=text;return n};
 const box=el('details'),file=el('input'),status=el('p'),output=el('div'),check=el('input'),label=el('label','Confirmo importar todos los equipos validados sin publicar '),save=el('button','Guardar lote');
 file.type='file';file.accept='.json,application/json';file.setAttribute('aria-label','Lote de plantillas JSON');
 status.setAttribute('role','status');check.type='checkbox';label.append(check);save.type='button';save.disabled=true;
 box.append(el('summary','Importar varias plantillas (JSON)'),el('p','Selecciona un archivo de lote preparado por la organización. La carga no publica los nombres.'),file,status,output,label,save);host.append(box);
 let current=null,revision=0,busy=false;
 const authorized=()=>host.isConnected&&isAuthorized();
 const update=()=>{save.disabled=busy||isOtherBusy()||!current?.canConfirm||!check.checked||!authorized();file.disabled=busy||isOtherBusy();check.disabled=busy||isOtherBusy()};
 function showPreview(batch){
  output.replaceChildren();
  for(const {team,preview} of batch.items){
   const insert=rows=>rows.filter(r=>r.action==='insert').length;
   output.append(el('p',team.name+' · '+team.category_id+' — '+preview.players.length+' jugadores, '+preview.coaches.length+' técnicos; '+insert(preview.players)+' y '+insert(preview.coaches)+' nuevos'));
  }
  for(const error of batch.errors)for(const issue of error.issues)output.append(el('p',error.team.name+' · '+issue));
 }
 file.onchange=async()=>{
  const rev=++revision;current=null;check.checked=false;output.replaceChildren();update();
  const f=file.files?.[0];if(!f)return;
  try{
   if(!authorized())throw new Error('Sesión no válida');
   if(!/\.json$/i.test(f.name)||f.size>maxBytes)throw new Error('Selecciona un archivo JSON de hasta 2 MB');
   status.textContent='Validando equipos…';
   const entries=parseRosterBatch(await f.text(),teams);
   const preview=await previewRosterBatch(entries,loadExisting,()=>rev===revision&&authorized());
   if(rev!==revision||!authorized())return;
   current=preview;showPreview(preview);
   status.textContent=preview.canConfirm?'Lote validado: '+preview.items.length+' equipos':'Corrige el lote antes de guardar. No se ha importado nada.';
  }catch(e){if(rev===revision&&authorized())status.textContent=e.message}
  update();
 };
 check.onchange=update;
 save.onclick=async()=>{
  if(save.disabled||!authorized())return;
  busy=true;onBusyChange(true);update();
  const batch=current;current=null;
  try{
   const done=await confirmRosterBatch(client,batch,true,authorized,(i,n)=>{if(authorized())status.textContent='Guardados '+i+' de '+n+' equipos…'});
   if(!authorized())return;
   output.replaceChildren();
   for(const r of done.results)output.append(el('p',r.team.name+' · '+r.team.category_id+' — '+(r.alreadyLoaded?'Ya cargado; sin cambios':r.players+' jugadores y '+r.coaches+' técnicos nuevos')));
   const total=key=>done.results.reduce((n,r)=>n+r[key],0);
   status.textContent='Confirmados: '+done.results.length+' de '+batch.items.length+' equipos. '+total('players')+' jugadores y '+total('coaches')+' técnicos nuevos.'+(done.stopped?' Detenido en '+done.stopped.name+'. '+done.reason: ' Lote finalizado sin publicación automática.');
  }catch{if(authorized())status.textContent='Importación no confirmada. Selecciona de nuevo el archivo para cotejar lo guardado.'}
  finally{busy=false;check.checked=false;file.value='';onBusyChange(false);update()}
 };
 return {update};
}
