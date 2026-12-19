const copy={
 es:['Mejor jugador rival','Premios individuales','Selecciona un jugador','Pendiente','Completada','Guardar votos','Guardado','Disponible al finalizar el partido.','Finalizados','Esperadas','Registradas','Pendientes','Cumplimiento','Dos votos','Un voto','Sin votos','Categoría','Instalación','Fecha','Todos','Posición','Dorsal','Jugador','Equipo','Votos','Partidos','Confirmar ganador','Ganadores','Imprimir','Descargar CSV','Actualizar','Requiere reconfirmación','No se pudo completar la operación.','Voto de'],
 ca:['Millor jugador rival','Premis individuals','Tria un jugador','Pendent','Completada','Desa els vots','Desat','Disponible en acabar el partit.','Finalitzats','Esperades','Registrades','Pendents','Compliment','Dos vots','Un vot','Sense vots','Categoria','Instal·lació','Data','Tots','Posició','Dorsal','Jugador','Equip','Vots','Partits','Confirma el guanyador','Guanyadors','Imprimeix','Descarrega CSV','Actualitza','Requereix reconfirmació','No s’ha pogut completar l’operació.','Vot de'],
 en:['Best opposing player','Individual awards','Select a player','Pending','Complete','Save votes','Saved','Available when the match finishes.','Finished','Expected','Recorded','Pending','Completion','Two votes','One vote','No votes','Category','Venue','Date','All','Position','Shirt','Player','Team','Votes','Matches','Confirm winner','Winners','Print','Download CSV','Refresh','Reconfirmation required','Unable to complete the operation.','Vote by'],
 pt:['Melhor jogador adversário','Prémios individuais','Selecione um jogador','Pendente','Concluída','Guardar votos','Guardado','Disponível após o fim do jogo.','Terminados','Esperados','Registados','Pendentes','Cumprimento','Dois votos','Um voto','Sem votos','Categoria','Instalação','Data','Todos','Posição','Número','Jogador','Equipa','Votos','Jogos','Confirmar vencedor','Vencedores','Imprimir','Descarregar CSV','Atualizar','Requer reconfirmação','Não foi possível concluir a operação.','Voto de'],
 uz:['Eng yaxshi raqib o‘yinchisi','Shaxsiy mukofotlar','O‘yinchini tanlang','Kutilmoqda','Tugallandi','Ovozlarni saqlash','Saqlandi','O‘yin tugagach ochiladi.','Tugagan','Kutilgan','Qayd etilgan','Kutilayotgan','Bajarilish','Ikki ovoz','Bir ovoz','Ovoz yo‘q','Toifa','Inshoot','Sana','Hammasi','O‘rin','Raqam','O‘yinchi','Jamoa','Ovozlar','O‘yinlar','G‘olibni tasdiqlash','G‘oliblar','Chop etish','CSV yuklash','Yangilash','Qayta tasdiqlash kerak','Amal bajarilmadi.','Ovoz bergan'],
};
const node=(tag,text='')=>{const out=document.createElement(tag);out.textContent=text;return out;};
const button=(text,action)=>{const out=node('button',text);out.type='button';out.onclick=action;return out;};
const field=(label,control)=>{const out=node('label',label+' ');out.append(control);return out;};
const select=(options)=>{const out=node('select');for(const [value,name] of options)out.add(new Option(name,value));return out;};
const wrap=()=>{const out=node('div');out.className='award-scroll';return out;};

export async function mountBallot(host,{language,match,team,request}){
 const t=copy[language]||copy.es, status=node('p'), content=node('div');
 status.setAttribute('role','status');
 host.append(node('h3',t[0]),status,content);
 if(match.status!=='finished'){status.textContent=t[7];return;}
 try{
  let state=await request('/api/organizacion/voto-rival?match='+encodeURIComponent(match.id));
  const draw=()=>{
   content.replaceChildren();
   if(!state.enabled){status.textContent=t[7];return;}
   const controls=new Map(), form=node('form');
   const submit=node('button',t[5]);submit.type='submit';submit.disabled=true;
   form.className='award-grid';
   for(const [index,side] of state.sides.entries()){
    const candidates=state.players.filter(player=>player.team_id===state.sides[1-index]);
    const input=select([['',t[2]],...candidates.map(player=>[player.id,player.shirt_number+' · '+player.full_name])]);
    input.onchange=()=>{submit.disabled=![...controls.values()].some(pick=>pick.value);};
    controls.set(side,input);
    const chosen=candidates.find(player=>player.id===state.votes[side]);
    const row=node('div');row.append(field(t[33]+' '+team(side),input),
     node('p',chosen?t[4]+' · '+chosen.shirt_number+' · '+chosen.full_name:t[3]));
    form.append(row);
   }
   form.append(submit);
   form.onsubmit=async event=>{
    event.preventDefault();
    const votes=Object.fromEntries([...controls].filter(([,pick])=>pick.value).map(([id,pick])=>[id,pick.value]));
    if(!Object.keys(votes).length)return;
    for(const input of controls.values())input.disabled=true;
    submit.disabled=true;
    try{
     state=await request('/api/organizacion/voto-rival',{match:match.id,votes});
     status.textContent=t[6];draw();
    }catch(error){
     status.textContent=error.message||t[32];
     for(const input of controls.values())input.disabled=false;
     submit.disabled=false;
    }
   };
   content.append(form);
  };
  draw();
 }catch(error){status.textContent=error.message||t[32];}
}

function table(headers,rows){
 const holder=wrap(), grid=node('table'), head=node('thead'), line=node('tr'), body=node('tbody');
 for(const name of headers){const cell=node('th',name);cell.scope='col';line.append(cell);}
 head.append(line);
 for(const values of rows){
  const row=node('tr');
  for(const value of values){const td=node('td');td.append(value);row.append(td);}
  body.append(row);
 }
 grid.append(head,body);holder.append(grid);return holder;
}

export function mountAwards(host,{language,categories,teamCrest,openMatch,request,canConfirm}){
 const t=copy[language]||copy.es, status=node('p'), content=node('div');
 status.setAttribute('role','status');
 const refresh=button(t[30],load);
 host.append(node('h3',t[1]),refresh,status,content);
 const label=id=>categories.find(item=>item.id===id)?.name||id;
 const day=new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Madrid',dateStyle:'short'});
 async function load(){
  refresh.disabled=true;status.textContent='';
  try{draw(await request('/api/organizacion/premios'));}
  catch(error){status.textContent=error.message||t[32];}
  finally{refresh.disabled=false;}
 }
 function draw(data){
  content.replaceChildren();
  const cat=select([['',t[19]],...categories.map(c=>[c.id,c.name])]);
  const venue=select([['',t[19]],...new Set(data.matches.map(m=>m.venue).filter(Boolean))].map(item=>Array.isArray(item)?item:[item,item]));
  const progress=select([['',t[19]],['2',t[13]],['1',t[14]],['0',t[15]]]);
  const date=node('input');date.type='date';
  const filters=node('div');filters.className='award-grid';
  filters.append(field(t[18],date),field(t[16],cat),field(t[17],venue),field(t[11],progress));
  const summary=node('div'), pending=node('ul');
  function redraw(){
   const matches=data.matches.filter(m=>(!cat.value||cat.value===m.category_id)&&(!venue.value||venue.value===m.venue)
    &&(!date.value||(m.kickoff_at&&day.format(new Date(m.kickoff_at))===date.value)));
   const summaryRow=(title,rows)=>{
    const recorded=rows.reduce((sum,m)=>sum+m.votes,0), expected=rows.length*2;
    return [title,String(rows.length),String(expected),String(recorded),String(expected-recorded),
     expected?Math.round(recorded*100/expected)+'%':'—',...([2,1,0].map(n=>String(rows.filter(m=>m.votes===n).length)))];
   };
   const metrics=t.slice(8,16);
   const rows=[summaryRow(t[19],matches),...categories.map(c=>summaryRow(c.name,matches.filter(m=>m.category_id===c.id)))];
   const desktop=table([t[16],...metrics],rows);
   desktop.classList.add('award-summary-table');
   const mobile=node('div');
   mobile.className='award-summary-mobile';
   for(const [title,...values] of rows){
    const card=node('section'), stats=node('dl');
    metrics.forEach((metric,index)=>{
     const entry=node('div');
     entry.append(node('dt',metric),node('dd',values[index]));
     stats.append(entry);
    });
    card.append(node('h4',title),stats);
    mobile.append(card);
   }
   summary.replaceChildren(desktop,mobile);
   pending.replaceChildren();
   for(const match of matches.filter(m=>progress.value===''?m.votes<2:m.votes===Number(progress.value))){
    const item=node('li');
    item.append(button(match.home+' – '+match.away+' · '+match.votes+'/2',()=>openMatch(match.id)),
     ' · '+(match.kickoff_at?day.format(new Date(match.kickoff_at))+' · ':'')+(match.venue||''));
    pending.append(item);
   }
  }
  for(const input of [cat,venue,progress,date])input.onchange=redraw;
  content.append(filters,summary,pending);
  redraw();
  for(const category of categories){
   const section=node('section');section.append(node('h4',category.name));
   const entries=data.rankings[category.id]||[];
   const confirmed=data.confirmed[category.id];
   if(confirmed)section.append(node('p',confirmed.stale?t[31]:t[27]+' · '+confirmed.full_name));
   if(entries.length)section.append(table(t.slice(20,26),entries.map(row=>{
    const club=node('span');club.className='award-club';
    const crest=teamCrest(row.team_id);if(crest)club.append(crest);
    club.append(row.team_name);
    return [String(row.position),String(row.shirt_number),row.full_name,club,String(row.votes),String(row.played)];
   })));
   if(canConfirm&&entries.length){
    const choices=select([['',t[2]],...entries.filter(row=>row.position===1).map(row=>[row.player_id,row.full_name+' · '+row.team_name])]);
    const save=button(t[26],async()=>{
     if(!choices.value||!confirm(t[26]+' · '+choices.selectedOptions[0].textContent+'?'))return;
     save.disabled=true;
     try{await request('/api/organizacion/premios',{category:category.id,player:choices.value});await load();status.textContent=t[6];}
     catch(error){status.textContent=error.message||t[32];save.disabled=false;}
    });
    save.disabled=true;choices.onchange=()=>{save.disabled=!choices.value;};
    section.append(field(t[26],choices),save);
   }
   content.append(section);
  }
  const headers=[t[16],t[22],t[21],t[23],t[24]];
  const winners=categories.map(category=>{
   const winner=data.confirmed[category.id];
   return [label(category.id),winner?.full_name||'—',String(winner?.shirt_number??'—'),winner?.team_name||'—',String(winner?.votes??'—')];
  });
  const result=node('section');result.append(node('h4',t[27]),table(headers,winners));
  result.append(button(t[28],()=>{
   document.getElementById('awards-print')?.remove();
   const sheet=node('section');sheet.id='awards-print';
   sheet.append(node('h1',t[27]),table(headers,winners));
   document.body.append(sheet);
   document.body.classList.add('printing-awards');
   window.addEventListener('afterprint',()=>{
    sheet.remove();
    document.body.classList.remove('printing-awards');
   },{once:true});
   window.print();
  }),button(t[29],()=>{
   const escape=value=>{
    const text=/^[\s]*[=+@-]/.test(value)?"'"+value:value;
    return '"'+text.replaceAll('"','""')+'"';
   };
   const csv=[headers,...winners].map(row=>row.map(escape).join(';')).join('\r\n');
   const url=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));
   const anchor=node('a');anchor.href=url;anchor.download='premios-individuales.csv';anchor.click();
   setTimeout(()=>URL.revokeObjectURL(url),1000);
  }));
  content.append(result);
 }
 void load();
}
