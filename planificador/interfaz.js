const labels={
 es:['Planificador','Borrador de pruebas','Fecha','Sede','Campo','Categoría','Todos','Mover','Intercambiar','Bloquear / desbloquear','Cambiar por minutos','Minutos (+/−)','Aplicar al filtro','Cierre meteorológico','Inicio','Fin','Registrar cierre','Reabrir','Reorganizar','Historial','Deshacer','Exportar a Excel','Publicar en pruebas','¿Publicar el borrador en el calendario local de pruebas?','Sin conflictos bloqueantes','Solo lectura','Partido seleccionado','Actualizar','Validación deportiva','Sin partidos','Edita los campos o arrastra un partido a otra ficha o franja.','Cargando…','Cambio guardado','Bloqueado','Conflictos y avisos','Publicado en el calendario de pruebas','Operación en curso','Intercambiar con'],
 ca:['Planificador','Esborrany de proves','Data','Seu','Camp','Categoria','Tots','Moure','Intercanviar','Bloquejar / desbloquejar','Canviar per minuts','Minuts (+/−)','Aplica al filtre','Tancament meteorològic','Inici','Fi','Registra el tancament','Reobre','Reorganitza','Historial','Desfés','Exporta a Excel','Publica en proves','Vols publicar l’esborrany al calendari local de proves?','Sense conflictes bloquejants','Només lectura','Partit seleccionat','Actualitza','Validació esportiva','Sense partits','Edita els camps o arrossega un partit a una altra fitxa o franja.','Carregant…','Canvi desat','Bloquejat','Conflictes i avisos','Publicat al calendari de proves','Operació en curs','Intercanvia amb'],
 en:['Scheduler','Test draft','Date','Venue','Pitch','Category','All','Move','Swap','Lock / unlock','Shift by minutes','Minutes (+/−)','Apply to filter','Weather closure','Start','End','Register closure','Reopen','Reschedule','History','Undo','Export to Excel','Publish to test calendar','Publish this draft to the local test calendar?','No blocking conflicts','Read only','Selected match','Refresh','Sports validation','No matches','Use the fields or drag a match onto a card or time slot.','Loading…','Change saved','Locked','Conflicts and warnings','Published on the test calendar','Operation in progress','Swap with'],
 pt:['Planeador','Rascunho de testes','Data','Local','Campo','Categoria','Todos','Mover','Trocar','Bloquear / desbloquear','Alterar por minutos','Minutos (+/−)','Aplicar ao filtro','Encerramento meteorológico','Início','Fim','Registar encerramento','Reabrir','Reorganizar','Histórico','Desfazer','Exportar para Excel','Publicar em testes','Publicar o rascunho no calendário local de testes?','Sem conflitos bloqueantes','Só leitura','Jogo selecionado','Atualizar','Validação desportiva','Sem jogos','Edite os campos ou arraste um jogo para outra ficha ou horário.','A carregar…','Alteração guardada','Bloqueado','Conflitos e avisos','Publicado no calendário de testes','Operação em curso','Trocar com'],
 uz:['Jadval tuzuvchi','Sinov qoralamasi','Sana','Maydon majmuasi','Maydon','Toifa','Barchasi','Ko‘chirish','Almashtirish','Qulflash / ochish','Vaqtni o‘zgartirish','Daqiqa (+/−)','Filtrga qo‘llash','Ob-havo sabab yopilish','Boshlanish','Tugash','Yopilishni qayd etish','Qayta ochish','Jadvalni qayta tuzish','Tarix','Bekor qilish','Excelga eksport','Sinovga nashr etish','Qoralama mahalliy sinov taqvimiga chiqarilsinmi?','To‘sqinlik qiluvchi ziddiyat yo‘q','Faqat o‘qish','Tanlangan o‘yin','Yangilash','Sport tekshiruvi','O‘yin yo‘q','Maydonlarni tahrirlang yoki o‘yinni boshqa vaqtga sudrang.','Yuklanmoqda…','O‘zgarish saqlandi','Qulflangan','Ziddiyatlar va ogohlantirishlar','Sinov taqvimida e’lon qilindi','Amal bajarilmoqda','Almashtirish uchun'],
};

const direction={
 es:['Centro de control deportivo','Finalizados','En juego','Cruces pendientes','Publica el calendario de pruebas para introducir resultados.','Registrar resultado','Goles local','Goles visitante','Penaltis local','Penaltis visitante','Clasificaciones','Campeones','Jornada'],
 ca:['Centre de control esportiu','Finalitzats','En joc','Cruïlles pendents','Publica el calendari de proves per registrar resultats.','Registra el resultat','Gols local','Gols visitant','Penals local','Penals visitant','Classificacions','Campions','Jornada'],
 en:['Tournament control centre','Finished','In play','Pending ties','Publish the test calendar before recording results.','Record result','Home goals','Away goals','Home penalties','Away penalties','Standings','Champions','Match day'],
 pt:['Centro de controlo desportivo','Terminados','Em jogo','Eliminatórias pendentes','Publica o calendário de testes antes de registar resultados.','Registar resultado','Golos da casa','Golos visitantes','Penáltis da casa','Penáltis visitantes','Classificações','Campeões','Jornada'],
 uz:['Sport boshqaruv markazi','Tugagan','O‘ynalmoqda','Kutilayotgan o‘yinlar','Natijalarni yozishdan oldin sinov taqvimini tarqating.','Natijani yozish','Mezbon gollari','Mehmon gollari','Mezbon penaltilari','Mehmon penaltilari','Reyting','Chempionlar','O‘yin kuni'],
};

const recovery={
 es:['Versiones publicadas','Recuperar como borrador','Preparar dorsal','Equipo','Dorsal','Nombre (opcional)','Guardar jugador'],
 ca:['Versions publicades','Recupera com a esborrany','Prepara dorsal','Equip','Dorsal','Nom (opcional)','Desa el jugador'],
 en:['Published versions','Restore to draft','Prepare squad number','Team','Squad number','Name (optional)','Save player'],
 pt:['Versões publicadas','Recuperar como rascunho','Preparar número','Equipa','Número','Nome (opcional)','Guardar jogador'],
 uz:['Tarqatilgan versiyalar','Qoralamaga tiklash','Raqam tayyorlash','Jamoa','Raqam','Ism (ixtiyoriy)','O‘yinchini saqlash'],
};
const diagnostics={
 en:{window:'The fixture exceeds its authorized window.',format:'Pitch and format are incompatible.',final:'Final outside an authorized venue or session.',cide:'CE Cide could play in the protected first afternoon slot.',closed:'Fixture inside a weather closure.',dependency:'The qualifying fixture or group has not finished.',venue:'Too many venues for the team group or category.',rotation:'The group or category must rotate venues between days.',overlap:'Pitch conflict, including full F11 versus F7/F8 halves.',warmup:'The pitch needs five clear minutes for warm-up.',limit:'A team could exceed three matches in one day.',rest:'Insufficient team rest and warm-up.',travel:'Insufficient transfer and warm-up time.',lunch:'A team could use the last morning and first afternoon slots.',genova:'CD Génova fixtures overlap or leave too little travel time.',validation:'The tournament validator found a conflict.',rafel:'CF Sant Rafel proximity protection would worsen.'},
 ca:{window:'El partit surt de la franja autoritzada.',format:'El camp i el format són incompatibles.',final:'Final en una seu o franja no autoritzada.',cide:'Possible partit del CE Cide en el primer torn de tarda.',closed:'El partit coincideix amb un tancament.',dependency:'La fase d’origen encara no ha acabat.',venue:'Massa seus per al grup o la categoria.',rotation:'Cal rotar de seu entre jornades.',overlap:'Solapament de camp, incloent-hi F11 amb F7/F8.',warmup:'Falten cinc minuts per escalfar.',limit:'Un equip podria superar tres partits al dia.',rest:'Descans o escalfament insuficient.',travel:'Trasllat o escalfament insuficient.',lunch:'Possible partit a l’últim torn de matí i al primer de tarda.',genova:'Coincidència o trasllat insuficient del CD Génova.',validation:'La validació del torneig ha trobat un conflicte.',rafel:'Empitjora la proximitat del CF Sant Rafel.'},
 pt:{window:'O jogo excede o horário autorizado.',format:'Campo e formato incompatíveis.',final:'Final fora do local ou horário autorizado.',cide:'O CE Cide pode jogar no primeiro turno da tarde.',closed:'O jogo coincide com um encerramento.',dependency:'A fase de origem ainda não terminou.',venue:'Demasiados locais para o grupo ou categoria.',rotation:'É preciso rodar os locais entre jornadas.',overlap:'Conflito de campo, incluindo F11 com F7/F8.',warmup:'Faltam cinco minutos para aquecer.',limit:'Uma equipa pode superar três jogos no mesmo dia.',rest:'Descanso ou aquecimento insuficiente.',travel:'Deslocação ou aquecimento insuficiente.',lunch:'Possível jogo no último turno da manhã e no primeiro da tarde.',genova:'Sobreposição ou deslocação insuficiente do CD Génova.',validation:'O validador encontrou um conflito.',rafel:'A proximidade do CF Sant Rafel piora.'},
 uz:{window:'O‘yin ruxsat etilgan vaqtdan tashqarida.',format:'Maydon va o‘yin formati mos emas.',final:'Finalga bu joy yoki vaqt ruxsat etilmagan.',cide:'CE Cide uchun himoyalangan birinchi tushdan keyingi vaqt.',closed:'O‘yin yopilgan maydonga to‘g‘ri keladi.',dependency:'Saralash bosqichi hali tugamagan.',venue:'Guruh yoki toifa uchun ortiqcha joylar.',rotation:'Har kuni maydon majmuasini almashtirish kerak.',overlap:'Maydon band, F11 va F7/F8 birga ishlatilmaydi.',warmup:'Qizish uchun besh daqiqa yetishmaydi.',limit:'Jamoa bir kunda uch o‘yindan ko‘p o‘ynashi mumkin.',rest:'Dam olish yoki qizish vaqti yetarli emas.',travel:'Yo‘l yoki qizish vaqti yetarli emas.',lunch:'Ertalabgi oxirgi va tushdan keyingi birinchi navbat mos kelishi mumkin.',genova:'CD Génova o‘yinlari ustma-ust yoki yo‘l vaqti yetarli emas.',validation:'Tekshiruv ziddiyat topdi.',rafel:'CF Sant Rafel uchun yaqinlik yomonlashadi.'},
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

export async function mountPlanner(host,token,language,fixtures=[],categories=[],crest){
 const fixturesById=new Map(fixtures.map(match=>[match.id,match]));
 const teamsById=new Map(categories.flatMap(category=>category.teams.map(team=>[team.id,team])));
 function opponent(id,side,label){
  const line=node('span','','planner-club');
  const team=teamsById.get(fixturesById.get(id)?.[side+'_team_id']);
  if(team?.name===label&&crest)line.append(crest(team));
  line.append(document.createTextNode(label));
  return line;
 }
 if(!document.querySelector('#trofeu-planner-css')){
  const css=node('link');
  css.rel='stylesheet';css.href='./planificador/estilos.css';css.id='trofeu-planner-css';document.head.append(css);
 }
 host.classList.add('schedule-tool');
 const tr=i=>(labels[language.value]||labels.es)[i];
 const recover=i=>(recovery[language.value]||recovery.es)[i];
 const allDates=()=>({es:'Todas las fechas',ca:'Totes les dates',en:'All dates',pt:'Todas as datas',uz:'Barcha sanalar'})[language.value]||'Todas las fechas';
 const req=async(path,body)=>{
  const response=await fetch(path.startsWith('/')?path:'./api/planificador/'+path,{
   method:body?'POST':'GET',headers:{Authorization:'Bearer '+token,...(body?{'Content-Type':'application/json'}:{})},
   body:body?JSON.stringify(body):undefined,cache:'no-store',
  });
  if(!response.ok){const err=await response.json().catch(()=>({}));throw Error(err.message||'HTTP '+response.status);}
  return response;
 };
 let state,meta,competition,selection='',dragged='',busy=false;
 let openDirection=false;
 let notice=tr(31),failed=false;
 const filter={day:'0',site:'',field:'',category:''};
 async function refresh(){
  state=await (await req('state')).json();
  if(state.sporting??state.edit)competition=await (await req('competition')).json();
  render();
 }
 async function run(action,details={}){
  if(busy||!state.edit)return;
  busy=true;notice=tr(36);failed=false;render();
  try{
   state=await (await req('change',{action,revision:state.revision,...details})).json();
   if(action==='publish')competition=await (await req('competition')).json();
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
  const eligible=window.TrofeuPlanner.filterSlots(state.book,meta.matches,filter);
  const visible=meta.fields.filter(f=>(!filter.site||filter.site===f.site)&&(!filter.field||filter.field===f.id));
  for(const field of visible){
   const matches=eligible.filter(([,a])=>field.id===fieldKey(a[2],a[3])).sort((a,b)=>a[1][0]-b[1][0]);
   if(!matches.length&&!dragged&&!filter.field)continue;
   const lane=node('section','','planner-lane');lane.append(node('h3',field.label));
   if(dragged)dropSlots(lane,field);
   for(const [id,[t]] of matches){
    const fixed=state.locks.includes(id);
    const card=button('',()=>{selection=id;render();},'planner-match'+(conflicts.has(id)?' conflict':'')+(selection===id?' chosen':''));
    const heading=node('strong',clock(t)+' · ');
    heading.append(opponent(id,'home',meta.matches[id].home),' – ',opponent(id,'away',meta.matches[id].away));
    card.append(heading,node('small',meta.categories.find(c=>c.id===meta.matches[id].category).name+' · '+meta.matches[id].phase+(fixed?' · '+tr(33):'')));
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
 function renderDirection(){
  const local=i=>(direction[language.value]||direction.es)[i];
  const panel=node('details','','planner-direction');panel.open=openDirection;
  panel.ontoggle=()=>{openDirection=panel.open;};
  panel.append(node('summary',local(0)));
  const summary=window.TrofeuPlanner.competitionSummary(competition.matches);
  panel.append(node('p',local(1)+' '+summary.finished+'/'+summary.total+' · '+local(2)+' '+summary.live+' · '+local(3)+' '+summary.pending));
  if(!competition.published){panel.append(node('p',local(4)));return panel;}
  const ready=competition.matches.filter(m=>m.home_team_id&&m.away_team_id&&
    ['scheduled','live','halftime'].includes(m.status)&&m.kickoff_at&&
    Number(m.kickoff_at.slice(8,10))===27+Number(filter.day));
  const fields=node('div','','planner-actions');
  const match=options(ready.map(m=>[m.id,meta.teams[m.home_team_id]+' – '+meta.teams[m.away_team_id]]));
  fields.append(control(local(12),match));
  const result={};
  for(const [key,i] of [['home_score',6],['away_score',7],['home_penalties',8],['away_penalties',9]]){
   const f=node('input');f.type='number';f.min='0';f.max='99';result[key]=f;fields.append(control(local(i),f));
  }
  const save=button(local(5),async()=>{
   if(!match.value||busy)return;
   const body={status:'finished'};
   for(const [key,f] of Object.entries(result))body[key]=f.value===''?null:Number(f.value);
   busy=true;notice=tr(36);failed=false;render();
   try{
    await req('score',{match:match.value,revision:state.revision,score:body});
    notice=tr(32);await refresh();
    window.dispatchEvent(new CustomEvent('trofeu-planner-published',{detail:true}));
   }catch(error){notice=error.message;failed=true;}
   finally{busy=false;render();}
  });
  save.disabled=busy||!ready.length;fields.append(save);panel.append(fields);
  if(summary.winners.length){
   panel.append(node('h3',local(11)));
   const list=node('ul');
   for(const w of summary.winners)list.append(node('li',meta.categories.find(c=>c.id===w.category).name+' · '+meta.teams[w.team]));
   panel.append(list);
  }
  const tables=node('details');tables.append(node('summary',local(10)));
  for(const group of competition.groups.filter(t=>!filter.category||t.category===filter.category)){
   const cat=meta.categories.find(c=>c.id===group.category);
   tables.append(node('h3',cat.name+' · '+group.group));
   const list=node('ol');
   for(const row of group.rows)list.append(node('li',meta.teams[row.team]+' · '+row.points+(row.unresolved?' · ?':'')));
   tables.append(list);
  }
  const roster=node('details');roster.append(node('summary',recover(2)));
  const team=options(Object.entries(meta.teams).sort((a,b)=>a[1].localeCompare(b[1],language.value)));
  const number=node('input');number.type='number';number.min='1';number.max='99';number.required=true;
  const fullName=node('input');fullName.maxLength=100;
  const form=node('form','','planner-actions');
  const savePlayer=node('button',recover(6));savePlayer.type='submit';
  form.append(control(recover(3),team),control(recover(4),number),control(recover(5),fullName),savePlayer);
  form.onsubmit=async e=>{
   e.preventDefault();savePlayer.disabled=true;
   try{
    await req('/sandbox/rest/v1/players',{team_id:team.value,shirt_number:Number(number.value),full_name:fullName.value||null});
    notice=tr(32);failed=false;
   }catch(error){notice=error.message;failed=true;}
   finally{render();}
  };
  roster.append(form);
  panel.append(tables,roster);return panel;
 }
 function render(){
  if(!host.isConnected)return;
  host.replaceChildren(node('h2',tr(0)),node('p',tr(1)+(state.edit?'':' · '+tr(25))));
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
   actions.append(button(tr(20),()=>run('undo')),button(tr(21),download));
   if(state.canPublish)actions.append(button(window.TROFEU_INTEGRATED?({es:'Publicar calendario',ca:'Publica el calendari',en:'Publish schedule',pt:'Publicar calendário',uz:'Jadvalni e’lon qilish'}[language.value]||tr(22)):tr(22),()=>{
    if(window.confirm(tr(23)))run('publish',{confirm:true});
   },'planner-primary'));
  }
  host.append(actions);
  if((state.sporting??state.edit)&&competition)host.append(renderDirection());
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
   const closurePitch=options([]);
   function listClosurePitches(){
    closurePitch.replaceChildren(new Option(tr(6),''),
       ...meta.fields.filter(f=>f.site===closedSite.value).map(f=>new Option(f.label,String(f.pitch))));
   }
   closedSite.onchange=listClosurePitches;listClosurePitches();
   const start=node('input'),end=node('input');start.type=end.type='time';start.value='15:30';end.value='18:00';
   body.append(control(tr(3),closedSite),control(tr(4),closurePitch),control(tr(14),start),control(tr(15),end),
    button(tr(16),()=>run('closure',{site:closedSite.value,pitch:closurePitch.value===''?null:Number(closurePitch.value),start:Number(filter.day)*1440+minutes(start.value),end:Number(filter.day)*1440+minutes(end.value)})),
    button(tr(18),()=>run('repair')));
   weather.append(body);
   state.closures.forEach((c,i)=>{
    const row=node('div','','planner-actions');
    row.append(node('span',(fieldById(fieldKey(c.site,c.pitch))?.label||meta.sites[c.site])+' · '+(27+Math.floor(c.start/1440))+' · '+clock(c.start)+'–'+clock(c.end)),button(tr(17),()=>run('reopen',{index:i})));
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
   history.append(log);
   if(state.versions.length){
    const select=options(state.versions.map(v=>[String(v),String(v)]));
    history.append(control(recover(0),select),button(recover(1),()=>run('restore',{version:Number(select.value)})));
   }
   host.append(history);
  }
 }
 meta=await (await req('meta')).json();
 language.addEventListener('change',()=>{if(host.isConnected)render();});
 await refresh();
}
