const labels={
 es:['Planificador','Borrador de pruebas','Fecha','Sede','Campo','Categoría','Todos','Mover','Intercambiar','Bloquear / desbloquear','Cambiar por minutos','Minutos (+/−)','Aplicar al filtro','Cierre meteorológico','Inicio','Fin','Registrar cierre','Reabrir','Reorganizar','Historial','Deshacer','Exportar a Excel','Publicar en pruebas','¿Publicar el borrador en el calendario local de pruebas?','Sin conflictos bloqueantes','Solo lectura','Partido seleccionado','Actualizar','Montaje y llegadas a Sant Rafel · 20:30','Sin partidos','Edita los campos o arrastra un partido a otra ficha o franja.','Cargando…','Cambio guardado','Bloqueado','Conflictos y avisos','Publicado en el calendario de pruebas','Operación en curso','Intercambiar con'],
 ca:['Planificador','Esborrany de proves','Data','Seu','Camp','Categoria','Tots','Moure','Intercanviar','Bloquejar / desbloquejar','Canviar per minuts','Minuts (+/−)','Aplica al filtre','Tancament meteorològic','Inici','Fi','Registra el tancament','Reobre','Reorganitza','Historial','Desfés','Exporta a Excel','Publica en proves','Vols publicar l’esborrany al calendari local de proves?','Sense conflictes bloquejants','Només lectura','Partit seleccionat','Actualitza','Muntatge i arribades a Sant Rafel · 20:30','Sense partits','Edita els camps o arrossega un partit a una altra fitxa o franja.','Carregant…','Canvi desat','Bloquejat','Conflictes i avisos','Publicat al calendari de proves','Operació en curs','Intercanvia amb'],
 en:['Scheduler','Test draft','Date','Venue','Pitch','Category','All','Move','Swap','Lock / unlock','Shift by minutes','Minutes (+/−)','Apply to filter','Weather closure','Start','End','Register closure','Reopen','Reschedule','History','Undo','Export to Excel','Publish to test calendar','Publish this draft to the local test calendar?','No blocking conflicts','Read only','Selected match','Refresh','Setup and arrivals at Sant Rafel · 20:30','No matches','Use the fields or drag a match onto a card or time slot.','Loading…','Change saved','Locked','Conflicts and warnings','Published on the test calendar','Operation in progress','Swap with'],
 pt:['Planeador','Rascunho de testes','Data','Local','Campo','Categoria','Todos','Mover','Trocar','Bloquear / desbloquear','Alterar por minutos','Minutos (+/−)','Aplicar ao filtro','Encerramento meteorológico','Início','Fim','Registar encerramento','Reabrir','Reorganizar','Histórico','Desfazer','Exportar para Excel','Publicar em testes','Publicar o rascunho no calendário local de testes?','Sem conflitos bloqueantes','Só leitura','Jogo selecionado','Atualizar','Montagem e chegadas a Sant Rafel · 20:30','Sem jogos','Edite os campos ou arraste um jogo para outra ficha ou horário.','A carregar…','Alteração guardada','Bloqueado','Conflitos e avisos','Publicado no calendário de testes','Operação em curso','Trocar com'],
 uz:['Jadval tuzuvchi','Sinov qoralamasi','Sana','Maydon majmuasi','Maydon','Toifa','Barchasi','Ko‘chirish','Almashtirish','Qulflash / ochish','Vaqtni o‘zgartirish','Daqiqa (+/−)','Filtrga qo‘llash','Ob-havo sabab yopilish','Boshlanish','Tugash','Yopilishni qayd etish','Qayta ochish','Jadvalni qayta tuzish','Tarix','Bekor qilish','Excelga eksport','Sinovga nashr etish','Qoralama mahalliy sinov taqvimiga chiqarilsinmi?','To‘sqinlik qiluvchi ziddiyat yo‘q','Faqat o‘qish','Tanlangan o‘yin','Yangilash','Sant Rafelga yetib kelish · 20:30','O‘yin yo‘q','Maydonlarni tahrirlang yoki o‘yinni boshqa vaqtga sudrang.','Yuklanmoqda…','O‘zgarish saqlandi','Qulflangan','Ziddiyatlar va ogohlantirishlar','Sinov taqvimida e’lon qilindi','Amal bajarilmoqda','Almashtirish uchun'],
};

const diagnostics={
 en:{window:'The fixture exceeds its authorized window.',format:'Pitch and format are incompatible.',final:'Final outside an authorized venue or session.',cide:'CE Cide could play in the protected first afternoon slot.',closed:'Fixture inside a weather closure.',ceremony:'Setup or arrival at Sant Rafel is at risk.',dependency:'The qualifying fixture or group has not finished.',venue:'Too many venues for the team group or category.',rotation:'The group or category must rotate venues between days.',overlap:'Pitch conflict, including full F11 versus F7/F8 halves.',warmup:'The pitch needs five clear minutes for warm-up.',limit:'A team could exceed three matches in one day.',rest:'Insufficient team rest and warm-up.',travel:'Insufficient transfer and warm-up time.',lunch:'A team could use the last morning and first afternoon slots.',genova:'CD Génova fixtures overlap or leave too little travel time.',validation:'The tournament validator found a conflict.',rafel:'CF Sant Rafel proximity protection would worsen.'},
 ca:{window:'El partit surt de la franja autoritzada.',format:'El camp i el format són incompatibles.',final:'Final en una seu o franja no autoritzada.',cide:'Possible partit del CE Cide en el primer torn de tarda.',closed:'El partit coincideix amb un tancament.',ceremony:'Risc per al muntatge o l’arribada a Sant Rafel.',dependency:'La fase d’origen encara no ha acabat.',venue:'Massa seus per al grup o la categoria.',rotation:'Cal rotar de seu entre jornades.',overlap:'Solapament de camp, incloent-hi F11 amb F7/F8.',warmup:'Falten cinc minuts per escalfar.',limit:'Un equip podria superar tres partits al dia.',rest:'Descans o escalfament insuficient.',travel:'Trasllat o escalfament insuficient.',lunch:'Possible partit a l’últim torn de matí i al primer de tarda.',genova:'Coincidència o trasllat insuficient del CD Génova.',validation:'La validació del torneig ha trobat un conflicte.',rafel:'Empitjora la proximitat del CF Sant Rafel.'},
 pt:{window:'O jogo excede o horário autorizado.',format:'Campo e formato incompatíveis.',final:'Final fora do local ou horário autorizado.',cide:'O CE Cide pode jogar no primeiro turno da tarde.',closed:'O jogo coincide com um encerramento.',ceremony:'Risco para a montagem ou chegada a Sant Rafel.',dependency:'A fase de origem ainda não terminou.',venue:'Demasiados locais para o grupo ou categoria.',rotation:'É preciso rodar os locais entre jornadas.',overlap:'Conflito de campo, incluindo F11 com F7/F8.',warmup:'Faltam cinco minutos para aquecer.',limit:'Uma equipa pode superar três jogos no mesmo dia.',rest:'Descanso ou aquecimento insuficiente.',travel:'Deslocação ou aquecimento insuficiente.',lunch:'Possível jogo no último turno da manhã e no primeiro da tarde.',genova:'Sobreposição ou deslocação insuficiente do CD Génova.',validation:'O validador encontrou um conflito.',rafel:'A proximidade do CF Sant Rafel piora.'},
 uz:{window:'O‘yin ruxsat etilgan vaqtdan tashqarida.',format:'Maydon va o‘yin formati mos emas.',final:'Finalga bu joy yoki vaqt ruxsat etilmagan.',cide:'CE Cide uchun himoyalangan birinchi tushdan keyingi vaqt.',closed:'O‘yin yopilgan maydonga to‘g‘ri keladi.',ceremony:'Sant Rafelga yetib kelish yoki tayyorgarlik xavf ostida.',dependency:'Saralash bosqichi hali tugamagan.',venue:'Guruh yoki toifa uchun ortiqcha joylar.',rotation:'Har kuni maydon majmuasini almashtirish kerak.',overlap:'Maydon band, F11 va F7/F8 birga ishlatilmaydi.',warmup:'Qizish uchun besh daqiqa yetishmaydi.',limit:'Jamoa bir kunda uch o‘yindan ko‘p o‘ynashi mumkin.',rest:'Dam olish yoki qizish vaqti yetarli emas.',travel:'Yo‘l yoki qizish vaqti yetarli emas.',lunch:'Ertalabgi oxirgi va tushdan keyingi birinchi navbat mos kelishi mumkin.',genova:'CD Génova o‘yinlari ustma-ust yoki yo‘l vaqti yetarli emas.',validation:'Tekshiruv ziddiyat topdi.',rafel:'CF Sant Rafel uchun yaqinlik yomonlashadi.'},
};

const node=(tag,text='',cls='')=>{
 const n=document.createElement(tag);
 n.textContent=text;
 if(cls)n.className=cls;
 return n;
};
const clock=n=>[Math.floor((n%1440)/60),n%60].map(x=>String(x).padStart(2,'0')).join(':');
const minutes=str=>{const [h,m]=str.split(':').map(Number);return str&&Number.isInteger(h)&&Number.isInteger(m)?h*60+m:NaN;};
const fieldKey=(v,p)=>v+'-'+p;
function options(items,value){
 const choice=node('select');
 for(const [id,title] of items)choice.add(new Option(title,String(id)));
 if(value!==undefined)choice.value=String(value);
 return choice;
}
function control(title,field){
 const wrap=node('label',title);
 wrap.append(field);
 return wrap;
}

export async function mountPlanner(host,token,language){
 if(!document.querySelector('#trofeu-planner-css')){
  const css=node('link');
  css.rel='stylesheet';css.href='./planificador/estilos.css';css.id='trofeu-planner-css';document.head.append(css);
 }
 host.classList.add('schedule-tool');
 const tr=i=>(labels[language.value]||labels.es)[i];
 const allDates=()=>({es:'Todas las fechas',ca:'Totes les dates',en:'All dates',pt:'Todas as datas',uz:'Barcha sanalar'})[language.value]||'Todas las fechas';
 const req=async(path,body)=>{
  const response=await fetch('./api/planificador/'+path,{
   method:body?'POST':'GET',headers:{Authorization:'Bearer '+token,...(body?{'Content-Type':'application/json'}:{})},
   body:body?JSON.stringify(body):undefined,cache:'no-store',
  });
  if(!response.ok){const err=await response.json().catch(()=>({}));throw Error(err.message||'HTTP '+response.status);}
  return response;
 };
 let state,meta,selection='',dragged='',busy=false;
 let notice=tr(31),failed=false;
 const filter={day:'0',site:'',field:'',category:''};
 async function refresh(){
  state=await (await req('state')).json();
  render();
 }
 async function run(action,details={}){
  if(busy||!state.edit)return;
  busy=true;notice=tr(36);failed=false;render();
  try{
   state=await (await req('change',{action,revision:state.revision,...details})).json();
   notice=action==='publish'?tr(35):tr(32);
   window.dispatchEvent(new CustomEvent('trofeu-planner-published',{detail:action==='publish'}));
  }catch(error){notice=error.message;failed=true;}
  finally{busy=false;render();}
 }
 async function download(){
  try{
   const file=await (await req('excel')).blob();
   const link=node('a');
   const url=URL.createObjectURL(file);
   link.href=url;link.download='calendario-borrador.xlsx';link.click();
   setTimeout(()=>URL.revokeObjectURL(url),1200);
  }catch(error){notice=error.message;failed=true;render();}
 }
 const button=(text,action,cls='')=>{
  const b=node('button',text,cls);
  b.type='button';b.disabled=busy;b.onclick=action;return b;
 };
 const name=id=>meta.matches[id].home+' – '+meta.matches[id].away;
 const dayOptions=()=>[0,1,2].map(d=>[d,new Intl.DateTimeFormat(language.value==='uz'?'uz':language.value,{day:'numeric',month:'long'}).format(new Date(2026,11,27+d))]);
 const fieldById=id=>meta.fields.find(p=>p.id===id);
 const fieldOpts=()=>meta.fields.filter(p=>!filter.site||p.site===filter.site).map(p=>[p.id,p.label]);
 function dropSlots(lane,field){
  const block=node('div','','planner-drop');
  const possible=meta.windows.filter(([day])=>String(day)===filter.day);
  for(const [day,start,end] of possible)for(let time=start;time<end;time+=5){
   const b=button(clock(time),()=>{if(dragged)run('move',{match:dragged,time:day*1440+time,site:field.site,pitch:field.pitch});});
   b.title=field.label+' · '+clock(time);
   b.ondragover=e=>{if(dragged){e.preventDefault();e.dataTransfer.dropEffect='move';}};
   b.ondrop=e=>{e.preventDefault();const id=dragged;dragged='';if(id)run('move',{match:id,time:day*1440+time,site:field.site,pitch:field.pitch});};
   block.append(b);
  }
  lane.append(block);
 }
 function drawBoard(board){
  board.replaceChildren();
  const conflicts=new Set(state.conflicts.filter(c=>c.severity==='error').flatMap(c=>c.matches));
  const eligible=Object.entries(state.book).filter(([id,[t,,v,p]])=>String(Math.floor(t/1440))===filter.day&&
   (!filter.site||v===filter.site)&&(!filter.field||fieldKey(v,p)===filter.field)&&(!filter.category||meta.matches[id].category===filter.category));
  const visible=meta.fields.filter(f=>(!filter.site||filter.site===f.site)&&(!filter.field||filter.field===f.id));
  for(const field of visible){
   const matches=eligible.filter(([,a])=>field.id===fieldKey(a[2],a[3])).sort((a,b)=>a[1][0]-b[1][0]);
   if(!matches.length&&!dragged&&!filter.field)continue;
   const lane=node('section','','planner-lane');lane.append(node('h3',field.label));
   if(dragged)dropSlots(lane,field);
   for(const [id,[t]] of matches){
    const fixed=state.locks.includes(id);
    const card=button('',()=>{selection=id;render();},'planner-match'+(conflicts.has(id)?' conflict':'')+(selection===id?' chosen':''));
    card.append(node('strong',clock(t)+' · '+name(id)),node('small',meta.categories.find(c=>c.id===meta.matches[id].category).name+' · '+meta.matches[id].phase+(fixed?' · '+tr(33):'')));
    card.draggable=state.edit&&!fixed&&!busy;
    if(card.draggable){
     card.ondragstart=e=>{
      dragged=id;e.dataTransfer.setData('text/plain',id);e.dataTransfer.effectAllowed='move';
      // Keep the dragged node mounted while revealing drop targets.
      setTimeout(()=>{
       if(!dragged||!host.isConnected)return;
       const lanes=[...board.querySelectorAll('.planner-lane')];
       for(const destination of visible){
        let pane=lanes.find(x=>x.querySelector('h3')?.textContent===destination.label);
        if(!pane){pane=node('section','','planner-lane');pane.append(node('h3',destination.label));board.append(pane);}
        if(!pane.querySelector('.planner-drop'))dropSlots(pane,destination);
       }
      },0);
     };
     card.ondragend=()=>{dragged='';drawBoard(board);};
    }
    card.ondragover=e=>{if(state.edit&&!fixed&&dragged&&dragged!==id)e.preventDefault();};
    card.ondrop=e=>{
     e.preventDefault();const source=dragged;dragged='';
     if(state.edit&&!fixed&&source&&source!==id&&window.confirm(tr(8)+': '+name(source)+' ↔ '+name(id)+'?'))
      run('swap',{first:source,second:id});
    };
    lane.append(card);
   }
   board.append(lane);
  }
  if(!board.children.length)board.append(node('p',tr(29)));
 }
 function render(){
  if(!host.isConnected)return;
  host.replaceChildren(node('h2',tr(0)),node('p',tr(1)+' · '+tr(28)+(state.edit?'':' · '+tr(25))));
  const toolbar=node('div','','planner-filters');
  const day=options(dayOptions(),filter.day),site=options([['',tr(6)],...Object.entries(meta.sites)],filter.site);
  const fields=options([['',tr(6)],...fieldOpts()],filter.field);
  const cat=options([['',tr(6)],...meta.categories.map(c=>[c.id,c.name])],filter.category);
  for(const [key,input,title] of [['day',day,2],['site',site,3],['field',fields,4],['category',cat,5]]){
   input.onchange=()=>{filter[key]=input.value;if(key==='site')filter.field='';render();};
   toolbar.append(control(tr(title),input));
  }
  host.append(toolbar);
  const status=node('p',notice,'planner-status'+(failed?' planner-error':''));
  status.role='status';status.setAttribute('aria-live','polite');host.append(status);
  const actions=node('div','','planner-actions');
  actions.append(button(tr(27),()=>refresh().catch(e=>{notice=e.message;failed=true;render();})));
  if(state.edit){
   actions.append(button(tr(20),()=>run('undo')),button(tr(21),download),button(tr(22),()=>{
    if(window.confirm(tr(23)))run('publish',{confirm:true});
   },'planner-primary'));
  }
  host.append(actions);
  if(state.edit&&state.book[selection]){
   const [t,,v,p]=state.book[selection],panel=node('fieldset');
   panel.append(node('legend',tr(26)+' · '+name(selection)));
   const row=node('div','','planner-actions');
   const newDay=options(dayOptions(),Math.floor(t/1440));
   const timing=node('input');timing.type='time';timing.value=clock(t);
   const target=options(meta.fields.map(f=>[f.id,f.label]),fieldKey(v,p));
   const locked=state.locks.includes(selection);
   const move=button(tr(7),()=>{const f=fieldById(target.value);run('move',{match:selection,time:Number(newDay.value)*1440+minutes(timing.value),site:f.site,pitch:f.pitch});});
   move.disabled=busy||locked;
   const candidates=Object.keys(state.book).filter(id=>id!==selection&&!state.locks.includes(id)).sort((a,b)=>name(a).localeCompare(name(b)));
   const swap=options(candidates.map(id=>[id,name(id)]));
   const exchange=button(tr(8),()=>run('swap',{first:selection,second:swap.value}));exchange.disabled=busy||locked||!candidates.length;
   row.append(control(tr(2),newDay),control(tr(14),timing),control(tr(4),target),move,button(tr(9),()=>run('lock',{match:selection})),
      control(tr(37),swap),exchange);
   panel.append(row);host.append(panel);
  }
  if(state.edit){
   const groups=node('fieldset');groups.append(node('legend',tr(10)));
   const shift=node('input');shift.type='number';shift.min='-720';shift.max='720';shift.value='30';
   const shiftRow=node('div','','planner-actions');
   const all=node('input');all.type='checkbox';
   const dates=control(allDates(),all);
   shiftRow.append(dates);
   shiftRow.append(control(tr(11),shift),button(tr(12),()=>{
    const field=fieldById(filter.field);
    // Keep an explicit date, as shown in the filters.
    run('shift',{minutes:Number(shift.value),filters:{day:all.checked?null:Number(filter.day),site:field?.site||filter.site||null,pitch:field?.pitch??null,category:filter.category||null}});
   }));
   groups.append(shiftRow);host.append(groups);
   const weather=node('details');weather.append(node('summary',tr(13)));
   const body=node('div','','planner-actions'), closedSite=options(Object.entries(meta.sites),filter.site||Object.keys(meta.sites)[0]);
   const start=node('input'),end=node('input');start.type=end.type='time';start.value='15:30';end.value='18:00';
   body.append(control(tr(3),closedSite),control(tr(14),start),control(tr(15),end),
    button(tr(16),()=>run('closure',{site:closedSite.value,start:Number(filter.day)*1440+minutes(start.value),end:Number(filter.day)*1440+minutes(end.value)})),
    button(tr(18),()=>run('repair')));
   weather.append(body);
   state.closures.forEach((c,i)=>{
    const row=node('div','','planner-actions');
    row.append(node('span',meta.sites[c.site]+' · '+(27+Math.floor(c.start/1440))+' · '+clock(c.start)+'–'+clock(c.end)),button(tr(17),()=>run('reopen',{index:i})));
    weather.append(row);
   });
   weather.open=state.closures.length>0;
   host.append(weather);
   host.append(node('p',tr(30)));
  }
  const issues=node('details');
  const blocked=state.conflicts.filter(c=>c.severity==='error').length;
  issues.append(node('summary',blocked?tr(34)+' · '+blocked:tr(24)));
  const list=node('ul','','planner-history');
  for(const c of state.conflicts)list.append(node('li',(diagnostics[language.value]?.[c.code]||c.message)+(c.matches.length?' · '+c.matches.map(name).join(' / '):''),c.severity==='error'?'planner-error':'planner-warning'));
  issues.open=blocked>0;issues.append(list);host.append(issues);
  const board=node('div','','planner-board');host.append(board);drawBoard(board);
  if(state.edit){
   const history=node('details');history.append(node('summary',tr(19)));
   const log=node('ul','','planner-history');
   for(const row of state.history)log.append(node('li',new Date(row.created).toLocaleString(language.value,{timeZone:'Europe/Madrid'})+' · '+row.actor+' · '+row.action));
   history.append(log);host.append(history);
  }
 }
 meta=await (await req('meta')).json();
 language.addEventListener('change',()=>{if(host.isConnected)render();});
 await refresh();
}
