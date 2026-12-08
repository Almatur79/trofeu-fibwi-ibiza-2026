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
