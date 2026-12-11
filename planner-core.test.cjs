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
test('deshacer también restaura un bloqueo',()=>{const d=draft([match('1','09:00')],pitches);d.lock('1');d.undo();assert.equal(d.locked('1'),false);});
test('el turno de grupo F11 conserva cincuenta minutos',()=>assert.equal(TrofeuPlanner.duration(match('1','09:00',{category_id:'cadete'})),50));
test('el descanso debe dejar cinco minutos adicionales para calentar',()=>{
 const rows=[match('1','09:00',{home_team_id:'same'}),match('2','10:31',{home_team_id:'same',pitch_id:'c'})];
 assert.ok(validate(rows,pitches).some(x=>x.code==='team_rest'));
});
test('el centro de control resuelve el ganador por penaltis',()=>{
 const s=TrofeuPlanner.competitionSummary([match('1','16:00',{phase:'final',status:'finished',
  home_score:1,away_score:1,home_penalties:3,away_penalties:4})]);
 assert.deepEqual(s.winners,[{category:'u11',team:'1a'}]);
});
test('el filtro combina día, sede, campo y categoría',()=>{
 const book={a:[900,0,'putxet',1],b:[3000,3,'putxet',1],c:[900,0,'rafel',1]};
 const meta={a:{category:'u9'},b:{category:'u11'},c:{category:'u9'}};
 assert.deepEqual(TrofeuPlanner.filterSlots(book,meta,{day:'0',site:'putxet',field:'putxet-1',category:'u9'}).map(x=>x[0]),['a']);
});
test('una tanda imposible no proclama campeón',()=>{
 const {competitionSummary,validShootout}=TrofeuPlanner;
 for(const [a,b] of [[7,4],[5,5],[null,2],[100,99],[5,7]]){
  assert.equal(validShootout(a,b),false);
  assert.deepEqual(competitionSummary([match('1','16:00',{phase:'final',status:'finished',
   home_score:2,away_score:2,home_penalties:a,away_penalties:b})]).winners,[]);
 }
 for(const [a,b] of [[5,4],[5,6],[9,8]])assert.equal(validShootout(a,b),true);
});
