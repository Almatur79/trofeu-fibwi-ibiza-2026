import {test} from 'node:test';
import assert from 'node:assert/strict';
import {previewRoster} from '../lib/roster-preview.mjs';
const team={id:'test-team',category_id:'u9'};
const row=(extra={})=>({team_id:team.id,category_id:team.category_id,full_name:'Jugador ficticio',shirt_number:7,...extra});
test('valid row remains private',()=>{const r=previewRoster([row()],team);assert.equal(r.canConfirm,true);assert.equal(r.valid[0].published,false);assert.equal(r.valid[0].action,'insert');});
test('duplicate number',()=>assert.equal(previewRoster([row(),row()],team).canConfirm,false));
test('wrong category',()=>assert.equal(previewRoster([row({category_id:'u10'})],team).canConfirm,false));
test('wrong team',()=>assert.equal(previewRoster([row({team_id:'other'})],team).canConfirm,false));
test('invalid numbers',()=>{for(const n of [-1,1.5,'',null,1000])assert.equal(previewRoster([row({shirt_number:n})],team).canConfirm,false);});
test('blank name',()=>assert.equal(previewRoster([row({full_name:'  '})],team).canConfirm,false));
test('reimport unchanged',()=>assert.equal(previewRoster([row()],team,[row()]).valid[0].action,'unchanged'));
test('occupied number',()=>assert.equal(previewRoster([row()],team,[row({full_name:'Otro ficticio'})]).canConfirm,false));
test('empty file',()=>assert.equal(previewRoster([],team).canConfirm,false));
test('normalize text',()=>{const r=previewRoster([row({full_name:' Jugador   ficticio ',shirt_number:'07'})],team);assert.equal(r.valid[0].full_name,'Jugador ficticio');assert.equal(r.valid[0].shirt_number,7);});

test('shirt range boundaries',()=>{for(const n of [0,100])assert.equal(previewRoster([row({shirt_number:n})],team).canConfirm,false);for(const n of [1,99])assert.equal(previewRoster([row({shirt_number:n})],team).canConfirm,true);});
test('null row',()=>assert.equal(previewRoster([null],team).canConfirm,false));
test('existing string number conflict',()=>assert.equal(previewRoster([row()],team,[row({shirt_number:'07',full_name:'Otro'})]).canConfirm,false));
test('existing null name',()=>assert.equal(previewRoster([row()],team,[row({full_name:null})]).canConfirm,false));
test('existing duplicate number fails closed',()=>assert.equal(previewRoster([row()],team,[row(),row()]).canConfirm,false));
test('existing string number unchanged',()=>assert.equal(previewRoster([row()],team,[row({shirt_number:'07'})]).valid[0].action,'unchanged'));
test('null import payload fails closed',()=>assert.equal(previewRoster(null,team).canConfirm,false));
test('null existing payload fails closed',()=>assert.equal(previewRoster([row()],team,null).canConfirm,false));
test('existing incompatible category fails closed',()=>assert.equal(previewRoster([row()],team,[row({category_id:'u10'})]).canConfirm,false));
test('publication flag cannot be injected',()=>assert.equal(previewRoster([row({published:true})],team).valid[0].published,false));
test('mixed valid and invalid rows block confirmation',()=>assert.equal(previewRoster([row(),row({shirt_number:0})],team).canConfirm,false));

test('formula-like player name rejected in preview',()=>assert.equal(previewRoster([row({full_name:' =1+1 '})],team).canConfirm,false));

test('invalid saved row blocks importing a different dorsal',()=>{
 for(const bad of [{shirt_number:100},{full_name:null},{full_name:'=1+1'}])
  assert.equal(previewRoster([row({shirt_number:8})],team,[row(bad)]).canConfirm,false);
});
