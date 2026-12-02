// Ejecutar: node --test planner-core.test.cjs
const {test}=require('node:test');
const assert=require('node:assert/strict');
require('./planner-core.js');
const {draft,validate}=globalThis.TrofeuPlanner;
const pitches=[{id:'a',venue_id:'v',active:true,formats:[7,8]},{id:'b',venue_id:'v',active:true,formats:[11]},{id:'c',venue_id:'w',active:true,formats:[7,8]}];
const match=(id,hour,extra={})=>({id,category_id:'u11',phase:'group',status:'scheduled',pitch_id:'a',kickoff_at:'2026-12-28T'+hour+':00+01:00',home_team_id:id+'h',away_team_id:id+'a',...extra});
for(const n of [30,60,120])test('retraso '+n+' minutos y recuperación',()=>{const rows=[match('1','09:00')],d=draft(rows,pitches);d.shift(['1'],n);assert.equal(Date.parse(d.rows()[0].kickoff_at)-Date.parse(rows[0].kickoff_at),n*60000);d.undo();assert.deepEqual(d.rows(),rows);});
test('bloqueo impide cambios masivos parciales',()=>{const rows=[match('1','09:00'),match('2','10:00')],d=draft(rows,pitches);d.lock('2');assert.throws(()=>d.shift(['1','2'],30));assert.deepEqual(d.rows(),rows);});
test('intercambio de campos y horarios',()=>{const d=draft([match('1','09:00'),match('2','10:00',{pitch_id:'c'})],pitches);d.swap('1','2');assert.equal(d.rows()[0].pitch_id,'c');assert.equal(d.rows()[1].pitch_id,'a');});
test('detecta solapamiento F11 y F7',()=>{assert.ok(validate([match('1','09:00'),match('2','09:10',{category_id:'cadete',pitch_id:'b'})],pitches).some(x=>x.code==='pitch_gap'));});
test('detecta campo incompatible',()=>{assert.ok(validate([match('1','09:00',{pitch_id:'b'})],pitches).some(x=>x.code==='format'));});
test('detecta pausa de mediodía',()=>{assert.ok(validate([match('1','13:15')],pitches).some(x=>x.code==='window'));});
test('detecta cuarto partido diario',()=>{assert.ok(validate(['09:00','10:30','12:00','16:00'].map((h,i)=>match(String(i),h,{home_team_id:'same'})),pitches).some(x=>x.code==='daily_limit'));});
test('detecta descanso insuficiente',()=>{assert.ok(validate([match('1','09:00',{home_team_id:'same'}),match('2','10:00',{home_team_id:'same',pitch_id:'c'})],pitches).some(x=>x.code==='team_rest'));});
test('partido iniciado no se modifica',()=>{const d=draft([match('1','09:00',{status:'live'})],pitches);assert.throws(()=>d.shift(['1'],30));});
