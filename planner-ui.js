/* Interfaz de pruebas: cambios exclusivamente en memoria. */
(function(){
"use strict";
window.mountTrofeuPlanner=async function(host,rows,pitches,categories,environment){
if(environment){
 const {mountPlanner}=await import("./planificador/interfaz.js");
 return mountPlanner(host,environment.token,environment.language,rows,categories,environment.teamCrest);
}
const model=TrofeuPlanner.draft(rows,pitches), node=(tag,text)=>{const e=document.createElement(tag);e.textContent=text||"";return e;};
const panel=node("section");panel.className="panel";host.append(panel);panel.append(node("h3","Centro de control · Calendario borrador"),node("p","Modo de pruebas: ningún cambio se publica. Al recargar se pierde el borrador."));
const controls=node("div"),status=node("p"),table=node("div"),issues=node("div");panel.append(controls,status,table,issues);
const day=node("select"),cat=node("select"),pitch=node("select"),minutes=node("input"),selected=new Set();
function options(el,items){for(const [v,t] of items){const o=node("option",t);o.value=v;el.append(o);}}
options(day,[["","Todos los días"],...["27","28","29"].map(d=>["2026-12-"+d,d+" diciembre"]),["none","Sin horario"]]);
options(cat,[["","Todas las categorías"],...categories.map(c=>[c.id,c.name])]);options(pitch,[["","Todos los campos"],...pitches.map(p=>[p.id,p.name])]);
minutes.type="number";minutes.value="30";minutes.step="5";minutes.setAttribute("aria-label","Minutos de desplazamiento");
for(const [e,label] of [[day,"Día"],[cat,"Categoría"],[pitch,"Campo"]]){e.setAttribute("aria-label",label);e.onchange=()=>{selected.clear();render();};controls.append(e);}
controls.append(minutes);
const date=t=>t?new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Madrid",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).format(new Date(t)):"";
const visible=()=>model.rows().filter(m=>(!day.value||(day.value==="none"?!m.kickoff_at:date(m.kickoff_at).startsWith(day.value)))&&(!cat.value||m.category_id===cat.value)&&(!pitch.value||m.pitch_id===pitch.value)).sort((a,b)=>(a.kickoff_at||"").localeCompare(b.kickoff_at||""));
function act(fn){try{fn();status.textContent="Borrador actualizado.";render();}catch(e){status.textContent=e.message;}}
function button(parent,label,fn){const b=node("button",label);b.type="button";b.onclick=fn;parent.append(b);return b;}
button(controls,"Seleccionar visibles",()=>{visible().forEach(m=>selected.add(m.id));render();});
button(controls,"Limpiar selección",()=>{selected.clear();render();});
button(controls,"Desplazar seleccionados",()=>act(()=>model.shift([...selected],Number(minutes.value))));
button(controls,"Intercambiar dos",()=>act(()=>{if(selected.size!==2)throw Error("Selecciona dos partidos");model.swap(...selected);}));
button(controls,"Deshacer",()=>act(()=>model.undo()));
button(controls,"Exportar borrador JSON",()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(model.rows(),null,2)],{type:"application/json"}));const a=node("a");a.href=url;a.download="calendario-borrador.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
function team(m,k){const c=categories.find(c=>c.id===m.category_id);return c?.teams?.find(t=>t.id===m[k+"_team_id"])?.name||m[k+"_source"]||"Pendiente";}
function render(){
table.replaceChildren();issues.replaceChildren();const all=model.rows(), problems=model.validate();
table.append(node("p",all.length+" partidos · "+selected.size+" seleccionados · "+problems.length+" avisos de validación inicial"));
for(const m of visible()){
const line=node("div");line.style.cssText="display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:8px;border-bottom:1px solid #8885";
const check=node("input");check.type="checkbox";check.checked=selected.has(m.id);check.setAttribute("aria-label","Seleccionar "+m.id);check.onchange=()=>{check.checked?selected.add(m.id):selected.delete(m.id);render();};
const title=node("span",m.category_id+" · "+team(m,"home")+" – "+team(m,"away"));title.style.flex="1 1 240px";
const time=node("input");time.type="datetime-local";time.value=date(m.kickoff_at).replace(" ","T");time.setAttribute("aria-label","Horario "+m.id);
const field=node("select");options(field,[["","Sin campo"],...pitches.filter(p=>p.active&&p.formats.includes(TrofeuPlanner.format(m))).map(p=>[p.id,p.name])]);field.value=m.pitch_id||"";field.setAttribute("aria-label","Campo "+m.id);
line.append(check,title,time,field);
const save=button(line,"Aplicar",()=>act(()=>{if(!time.value||!field.value)throw Error("Indica horario y campo");model.move(m.id,field.value,time.value+":00+01:00");}));save.disabled=model.locked(m.id)||m.status!=="scheduled";
button(line,model.locked(m.id)?"Desbloquear":"Bloquear",()=>{model.lock(m.id,!model.locked(m.id));render();});table.append(line);
}
issues.append(node("h4","Validación inicial (no certifica eliminatorias ni restricciones especiales)"));
for(const p of problems.slice(0,100))issues.append(node("p",p.detail+" · "+p.ids.join(", ")));
if(problems.length>100)issues.append(node("p","Se muestran los primeros 100 avisos."));
}
render();
};
})();
