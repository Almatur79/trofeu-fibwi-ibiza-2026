/* Candidate client, not wired to the active application. */
const pages = new Set(['home','matches','standings','teams','knockouts','groups','venues','favorites','news','ibiza','more']);
const optOutKey = 'trofeu-audience-optout-v2';
const legacyKey = 'trofeu-audience-consent-v1';
export const labels = {
 es:{privacy:'Privacidad',notice:'Medimos las consultas por sección, día, hora y tipo de dispositivo con fines estadísticos. No identificamos visitantes. Los contadores se conservan hasta 30 días. Puedes desactivar esta medición.',pause:'Desactivar estadísticas',resume:'Activar estadísticas',paused:'Medición desactivada. Se respeta también la preferencia de privacidad de tu navegador.',title:'Estadísticas de audiencia',views:'Consultas de secciones registradas',unknown:'Visitantes únicos, simultáneos y ubicación: no disponibles.',partial:'Recuento parcial de consultas, no de personas. Puede omitir tráfico en picos de demanda.',days:'Consultas por día (UTC)',hours:'Consultas por hora (UTC)',pages:'Apartados',devices:'Dispositivos',public:'Público',technical:'Pruebas técnicas',demo:'Demostración',apply:'Consultar',download:'Descargar CSV',from:'Desde (UTC)',to:'Hasta (UTC)',channel:'Tráfico',error:'No se han podido consultar las estadísticas.'},
 ca:{privacy:'Privadesa',notice:'Mesuram les consultes per apartat, dia, hora i tipus de dispositiu amb finalitats estadístiques. No identificam visitants. Conservam els comptadors fins a 30 dies. Pots desactivar aquest mesurament.',pause:'Desactiva les estadístiques',resume:'Activa les estadístiques',paused:'Mesurament desactivat. També respectam la preferència de privadesa del navegador.',title:'Estadístiques d’audiència',views:'Consultes registrades per apartat',unknown:'Visitants únics, simultanis i ubicació: no disponibles.',partial:'Recompte parcial de consultes, no de persones. Pot ometre trànsit durant pics de demanda.',days:'Consultes per dia (UTC)',hours:'Consultes per hora (UTC)',pages:'Apartats',devices:'Dispositius',public:'Públic',technical:'Proves tècniques',demo:'Demostració',apply:'Consulta',download:'Descarrega CSV',from:'Des de (UTC)',to:'Fins a (UTC)',channel:'Trànsit',error:'No s’han pogut consultar les estadístiques.'},
 en:{privacy:'Privacy',notice:'We count section views by day, hour and device type for statistics. We do not identify visitors. Counters are retained for up to 30 days. You can turn off measurement.',pause:'Turn off statistics',resume:'Turn on statistics',paused:'Measurement disabled. We also honour browser privacy preferences.',title:'Audience statistics',views:'Recorded section views',unknown:'Unique visitors, concurrent visitors and location: unavailable.',partial:'Partial count of views, not people. Some traffic may be omitted at busy times.',days:'Views per day (UTC)',hours:'Views per hour (UTC)',pages:'Sections',devices:'Devices',public:'Public',technical:'Technical tests',demo:'Demo',apply:'View',download:'Download CSV',from:'From (UTC)',to:'To (UTC)',channel:'Traffic',error:'Could not load statistics.'},
 pt:{privacy:'Privacidade',notice:'Contamos as consultas por secção, dia, hora e tipo de dispositivo para fins estatísticos. Não identificamos visitantes. Os contadores são conservados até 30 dias. Pode desativar a medição.',pause:'Desativar estatísticas',resume:'Ativar estatísticas',paused:'Medição desativada. Respeitamos também a preferência de privacidade do navegador.',title:'Estatísticas de audiência',views:'Consultas de secções registadas',unknown:'Visitantes únicos, simultâneos e localização: indisponíveis.',partial:'Contagem parcial de consultas, não de pessoas. Pode omitir tráfego nos picos de procura.',days:'Consultas por dia (UTC)',hours:'Consultas por hora (UTC)',pages:'Secções',devices:'Dispositivos',public:'Público',technical:'Testes técnicos',demo:'Demonstração',apply:'Consultar',download:'Descarregar CSV',from:'De (UTC)',to:'Até (UTC)',channel:'Tráfego',error:'Não foi possível consultar as estatísticas.'},
 uz:{privacy:'Maxfiylik',notice:'Statistika uchun bo‘lim ko‘rishlarini kun, soat va qurilma turi bo‘yicha hisoblaymiz. Tashrifchilarni aniqlamaymiz. Hisoblagichlar 30 kungacha saqlanadi. Hisoblashni o‘chirishingiz mumkin.',pause:'Statistikani o‘chirish',resume:'Statistikani yoqish',paused:'Hisoblash o‘chirilgan. Brauzeringiz maxfiylik sozlamalari ham hisobga olinadi.',title:'Auditoriya statistikasi',views:'Qayd etilgan bo‘lim ko‘rishlari',unknown:'Noyob va bir vaqtdagi tashrifchilar, joylashuv: mavjud emas.',partial:'Odamlar emas, ko‘rishlar qisman hisoblanadi. Yuklama yuqori bo‘lganda ayrim so‘rovlar hisobga olinmasligi mumkin.',days:'Kun bo‘yicha (UTC)',hours:'Soat bo‘yicha (UTC)',pages:'Bo‘limlar',devices:'Qurilmalar',public:'Ommaviy',technical:'Texnik sinovlar',demo:'Namoyish',apply:'Ko‘rish',download:'CSV yuklash',from:'Boshlanish (UTC)',to:'Tugash (UTC)',channel:'Trafik',error:'Statistikani yuklab bo‘lmadi.'}
};
const platform = {
 navigator:()=>globalThis.navigator,document:()=>globalThis.document,
 storage:()=>globalThis.localStorage,legacy:()=>globalThis.sessionStorage,
 width:()=>globalThis.innerWidth,send:(...args)=>globalThis.fetch(...args),
};
export function createAudienceClient(env=platform){
 let lastPage='', localPause=false, legacyCleared=false;
 const browserBlocks=()=>env.navigator()?.globalPrivacyControl===true||env.navigator()?.doNotTrack==='1';
 const blocked=()=>{
  if(localPause||browserBlocks())return true;
  try{return env.storage().getItem(optOutKey)==='1'}catch{return true}
 };
 // A user preference is the only persistent browser value; never write a
 // label/id, and never read the old random visitor identifier.
 function pause(value){
  localPause=Boolean(value);lastPage='';
  try{const store=env.storage();if(localPause)store.setItem(optOutKey,'1');else store.removeItem(optOutKey);}catch{}
  return blocked();
 }
 function record(page,language,heartbeat=false){
  if(!legacyCleared){try{env.legacy().removeItem(legacyKey);legacyCleared=true}catch{}}
  if(heartbeat||!pages.has(page)||blocked()||env.document()?.hidden||lastPage===page)return false;
  const width=env.width();if(!Number.isFinite(width))return false;
  const device=width<600?'mobile':width<1024?'tablet':'desktop';
  lastPage=page;
  // Public views send no cookies/auth credentials and no referrer. Network
  // failures are ignored and never trigger automatic replay or extra traffic.
  try{
   Promise.resolve(env.send('/api/audiencia/visita',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({page,device}),cache:'no-store',keepalive:true,credentials:'omit',referrerPolicy:'no-referrer'})).catch(()=>{});
   return true;
  }catch{return false}
 }
 return {record,pause,blocked,browserBlocks};
}
const client=createAudienceClient();
export const recordAudience=(page,language,heartbeat=false)=>globalThis.TROFEU_AUDIENCIA_AGREGADA===true&&client.record(page,language,heartbeat);
export function attachAudienceConsent(host,language){
 if(globalThis.TROFEU_AUDIENCIA_AGREGADA!==true){host.hidden=true;return;}
 const t=labels[language]||labels.es;
 const box=document.createElement('details'), summary=document.createElement('summary');summary.textContent=t.privacy;
 const detail=document.createElement('p');detail.textContent=t.notice;
 const note=document.createElement('p'), button=document.createElement('button');button.type='button';
 const update=()=>{const disabled=client.blocked();button.textContent=disabled?t.resume:t.pause;button.disabled=client.browserBlocks();note.textContent=disabled?t.paused:''};
 button.onclick=()=>{client.pause(!client.blocked());update()};update();box.append(summary,detail,button,note);host.append(box);
}
const sections={
 es:['Inicio','Partidos','Clasificación','Equipos','Eliminatorias','Grupos','Campos','Favoritos','Noticias','Descubre Ibiza','Más'],
 ca:['Inici','Partits','Classificació','Equips','Eliminatòries','Grups','Camps','Preferits','Notícies','Descobreix Eivissa','Més'],
 en:['Home','Matches','Standings','Teams','Knockouts','Groups','Venues','Favourites','News','Discover Ibiza','More'],
 pt:['Início','Jogos','Classificação','Equipas','Eliminatórias','Grupos','Campos','Favoritos','Notícias','Descobrir Ibiza','Mais'],
 uz:['Bosh sahifa','O‘yinlar','Jadval','Jamoalar','Pley-off','Guruhlar','Maydonlar','Sevimlilar','Yangiliklar','Ibizani kashf eting','Yana']
};
const devices={es:['Móvil','Tableta','Ordenador'],ca:['Mòbil','Tauleta','Ordinador'],en:['Mobile','Tablet','Desktop'],pt:['Telemóvel','Tablet','Computador'],uz:['Mobil','Planshet','Kompyuter']};
const metrics=['days','hours','pages','devices'];
const validCount=n=>Number.isSafeInteger(n)&&n>=0;
// Reject reports from the old identifier-based implementation. This prevents
// accidental mixing when an older server is paired with this candidate UI.
export function validateAggregateReport(r){
 if(!r||r.coverage!=='best_effort_page_views'||!validCount(r.visits)||['unique','active','peak','geography'].some(k=>r[k]!==null))throw Error('wrong audience report');
 const result={visits:r.visits};
 for(const metric of metrics){
  const obj=r[metric];if(!obj||typeof obj!=='object'||Array.isArray(obj))throw Error('wrong metric');
  const entries=Object.entries(obj);
  for(const [key,n] of entries){
   if(!validCount(n)||!(metric==='days'?/^\d{4}-\d{2}-\d{2}$/.test(key):metric==='hours'?/^\d{4}-\d{2}-\d{2}T\d{2}:00Z$/.test(key):metric==='pages'?pages.has(key):['mobile','tablet','desktop'].includes(key)))throw Error('bad metric');
  }
  if(entries.reduce((sum,[,n])=>sum+n,0)!==r.visits)throw Error('inconsistent aggregate totals');
  result[metric]=Object.fromEntries(entries);
 }
 return result;
}
export function aggregateCSV(result,selection){
 const lines=[['Métrica','Periodo UTC / categoría','Valor'],['desde',selection[0],''],['hasta',selection[1],''],['tráfico',selection[2],''],['consultas','',result.visits]];
 for(const key of metrics)for(const [label,n] of Object.entries(result[key]))lines.push([key,label,n]);
 return lines.map(row=>row.map(cell=>'"'+String(cell).replaceAll('"','""')+'"').join(';')).join('\r\n');
}
export function mountAudience(host,language,read){
 const t=labels[language]||labels.es, el=(tag,txt='')=>{const n=document.createElement(tag);n.textContent=txt;return n};
 const form=el('form'), from=el('input'), to=el('input'), channel=el('select');from.type=to.type='date';from.required=to.required=true;
 const today=new Date(),date=d=>d.toISOString().slice(0,10);from.value=date(new Date(today.getTime()-6*86400000));to.value=date(today);
 for(const value of ['public','demo','technical'])channel.add(new Option(t[value],value));
 const field=(title,control)=>{const label=el('label',title+' ');label.append(control);return label};
 const query=el('button',t.apply),save=el('button',t.download),status=el('p'),report=el('div');save.type='button';save.disabled=true;status.setAttribute('role','status');
 form.append(field(t.from,from),field(t.to,to),field(t.channel,channel),query,save);host.append(el('h3',t.title),el('p',t.partial),el('p',t.unknown),form,status,report);
 let current,selection;
 form.onsubmit=async event=>{
  event.preventDefault();query.disabled=true;save.disabled=true;current=null;status.textContent='';report.replaceChildren();
  try{
   const start=from.value+'T00:00:00Z', until=new Date(to.value+'T00:00:00Z');until.setUTCDate(until.getUTCDate()+1);
   const p=new URLSearchParams({start,end:until.toISOString(),channel:channel.value});
   current=validateAggregateReport(await read('/api/organizacion/audiencia?'+p));selection=[from.value,to.value,channel.value];
   const card=el('div',t.views+' · '+current.visits);card.className='private-card';report.append(card);
   for(const key of metrics){
    const group=el('section');group.append(el('h4',t[key]));const values=Object.entries(current[key]);
    if(key==='days'||key==='hours')values.sort((a,b)=>a[0].localeCompare(b[0]));else values.sort((a,b)=>b[1]-a[1]);
    for(const [label,n] of values){const text=key==='pages'?(sections[language]||sections.es)[[...pages].indexOf(label)]:key==='devices'?(devices[language]||devices.es)[['mobile','tablet','desktop'].indexOf(label)]:label;group.append(el('div',text+' · '+n));}
    report.append(group);
   }save.disabled=false;
  }catch{status.textContent=t.error;current=null;}finally{query.disabled=false;}
 };
 save.onclick=()=>{if(!current)return;const url=URL.createObjectURL(new Blob(['\ufeff'+aggregateCSV(current,selection)],{type:'text/csv;charset=utf-8'}));const link=el('a');link.href=url;link.download='audiencia-trofeu-agregada.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
 form.requestSubmit();
}
