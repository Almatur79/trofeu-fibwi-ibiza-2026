const words={
 es:['Estadísticas de audiencia','Colaborar con estadísticas opcionales','Retirar consentimiento','Visitas','Visitantes estimados','Activos (5 min)','Pico (5 min)','Todo','Demostración','Pruebas técnicas','Público','Descargar CSV','Consultar','Desde','Hasta','Apartados','Dispositivos','Idiomas','Tráfico','Visitas por día y hora','Estimación por sesión de navegador. Sin geolocalización. Solo se cuenta el tráfico que acepta participar.','Peticiones fallidas: vuelve a consultar.'],
 ca:['Estadístiques d’audiència','Col·labora amb estadístiques opcionals','Retira el consentiment','Visites','Visitants estimats','Actius (5 min)','Pic (5 min)','Tot','Demostració','Proves tècniques','Públic','Descarrega CSV','Consulta','Des de','Fins a','Apartats','Dispositius','Idiomes','Trànsit','Visites per dia i hora','Estimació per sessió de navegador. Sense geolocalització. Només trànsit que hi dona consentiment.','Torna a consultar.'],
 en:['Audience statistics','Opt in to optional audience statistics','Withdraw consent','Visits','Estimated visitors','Active (5 min)','Peak (5 min)','All','Demo','Technical tests','Public','Download CSV','Apply','From','To','Sections','Devices','Languages','Traffic','Visits by day and hour','Browser-session estimate. No geolocation. Only opted-in traffic is counted.','Unable to load. Try again.'],
 pt:['Estatísticas de audiência','Participar nas estatísticas opcionais','Retirar consentimento','Visitas','Visitantes estimados','Ativos (5 min)','Pico (5 min)','Tudo','Demonstração','Testes técnicos','Público','Descarregar CSV','Consultar','De','Até','Secções','Dispositivos','Idiomas','Tráfego','Visitas por dia e hora','Estimativa por sessão do navegador. Sem geolocalização. Só se conta o tráfego que aceita participar.','Volte a consultar.'],
 uz:['Auditoriya statistikasi','Ixtiyoriy statistikaga rozilik berish','Rozilikni qaytarib olish','Tashriflar','Taxminiy tashrifchilar','Faol (5 daqiqa)','Eng yuqori (5 daqiqa)','Barchasi','Namoyish','Texnik sinovlar','Ommaviy','CSV yuklash','Ko‘rish','Boshlanish','Tugash','Bo‘limlar','Qurilmalar','Tillar','Trafik','Kun va soat bo‘yicha tashriflar','Brauzer seansi bo‘yicha taxmin. Geolokatsiya yo‘q. Faqat rozilik bergan trafik hisoblanadi.','Qayta urinib ko‘ring.'],
};
export function audienceWords(language){return words[language]||words.es}
const privacyTitles={es:'Preferencias de privacidad',ca:'Preferències de privacitat',en:'Privacy preferences',pt:'Preferências de privacidade',uz:'Maxfiylik sozlamalari'};
const retention={
 es:'Caduca en 30 días. Puedes retirar tu consentimiento en este menú.',
 ca:'Caduca al cap de 30 dies. Pots retirar el consentiment des d’aquest menú.',
 en:'Records expire after 30 days. You can withdraw consent here.',
 pt:'Os registos expiram em 30 dias. Pode retirar o consentimento aqui.',
 uz:'Ma’lumot 30 kundan keyin o‘chiriladi. Rozilikni bu yerda qaytarib olishingiz mumkin.',
};
const sectionNames={
 es:['Inicio','Partidos','Clasificación','Equipos','Eliminatorias','Grupos','Campos','Favoritos','Noticias','Descubre Ibiza','Más'],
 ca:['Inici','Partits','Classificació','Equips','Eliminatòries','Grups','Camps','Preferits','Notícies','Descobreix Eivissa','Més'],
 en:['Home','Matches','Standings','Teams','Knockouts','Groups','Venues','Favourites','News','Discover Ibiza','More'],
 pt:['Início','Jogos','Classificação','Equipas','Eliminatórias','Grupos','Campos','Favoritos','Notícias','Descobre Ibiza','Mais'],
 uz:['Bosh sahifa','O‘yinlar','Jadval','Jamoalar','Pley-off','Guruhlar','Maydonlar','Sevimlilar','Yangiliklar','Ibizani kashf eting','Yana'],
};
const sectionKeys=['home','matches','standings','teams','knockouts','groups','venues','favorites','news','ibiza','more'];
const exportNotice={
 es:'Los lotes confirmados se conservan en Supabase. Los últimos segundos pueden tardar en aparecer. Exporta el CSV al cierre del torneo.',
 ca:'Els lots confirmats es conserven a Supabase. Les darreres dades poden trigar uns segons. Exporta el CSV al tancament del torneig.',
 en:'Confirmed batches are stored in Supabase. Recent activity can take a few seconds to appear. Export the CSV after the tournament.',
 pt:'Os lotes confirmados ficam em Supabase. Os últimos dados podem demorar alguns segundos. Exporte o CSV no fim do torneio.',
 uz:'Tasdiqlangan paketlar Supabase’da saqlanadi. Oxirgi ma’lumotlar bir necha soniyada ko‘rinadi. Turnir yakunida CSV yuklab oling.',
};
const key='trofeu-audience-consent-v1';
let visitor='',lastPage='';
function permitted(){
 return navigator.globalPrivacyControl!==true && navigator.doNotTrack!=='1';
}
function getVisitor(){
 if(!permitted())return '';
 try{return sessionStorage.getItem(key)||''}catch{return ''}
}
export function attachAudienceConsent(host,language,section){
 if(!permitted())return;
 const t=audienceWords(language), box=document.createElement('details'), summary=document.createElement('summary');
 summary.textContent=privacyTitles[language]||privacyTitles.es;box.append(summary);
 const detail=document.createElement('p');detail.textContent=t[20]+' '+(retention[language]||retention.es);
 const button=document.createElement('button');button.type='button';
 visitor=getVisitor();
 const label=()=>{button.textContent=visitor?t[2]:t[1];};
 label();box.append(detail,button);host.append(box);
 button.onclick=()=>{
  try{
   if(visitor){sessionStorage.removeItem(key);visitor='';lastPage='';}
   else {
    const id=crypto.randomUUID().replaceAll('-','');
    sessionStorage.setItem(key,id);visitor=id;
    recordAudience(section,language);
   }
   label();
  }catch{}
 };
}

export function recordAudience(page,language,heartbeat=false){
 const id=getVisitor();
 if(!id||document.hidden||(!heartbeat&&lastPage===page))return;
 if(!heartbeat)lastPage=page;
 const device=innerWidth<600?'mobile':innerWidth<1024?'tablet':'desktop';
 void fetch('/api/audiencia/visita',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({visitor:id,page:heartbeat?'active':page,language,device}),cache:'no-store',keepalive:true})
  .catch(()=>{});
}

export function mountAudience(host,language,read){
 const t=audienceWords(language);
 const el=(tag,text='')=>{const n=document.createElement(tag);n.textContent=text;return n;};
 const form=el('form'), from=el('input'), to=el('input'), channel=el('select');
 from.type=to.type='date';from.required=to.required=true;
 const today=new Date(),date=date=>date.toLocaleDateString('sv-SE',{timeZone:'Europe/Madrid'});
 const end=date(today),start=date(new Date(today.getTime()-6*86400000));
 from.value=start;to.value=end;
 const channels=['all','demo','technical','public'];
 channels.forEach((value,i)=>channel.add(new Option(t[7+i],value)));
 const field=(label,control)=>{const n=el('label',label+' ');n.append(control);return n;};
 const query=el('button',t[12]), save=el('button',t[11]), status=el('p'), report=el('div');
 save.type='button';save.disabled=true;status.setAttribute('role','status');
 form.append(field(t[13],from),field(t[14],to),field(t[18],channel),query,save);
 host.append(el('h3',t[0]),el('p',t[20]),el('p',exportNotice[language]||exportNotice.es),form,status,report);
 let current,selection;
 // Use UTC bounds and show the reporting time zone in charts and exports.
 const lower=value=>value+'T00:00:00Z';
 form.onsubmit=async event=>{
  event.preventDefault();query.disabled=true;save.disabled=true;status.textContent='';report.replaceChildren();
  try{
   const until=new Date(lower(to.value));until.setUTCDate(until.getUTCDate()+1);
   const p=new URLSearchParams({start:lower(from.value),end:until.toISOString(),channel:channel.value});
   current=await read('/api/organizacion/audiencia?'+p);
   selection=[from.value,to.value,channel.value];
   const cards=el('div');cards.className='private-grid';
   ['visits','unique','active','peak'].forEach((key,i)=>{
    const card=el('div',t[3+i]+' · '+current[key]);card.className='private-card';cards.append(card);
   });
   report.append(cards);
   for(const [key,i] of [['days',19],['hours',19],['pages',15],['devices',16],['languages',17],['channels',18]]){
    const group=el('section');group.append(el('h4',t[i]+(key==='hours'?' · UTC / 1 h':key==='days'?' · UTC / 24 h':'')));
    const values=Object.entries(current[key]);
    if(!['hours','days'].includes(key))values.sort((a,b)=>b[1]-a[1]);
    const max=Math.max(1,...values.map(([,n])=>n));
    for(const [label,n] of values){
     const section=(sectionNames[language]||sectionNames.es)[sectionKeys.indexOf(label)];
     const row=el('div',(key==='pages'?section||label:key==='channels'?t[7+channels.indexOf(label)]:label)+' · '+n);
     if(['hours','days'].includes(key)){
      const bar=el('meter');bar.min=0;bar.max=max;bar.value=n;bar.setAttribute('aria-label',label);row.append(' ',bar);
     }
     group.append(row);
    }
    report.append(group);
   }
   save.disabled=false;
  }catch{status.textContent=t[21];}
  finally{query.disabled=false;}
 };
 save.onclick=()=>{
  if(!current)return;
  const lines=[['Métrica','Periodo UTC / categoría','Valor'],['desde',selection[0],''],['hasta',selection[1],''],
   ['tráfico',selection[2],'']];
  for(const [metric,value] of Object.entries(current)){
   if(typeof value==='object')for(const [label,n] of Object.entries(value))lines.push([metric,label,n]);
   else lines.push([metric,'',value]);
  }
  const csv=lines.map(row=>row.map(cell=>'"'+String(cell).replaceAll('"','""')+'"').join(';')).join('\r\n');
  const url=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));
  const link=el('a');link.href=url;link.download='audiencia-trofeu.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 };
 form.requestSubmit();
}
