import {test} from 'node:test';
import assert from 'node:assert/strict';
import {confirmRoster} from '../lib/roster-confirm.mjs';
const team={id:'fake-team',category_id:'fake-cat'};
const p={team_id:team.id,full_name:'Ficticio',shirt_number:7,published:true};
const c={team_id:team.id,full_name:'Técnico ficticio',role:'Entrenador'};
const preview={canConfirm:true,errors:[],players:[p],coaches:[c]};
for(const [name,patch] of Object.entries({empty:{players:[],coaches:[]},nullRow:{players:[null]},badList:{coaches:null},badNumber:{players:[{...p,shirt_number:100}]},duplicate:{players:[p,p]},badRole:{coaches:[{...c,role:''}]},wrongCategory:{players:[{...p,category_id:'other'}]},duplicateCoach:{coaches:[c,c]},formula:{players:[{...p,full_name:'=1+1'}]}})) test(name,async()=>{let calls=0;await assert.rejects(confirmRoster({rpc:async()=>{calls++;return {data:1}}},team,{...preview,...patch},true));assert.equal(calls,0)});
test('valid payload excludes publication',async()=>{const result=await confirmRoster({rpc:async(name,args)=>{assert.equal(name,'import_roster');assert.deepEqual(args.p_players,[{team_id:team.id,category_id:team.category_id,full_name:p.full_name,shirt_number:7}]);return {data:42}}},team,preview,true);assert.equal(result,42)});
