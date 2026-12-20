import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createAudienceClient,validateAggregateReport,aggregateCSV} from './audiencia-agregada.mjs';
function fixture(){
 const sent=[],writes=[],old=[], nav={},doc={hidden:false}, map=new Map();let width=390;
 const client=createAudienceClient({navigator:()=>nav,document:()=>doc,storage:()=>({getItem:k=>map.get(k),setItem:(k,v)=>{writes.push([k,v]);map.set(k,v)},removeItem:k=>map.delete(k)}),legacy:()=>({removeItem:k=>old.push(k),getItem:()=>{throw Error('legacy read forbidden')}}),width:()=>width,send:(url,opts)=>{sent.push({url,...opts});return Promise.resolve()}});
 return {client,sent,writes,old,nav,doc,width:v=>width=v};
}
test('public navigation sends only 2 allowed fields and no credentials, no persistent id',()=>{
 const {client,sent,writes,old,width}=fixture();assert.equal(client.record('home','es'),true);assert.equal(client.record('home','es'),false);assert.equal(client.record('home','es',true),false);width(1200);assert.equal(client.record('matches','ca'),true);assert.equal(sent.length,2);assert.equal(writes.length,0);assert.equal(old.length,1);
 assert.deepEqual(JSON.parse(sent[0].body),{page:'home',device:'mobile'});assert.deepEqual(JSON.parse(sent[1].body),{page:'matches',device:'desktop'});for(const call of sent){assert.equal(call.credentials,'omit');assert.equal(call.referrerPolicy,'no-referrer');assert.equal(call.url,'/api/audiencia/visita')}
});
test('privacy signals, opt out, hidden page and unknown sections block requests',()=>{
 const {client,sent,writes,nav,doc}=fixture();nav.globalPrivacyControl=true;assert.equal(client.record('home','es'),false);nav.globalPrivacyControl=false;nav.doNotTrack='1';assert.equal(client.record('matches','en'),false);nav.doNotTrack='0';doc.hidden=true;assert.equal(client.record('home','es'),false);doc.hidden=false;assert.equal(client.record('private','es'),false);client.pause(true);assert.equal(client.record('home','es'),false);assert.deepEqual(writes,[['trofeu-audience-optout-v2','1']]);client.pause(false);assert.equal(client.record('home','es'),true);assert.equal(sent.length,1);
});
test('report contract rejects legacy uniques, foreign keys and partial inconsistent sums',()=>{
 const valid={coverage:'best_effort_page_views',visits:2,unique:null,active:null,peak:null,geography:null,days:{'2026-12-27':2},hours:{'2026-12-27T09:00Z':2},pages:{home:2},devices:{mobile:2}};
 const result=validateAggregateReport(valid);assert.equal(result.visits,2);assert.throws(()=>validateAggregateReport({...valid,unique:2}));assert.throws(()=>validateAggregateReport({...valid,pages:{home:1}}));assert.throws(()=>validateAggregateReport({...valid,pages:{'=cmd':2}}));assert.throws(()=>validateAggregateReport({visits:5,unique:1}));const csv=aggregateCSV(result,['2026-12-27','2026-12-27','public']);assert.match(csv,/home/);assert.doesNotMatch(csv,/unique|geography|peak/);
});
