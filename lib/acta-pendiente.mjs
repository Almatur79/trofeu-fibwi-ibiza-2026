const prefix='trofeu-acta-v2:';
const endpoints={
 '/sandbox/rest/v1/rpc/operator_add_event':'p_request_id',
 '/sandbox/rest/v1/match_events':'request_id',
};

export function pendingEvents(storage,actor){
 const result=[];
 for(let i=0;i<storage.length;i++){
  const key=storage.key(i);
  if(!key?.startsWith(prefix))continue;
  try{
   const row=JSON.parse(storage.getItem(key));
   if(row?.actor===actor&&Object.hasOwn(endpoints,row.url)&&row.key===endpoints[row.url]&&typeof row.id==='string')
    result.push({...row,cacheKey:key});
  }catch{}
 }
 return result;
}

export async function saveEvent({storage,actor,url,body,key,send,uuid,legacyId}){
 if(!actor||!Object.hasOwn(endpoints,url)||endpoints[url]!==key)throw Error('Acta inválida.');
 const previous=pendingEvents(storage,actor).find(row=>row.url===url&&
   JSON.stringify(row.body)===JSON.stringify(body));
 const id=previous?.id||legacyId||uuid();
 const cacheKey=prefix+id;
 try{storage.setItem(cacheKey,JSON.stringify({actor,url,body,key,id}));}
 catch{throw Error('No se pudo conservar el acontecimiento en este dispositivo. No se envió.');}
 return retryEvent(storage,{cacheKey,url,body,key,id},send);
}

export async function retryEvent(storage,row,send){
 try{
  const result=await send(row.url,{...row.body,[row.key]:row.id});
  storage.removeItem(row.cacheKey);
  return result;
 }catch(error){
  if([400,404,415,422].includes(error.status))storage.removeItem(row.cacheKey);
  throw error;
 }
}
