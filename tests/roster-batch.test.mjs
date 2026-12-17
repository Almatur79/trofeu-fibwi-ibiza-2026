import test from 'node:test';
import assert from 'node:assert/strict';
import {batchFormat,parseRosterBatch,previewRosterBatch,confirmRosterBatch} from '../lib/roster-admin.mjs';

const teams=Array.from({length:16},(_,i)=>({id:'ficticio-'+i,name:'Equipo ficticio '+i,category_id:'u11'}));
const row=(t,i)=>({team_id:t.id,category_id:t.category_id,full_name:'Jugador ficticio '+i,shirt_number:i});
const coach=t=>({team_id:t.id,category_id:t.category_id,full_name:'Técnico ficticio',role:'Técnico'});
const entry=t=>({p_team:t.id,p_category:t.category_id,p_players:[row(t,1),row(t,2)],p_coaches:[coach(t)]});
const raw=()=>({format:batchFormat,teams:teams.map(entry)});
const parse=value=>parseRosterBatch(JSON.stringify(value),teams);
const empty=async()=>({players:[],coaches:[]});
const fake=(fn)=>({rpc:fn});
test('lote ficticio de 16 equipos valida y sólo llama RPC tras confirmación',async()=>{
 const batch=await previewRosterBatch(parse(raw()),empty,()=>true);assert.equal(batch.canConfirm,true);
 const calls=[];const client=fake(async(name,body)=>{calls.push(body);assert.equal(name,'import_roster');assert.equal(body.p_players.every(r=>!('published'in r)),true);assert.equal(body.p_coaches.every(r=>r.role==='Técnico'&&!('published'in r)),true);return{data:{players_inserted:2,coaches_inserted:1}}});
 assert.equal(calls.length,0);await assert.rejects(confirmRosterBatch(client,batch,false,()=>true));assert.equal(calls.length,0);
 const done=await confirmRosterBatch(client,batch,true,()=>true);assert.equal(done.results.length,16);assert.equal(calls.length,16);assert.equal(done.stopped,null);
});
for(const [label,mutate] of [
 ['formato',v=>v.format='otro'],
 ['equipo desconocido',v=>v.teams[0].p_team='desconocido'],
 ['equipo repetido',v=>v.teams[1]=v.teams[0]],
 ['categoría incorrecta',v=>v.teams[0].p_category='u12'],
 ['publicación inyectada',v=>v.teams[0].p_players[0].published=true],
 ['dato personal extra',v=>v.teams[0].p_players[0].dni='FICTICIO'],
 ['rol incorrecto',v=>v.teams[0].p_coaches[0].role='Entrenador'],
 ['equipo incoherente en fila',v=>v.teams[0].p_players[0].team_id='ficticio-2'],
 ['dorsal como texto',v=>v.teams[0].p_players[0].shirt_number='3'],
 ['fórmula en nombre',v=>v.teams[0].p_coaches[0].full_name='＋FICTICIO'],
 ['sin jugadores',v=>v.teams[0].p_players=[]],
 ['nulo',v=>v.teams[0].p_players[0]=null],
]){
 test('rechaza '+label,()=>{const v=raw();mutate(v);assert.throws(()=>parse(v))});
}
test('restricción de tamaño',()=>assert.throws(()=>parseRosterBatch(' '.repeat(2097153),teams)));
test('dorsal duplicado en un equipo bloquea todo el lote',async()=>{
 const v=raw();v.teams[1].p_players[1].shirt_number=1;
 const batch=await previewRosterBatch(parse(v),empty,()=>true);assert.equal(batch.canConfirm,false);assert.equal(batch.errors.length,1);
 let n=0;await assert.rejects(confirmRosterBatch(fake(async()=>{n++}),batch,true,()=>true));assert.equal(n,0);
});
test('conflicto con dorsal existente impide confirmar',async()=>{
 const b=await previewRosterBatch(parse(raw()),async(id)=>({players:id===teams[1].id?[{...row(teams[1],1),full_name:'Otro ficticio'}]:[],coaches:[]}),()=>true);assert.equal(b.canConfirm,false);
});
test('lote ya importado no repite RPC',async()=>{
 const b=await previewRosterBatch(parse(raw()),async(id)=>{const t=teams.find(t=>t.id===id);return{players:[row(t,1),row(t,2)],coaches:[coach(t)]}},()=>true);
 let n=0;const done=await confirmRosterBatch(fake(async()=>{n++}),b,true,()=>true);assert.equal(n,0);assert.equal(done.results.length,16);assert.ok(done.results.every(x=>x.alreadyLoaded));
});
test('fallo durante la segunda llamada detiene sin reintentar',async()=>{
 const b=await previewRosterBatch(parse(raw()),empty,()=>true);let n=0;
 const done=await confirmRosterBatch(fake(async()=>{if(++n===2)throw new Error('red ficticia');return{data:{players_inserted:2,coaches_inserted:1}}}),b,true,()=>true);
 assert.equal(n,2);assert.equal(done.results.length,1);assert.equal(done.stopped.id,teams[1].id);
});
test('sesión revocada detiene siguientes escrituras',async()=>{
 let alive=true,n=0;const b=await previewRosterBatch(parse(raw()),empty,()=>alive);
 const done=await confirmRosterBatch(fake(async()=>{n++;alive=false;return{data:{players_inserted:2,coaches_inserted:1}}}),b,true,()=>alive);
 assert.equal(n,1);assert.equal(done.results.length,1);assert.equal(done.stopped.id,teams[1].id);
});
test('sesión no válida impide vista previa',async()=>{
 await assert.rejects(previewRosterBatch(parse(raw()),empty,()=>false));
});
