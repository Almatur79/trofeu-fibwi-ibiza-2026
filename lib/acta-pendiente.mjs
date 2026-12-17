const prefix='trofeu-acta-v2:';
const endpoints={
 '/sandbox/rest/v1/rpc/operator_add_event':'p_request_id',
 '/sandbox/rest/v1/match_events':'request_id',
 '/sandbox/rest/v1/rpc/operator_match_status':null,
 '/sandbox/rest/v1/rpc/cancel_match_event':null,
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

export function retryableActa(error){
 return error.status===undefined||[408,425,429].includes(error.status)||error.status>=500;
}

export async function saveEvent({storage,actor,url,body,key,send,uuid,legacyId,onQueued}){

 if(!actor||!Object.hasOwn(endpoints,url)||endpoints[url]!==key)throw Error('Acta inválida.');
 const previous=pendingEvents(storage,actor).find(row=>row.url===url&&
   JSON.stringify(row.body)===JSON.stringify(body));

 if(key===null&&url.endsWith('operator_match_status')&&!body.p_updated_at)throw Error('Falta la revisión del acta.');
 const id=previous?.id||legacyId||uuid();
 const cacheKey=prefix+id;
 try{storage.setItem(cacheKey,JSON.stringify({actor,url,body,key,id,review:previous?.review}));}
 catch{throw Error('No se pudo conservar el acontecimiento en este dispositivo. No se envió.');}
 onQueued?.();
 return retryEvent(storage,{cacheKey,url,body,key,id},send);
}

const sending = new Map();

export async function retryEvent(storage,row,send){
 if(sending.has(row.cacheKey))return sending.get(row.cacheKey);
 const attempt=(async()=>{
  try{
   const result=await send(row.url,row.key===null?row.body:{...row.body,[row.key]:row.id});
   storage.removeItem(row.cacheKey);
   return result;
  }catch(error){
   if(error.status!==401&&!retryableActa(error)){
    const saved=storage.getItem(row.cacheKey);
    if(saved)storage.setItem(row.cacheKey,JSON.stringify({...JSON.parse(saved),review:true}));
   }
   throw error;
  }
 })();
 sending.set(row.cacheKey,attempt);
 try{return await attempt;}finally{sending.delete(row.cacheKey);}
}
