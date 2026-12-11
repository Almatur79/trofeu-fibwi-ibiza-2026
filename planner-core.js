/* Motor de borradores deportivos. Sin escritura en producción. */
(function(root){
"use strict";
const format=m=>["u9","u10"].includes(m.category_id)?8:["u11","u12"].includes(m.category_id)?7:11;
const turn=m=>format(m)===11?50:45;
const duration=m=>Math.max(turn(m),(format(m)===11?43:39)+(m.phase==="group"?0:/^final$/i.test(m.phase)?12:8));
const local=t=>new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Madrid",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).format(new Date(t));
const teams=m=>[m.home_team_id,m.away_team_id].filter(Boolean);
function validate(rows,pitches){
 const issues=[], pm=new Map(pitches.map(p=>[p.id,p])), active=rows.filter(m=>m.status!=="cancelled"), timed=[];
 const add=(code,ids,detail,severity="error")=>issues.push({code,ids,detail,severity});
 for(const m of active){
 if(!m.kickoff_at||!m.pitch_id){add("unassigned",[m.id],"Falta horario o campo");continue;}
 if(!m.home_team_id||!m.away_team_id)add("pending_qualification",[m.id],"Equipos pendientes: requiere validación de escenarios antes de publicar","warning");
 const p=pm.get(m.pitch_id),start=Date.parse(m.kickoff_at);
 if(!Number.isFinite(start)){add("date",[m.id],"Fecha inválida");continue;}
 if(!p||!p.active||!Array.isArray(p.formats)||!p.formats.includes(format(m)))add("format",[m.id],"Campo incompatible");
 const end=start+duration(m)*60000, d=local(start), e=local(end), day=d.slice(0,10), a=d.slice(11), b=e.slice(11);
 const windows=day==="2026-12-27"?[["14:30","18:00"]]:day==="2026-12-28"?[["09:00","13:30"],["15:30","20:00"]]:day==="2026-12-29"?[["09:00","13:30"],["15:30","18:27"]]:[];
 if(e.slice(0,10)!==day||!windows.some(w=>a>=w[0]&&b<=w[1]))add("window",[m.id],"Fuera de ventana provisional");
 timed.push({m,p,start,end,day});
 }
 const counts=new Map();
 for(const x of timed)for(const t of teams(x.m)){const k=x.day+"|"+t;const a=counts.get(k)||[];a.push(x.m.id);counts.set(k,a);}
 for(const a of counts.values())if(a.length>3)add("daily_limit",a,"Más de tres partidos diarios");
 for(let i=0;i<timed.length;i++)for(let j=i+1;j<timed.length;j++){
 let a=timed[i],b=timed[j];if(a.start>b.start)[a,b]=[b,a];
 if(a.day!==b.day)continue;
 const gap=(b.start-a.end)/60000, same=a.m.pitch_id===b.m.pitch_id, mixed=a.p&&b.p&&a.p.venue_id===b.p.venue_id&&((format(a.m)===11)!==(format(b.m)===11));
 if((same||mixed||(a.p&&b.p&&a.p.venue_id===b.p.venue_id&&format(a.m)===11&&format(b.m)===11))&&gap<5)add("pitch_gap",[a.m.id,b.m.id],"Ocupación incompatible o menos de cinco minutos");
 if(teams(a.m).some(t=>teams(b.m).includes(t))&&gap<turn(a.m)+5)add("team_rest",[a.m.id,b.m.id],"Descanso insuficiente");
 }
 return issues;
}
function draft(rows,pitches){
 let state=structuredClone(rows), history=[], locks=new Set();
 function apply(ids,transform){
 const set=new Set(ids);if(!set.size)throw Error("Sin partidos seleccionados");
 if([...set].some(id=>!state.some(m=>m.id===id)))throw Error("Partido inexistente");
 if(state.some(m=>set.has(m.id)&&(locks.has(m.id)||m.status!=="scheduled")))throw Error("Partido bloqueado o no programado");
 const next=state.map(m=>set.has(m.id)?transform({...m}):m);history.push({state,locks:new Set(locks)});state=next;return validate(state,pitches);
 }
 return {rows:()=>structuredClone(state),validate:()=>validate(state,pitches),lock:(id,on=true)=>{if(!state.some(m=>m.id===id))throw Error("Partido inexistente");history.push({state,locks:new Set(locks)});on?locks.add(id):locks.delete(id);},locked:id=>locks.has(id),shift:(ids,minutes)=>{if(!Number.isInteger(minutes))throw Error("Minutos inválidos");return apply(ids,m=>{if(!m.kickoff_at)throw Error("Partido sin horario");m.kickoff_at=new Date(Date.parse(m.kickoff_at)+minutes*60000).toISOString();return m;});},move:(id,pitch,time)=>apply([id],m=>({...m,pitch_id:pitch,kickoff_at:new Date(time).toISOString()})),swap:(a,b)=>{const x=state.find(m=>m.id===a),y=state.find(m=>m.id===b);if(!x||!y||a===b)throw Error("Selección inválida");return apply([a,b],m=>({...m,pitch_id:m.id===a?y.pitch_id:x.pitch_id,kickoff_at:m.id===a?y.kickoff_at:x.kickoff_at}));},undo:()=>{if(history.length)({state,locks}=history.pop());return validate(state,pitches);}};
}
function filterSlots(book,meta,filter){
 return Object.entries(book).filter(([id,[t,,site,pitch]])=>
  (filter.day===''||String(Math.floor(t/1440))===filter.day)&&
  (!filter.site||site===filter.site)&&
  (!filter.field||site+'-'+pitch===filter.field)&&
  (!filter.category||meta[id].category===filter.category));
}
function validShootout(home,away){
 return [home,away].every(score=>Number.isInteger(score)&&score>=0&&score<=99)
  &&home!==away&&(Math.max(home,away)<=5||Math.abs(home-away)===1);
}
function competitionSummary(rows){
 return {total:rows.length,finished:rows.filter(m=>m.status==='finished').length,
  live:rows.filter(m=>['live','halftime'].includes(m.status)).length,
  pending:rows.filter(m=>m.phase!=='group'&&(!m.home_team_id||!m.away_team_id)).length,
  winners:rows.filter(m=>m.phase==='final'&&m.status==='finished').flatMap(m=>{
   if(!Number.isInteger(m.home_score)||!Number.isInteger(m.away_score)
     ||(m.home_score===m.away_score&&!validShootout(m.home_penalties,m.away_penalties)))return [];
   const home=m.home_score===m.away_score?m.home_penalties>m.away_penalties:m.home_score>m.away_score;
   return [{category:m.category_id,team:home?m.home_team_id:m.away_team_id}];
  })};
}
root.TrofeuPlanner={draft,validate,duration,format,filterSlots,competitionSummary,validShootout};
})(typeof globalThis!=="undefined"?globalThis:this);
