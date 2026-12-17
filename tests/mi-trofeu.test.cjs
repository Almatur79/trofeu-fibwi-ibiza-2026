/* Selectors under synthetic match states, using the actual inline source and
 * the existing competition winner resolver. No network or data writes. */
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');const path=require('node:path');const vm=require('node:vm');
const root=path.resolve(__dirname,'..');
const source=fs.readFileSync(path.join(root,'index.html'),'utf8');
const model=source.split('// MI_TROFEU_MODEL_BEGIN')[1].split('// MI_TROFEU_MODEL_END')[0].replace(/^ .*\n/,'');
const context=vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(root,'planner-core.js'),'utf8'),context);
vm.runInContext(model,context);
const choose=m=>context.TrofeuPlanner.competitionSummary([m]).winners[0]?.team;
const modelFor=(cats,fav,when)=>context.myTrofeuModel(cats,fav,Date.parse(when),choose);
const now='2026-12-27T14:00:00Z';
const make=(id,phase,status,hour,score=[null,null],rest={})=>({id,category_id:'u9',phase,status,kickoff_at:'2026-12-27T'+hour+':00Z',home_team_id:'a',away_team_id:'b',home_score:score[0],away_score:score[1],...rest});
const cats=rows=>[{id:'u9',name:'Categoría ficticia',teams:[{id:'a',name:'A ficticio'},{id:'b',name:'B ficticio'}],serverRows:rows}];
const list=rows=>Array.from(rows,r=>r.match.id);
test('before tournament, scheduled only, all categories and favourite fixtures',()=>{
 const rows=[make('m2','final','scheduled','17:00'),make('m1','group','scheduled','13:00')];
 const c=cats(rows),copy=JSON.stringify(c);
 const r=modelFor(c,['a'],'2026-12-17T22:00:00Z');
 assert.equal(r.before,true);assert.equal(r.complete,false);
 assert.deepEqual(list(r.upcoming),['m1','m2']);assert.deepEqual(list(r.favourite),['m1','m2']);
 assert.equal(r.live.length,0);assert.equal(r.champions.length,0);assert.equal(JSON.stringify(c),copy);
});
test('during competition: actual live and break, delayed, future, results; cancelled never shown',()=>{
 const rows=[make('late','group','scheduled','13:00'),make('playing','group','live','13:15',[2,1]),
 make('break','group','halftime','13:30',[0,0]),make('soon','final','scheduled','16:00'),
 make('old','group','finished','12:00',[1,0],{updated_at:'2026-12-27T12:45:00Z'}),
 make('recent','group','finished','12:15',[1,2],{updated_at:'2026-12-27T13:45:00Z'}),
 make('cancel','group','cancelled','13:00'),make('susp','group','suspended','13:00')];
 const r=modelFor(cats(rows),['a'],now);
 assert.deepEqual(list(r.live),['playing','break']);assert.deepEqual(list(r.delayed),['late']);assert.deepEqual(list(r.upcoming),['soon']);
 assert.deepEqual(list(r.finished),['recent','old']);assert.deepEqual(list(r.favourite),['playing','break','soon','late','recent','old']);
 assert.equal(r.before,false);assert.equal(r.complete,false);
});
test('finished final with valid penalties yields the genuine winner; invalid shootout yields none',()=>{
 const f=make('final','final','finished','13:00',[1,1],{home_penalties:3,away_penalties:4});
 const r=modelFor(cats([f]),[],now);
 assert.equal(r.complete,true);assert.equal(r.champions.length,1);assert.equal(r.champions[0].team.id,'b');
 const bad=modelFor(cats([{...f,home_penalties:null,away_penalties:null}]),[],now);
 assert.equal(bad.champions.length,0);
 const cancel=modelFor(cats([{...f,status:'cancelled'}]),[],now);
 assert.equal(cancel.champions.length,0);assert.equal(cancel.complete,true);
});
test('date alone does not close the competition and absence of a verified snapshot does not invent fixtures',()=>{
 const r=modelFor(cats([make('pending','final','scheduled','13:00')]),[],'2026-12-30T12:00:00Z');
 assert.equal(r.complete,false);assert.equal(r.delayed.length,1);assert.equal(r.champions.length,0);
 const empty=modelFor([],[],'2026-12-30T12:00:00Z');
 assert.equal(empty.complete,false);assert.equal(empty.live.length,0);
});
test('only one champion per category, other categories remain visible',()=>{
 const testCats=['u9','u10','u11','u12','infantil','cadete'].map(id=>({id,teams:[{id:'a'},{id:'b'}],serverRows:[{...make(id,'final','finished','13:00',[2,1]),category_id:id}]}));
 const r=modelFor(testCats,[],now);assert.equal(r.champions.length,6);assert.equal(r.complete,true);
});
test('home names correctly localised and shared public refresh retained',()=>{
 for(const label of ['Mi Trofeu','El meu Trofeu','My Trofeu','O meu Trofeu','Mening Trofeum'])assert.ok(source.includes(label));
 assert.ok(source.includes('[0,1,2,3,7,8,9,10].includes(page)'));
 assert.ok(source.includes("audiencePage={0:'groups'"));
 assert.ok(source.includes('data-next-kickoff'));
});
