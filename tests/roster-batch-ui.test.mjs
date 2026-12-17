import test from 'node:test';
import assert from 'node:assert/strict';
import {mountRosterAdmin,batchFormat} from '../lib/roster-admin.mjs';
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.attrs={};this.textContent='';this.value='';this.files=[];this.checked=false;this.disabled=false;this.isConnected=true;}
 append(...nodes){this.children.push(...nodes)}
 replaceChildren(...nodes){this.children=nodes}
 setAttribute(k,v){this.attrs[k]=v}
}
const walk=e=>[e,...e.children.flatMap(n=>typeof n==='object'?walk(n):[])];
test('montaje del panel, validación completa, confirmación y un único envío por equipo',async()=>{
 globalThis.document={createElement:tag=>new Element(tag)};
 globalThis.Option=class extends Element{constructor(name,id){super('option');this.textContent=name;this.value=id}};
 const host=new Element('section'),t={name:'Club ficticio',id:'ficticio',category_id:'u11'},calls=[];
 let authorized=true;
 mountRosterAdmin(host,{teams:[t],isPreproduction:true,isAuthorized:()=>authorized,loadExisting:async()=>({players:[],coaches:[]}),client:{rpc:async(name,body)=>{calls.push([name,body]);return{data:{players_inserted:1,coaches_inserted:1}}}},downloadTemplate:async()=>{}});
 const box=walk(host).find(e=>e.tag==='details'),els=walk(box),file=els.find(e=>e.attrs['aria-label']==='Lote de plantillas JSON'),save=els.find(e=>e.textContent==='Guardar lote'),check=els.find(e=>e.type==='checkbox'),status=els.find(e=>e.attrs.role==='status');
 const single=walk(host).find(e=>e.textContent==='Guardar plantilla');
 const payload={format:batchFormat,teams:[{p_team:t.id,p_category:t.category_id,p_players:[{team_id:t.id,category_id:t.category_id,full_name:'Jugador ficticio',shirt_number:7}],p_coaches:[{team_id:t.id,category_id:t.category_id,full_name:'Técnico ficticio',role:'Técnico'}]}]};
 file.files=[{name:'lote.json',size:200,text:async()=>JSON.stringify(payload)}];await file.onchange();
 assert.equal(status.textContent,'Lote validado: 1 equipos');assert.equal(save.disabled,true);assert.equal(calls.length,0);
 check.checked=true;check.onchange();assert.equal(save.disabled,false);
 await save.onclick();assert.equal(calls.length,1);assert.equal(calls[0][0],'import_roster');assert.match(status.textContent,/Confirmados: 1 de 1 equipos/);assert.equal(save.disabled,true);assert.equal(single.disabled,true);
 assert.equal(file.value,'');
 authorized=false;await file.onchange();assert.equal(save.disabled,true);assert.equal(calls.length,1);
 delete globalThis.document;delete globalThis.Option;
});
