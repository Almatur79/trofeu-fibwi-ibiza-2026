import { test } from 'node:test';
import assert from 'node:assert/strict';
import { previewRoster } from '../lib/roster-preview.mjs';
const team = {id:'ficticio',category_id:'prueba'};
const row = (full_name='Jugador Ficticio',shirt_number=7) => ({team_id:team.id,category_id:team.category_id,full_name,shirt_number});
for (const prefix of ['=','+','-','@']) {
  for (const space of ['','  ']) {
    test(`rechaza fórmula nueva ${JSON.stringify(space+prefix)}`,()=>assert.equal(previewRoster([row(space+prefix+'FICTICIO')],team).canConfirm,false));
    test(`rechaza fórmula existente ${JSON.stringify(space+prefix)}`,()=>assert.equal(previewRoster([row()],team,[row(space+prefix+'FICTICIO')]).canConfirm,false));
  }
}
test('no publica',()=>assert.equal(previewRoster([row()],team).valid[0].published,false));
test('repetición sin cambios',()=>assert.equal(previewRoster([row()],team,[row()]).valid[0].action,'unchanged'));
test('rechaza dorsal duplicado',()=>assert.equal(previewRoster([row(),row('Otro Ficticio')],team).canConfirm,false));
test('acepta guion interior',()=>assert.equal(previewRoster([row('Jugador-Ficticio')],team).canConfirm,true));
for (const prefix of ['＝','＋','－','＠','\u200b=','\u202e+','\u0000@','\u2060-']) {
  test(`rechaza fórmula Unicode nueva ${JSON.stringify(prefix)}`,()=>assert.equal(previewRoster([row(prefix+'FICTICIO')],team).canConfirm,false));
  test(`rechaza fórmula Unicode existente ${JSON.stringify(prefix)}`,()=>assert.equal(previewRoster([row()],team,[row(prefix+'FICTICIO')]).canConfirm,false));
}
test('conserva nombre acentuado',()=>assert.equal(previewRoster([row('Álex Fictício')],team).valid[0].full_name,'Álex Fictício'));
