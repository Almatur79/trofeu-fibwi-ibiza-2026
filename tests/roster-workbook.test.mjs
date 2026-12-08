import test from 'node:test';
import assert from 'node:assert/strict';
import {previewWorkbook} from '../lib/roster-workbook.mjs';
import {confirmRoster} from '../lib/roster-confirm.mjs';
const team={id:'u9-01',category_id:'u9'};
const header=['team_id','category_id','full_name'];
const p=['u9-01','u9','Jugador ficticio',7], c=['u9-01','u9','Técnico ficticio','Entrenador'];
function preview(players=[p],coaches=[c],formula=false){
 const sheet=(rows,last)=>({'!ref':'A1:D'+(rows.length+1),matrix:[[...header,last],...rows]});
 const Sheets={Jugadores:sheet(players,'shirt_number'),Entrenadores:sheet(coaches,'role')};
 if(formula) Sheets.Jugadores.D2={f:'1+1'};
 const decoder={read:()=>({Sheets}),utils:{decode_range:ref=>({s:{r:0,c:0},e:{r:Number(ref.split('D')[1])-1,c:3}}),sheet_to_json:s=>s.matrix}};
 return previewWorkbook(new Uint8Array([1]),decoder,team);
}
test('mixed roster',()=>{const r=preview();assert.equal(r.canConfirm,true);assert.equal(r.players.length,1);assert.equal(r.coaches.length,1)});
test('players only',()=>assert.equal(preview([p],[]).canConfirm,true));
test('coaches only',()=>assert.equal(preview([],[c]).canConfirm,true));
test('empty',()=>assert.equal(preview([],[]).canConfirm,false));
test('wrong category',()=>assert.equal(preview([p],[['u9-01','u10','Técnico','Entrenador']]).canConfirm,false));
test('duplicate coach',()=>assert.equal(preview([p],[c,c]).canConfirm,false));
test('duplicate shirt',()=>assert.equal(preview([p,p],[c]).canConfirm,false));
test('formula metadata',()=>assert.throws(()=>preview([p],[c],true),/Fórmula/));
test('confirmation required',async()=>{let calls=0;await assert.rejects(confirmRoster({rpc:()=>{calls++}},team,preview(),false));assert.equal(calls,0)});
test('valid confirmation maps both sheets',async()=>{const result=await confirmRoster({rpc:async(name,args)=>{assert.equal(name,'import_roster');assert.equal(args.p_players[0].category_id,'u9');assert.equal(args.p_coaches[0].role,'Entrenador');return {data:{players_inserted:1,coaches_inserted:1}}}},team,preview(),true);assert.equal(result.coaches_inserted,1)});
