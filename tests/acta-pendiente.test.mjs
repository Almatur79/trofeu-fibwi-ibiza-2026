import {test} from 'node:test';
import assert from 'node:assert/strict';
import {pendingEvents, retryEvent, saveEvent} from '../lib/acta-pendiente.mjs';

const memory = (data=new Map())=>({
 get length(){return data.size},
 key:i=>[...data.keys()][i],getItem:k=>data.get(k),
 setItem:(k,v)=>data.set(k,v),removeItem:k=>data.delete(k),
});
const url='/sandbox/rest/v1/rpc/operator_add_event';
const body={p_match_id:'amistoso',p_event_type:'goal'};
const offline=Object.assign(new Error('Desconectado'),{status:undefined});

test('pérdida de respuesta y reinicio conservan el identificador de un evento',async()=>{
 const data=new Map(),storage=memory(data),committed=new Set();
 const input={actor:'campo',url,body,key:'p_request_id',uuid:()=>'primer-id'};
 await assert.rejects(saveEvent({...input,storage,send:async(_,b)=>{committed.add(b.p_request_id);throw offline;}}));
 const restarted=memory(data);
 assert.equal(pendingEvents(restarted,'otro-operador').length,0);
 const [row]=pendingEvents(restarted,'campo');
 await assert.rejects(retryEvent(restarted,row,async()=>{throw Object.assign(Error('Caducó'),{status:401});}));
 assert.equal(pendingEvents(restarted,'campo').length,1);
 await retryEvent(restarted,row,async(_,b)=>{committed.add(b.p_request_id);});
 assert.deepEqual([...committed],['primer-id']);
 assert.equal(restarted.length,0);
});
test('almacenamiento ausente impide enviar una operación sin posibilidad de recuperación',async()=>{
 const storage={...memory(),setItem(){throw Error('Cuota');}};
 let sent=false;
 await assert.rejects(saveEvent({storage,actor:'campo',url,body,key:'p_request_id',uuid:()=>'id',
  send:async()=>{sent=true;}}),/No se envió/);
 assert.equal(sent,false);
});

test('un cambio de estado conserva su revisión y un conflicto requiere revisión manual',async()=>{
 const storage=memory();
 const values={p_match_id:'amistoso',p_status:'finished',p_updated_at:'revisión-original'};
 const route='/sandbox/rest/v1/rpc/operator_match_status';
 await assert.rejects(saveEvent({storage,actor:'campo',url:route,body:values,key:null,uuid:()=>'cierre',
  send:async(_,sent)=>{assert.deepEqual(sent,values);throw offline;}}));
 const [row]=pendingEvents(storage,'campo');
 assert.equal(row.review,undefined);
 await assert.rejects(retryEvent(storage,row,async(_,sent)=>{
  assert.deepEqual(sent,values);
  throw Object.assign(Error('Revisión obsoleta'),{status:409});
 }));
 assert.equal(pendingEvents(storage,'campo')[0].review,true);
});

test('dos reintentos locales simultáneos comparten la misma petición',async()=>{
 const storage=memory();
 let calls=0;
 const row={cacheKey:'pendiente',id:'mismo-id',url,body,key:'p_request_id'};
 const send=async()=>{calls++;await Promise.resolve();return {id:'mismo-id'}};
 assert.deepEqual(await Promise.all([retryEvent(storage,row,send),retryEvent(storage,row,send)]),
  [{id:'mismo-id'},{id:'mismo-id'}]);
 assert.equal(calls,1);
});

test('un acta a la espera de respuesta permanece pendiente hasta la confirmación',async()=>{
 const storage=memory();
 let acknowledge;
 const response=new Promise(resolve=>{acknowledge=resolve;});
 const operation=saveEvent({storage,actor:'campo',url,body,key:'p_request_id',
  uuid:()=>'confirmacion-lenta',send:()=>response});
 assert.equal(pendingEvents(storage,'campo')[0].id,'confirmacion-lenta');
 acknowledge({id:'confirmacion-lenta'});
 assert.deepEqual(await operation,{id:'confirmacion-lenta'});
 assert.deepEqual(pendingEvents(storage,'campo'),[]);
});
