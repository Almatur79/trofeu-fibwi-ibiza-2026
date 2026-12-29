import {test} from 'node:test';
import assert from 'node:assert/strict';
import {needsFastRefresh,nextPublicRefresh,snapshotTime} from '../lib/actualizacion-publica.mjs';

test('escalona las actualizaciones y amplía la espera ante fallos',()=>{
 assert.equal(nextPublicRefresh(0,0,()=>0),20000);
 assert.equal(nextPublicRefresh(0,0,()=>0.99999),30000);
 assert.equal(nextPublicRefresh(2,45000,()=>0),45000);
 assert.equal(nextPublicRefresh(20,0,()=>0),120000);
});

test('usa la antigüedad de la copia en vez de la hora del último intento',()=>{
 assert.equal(snapshotTime(new Headers({'X-Trofeu-Snapshot-Age':'14'}),21000),7000);
 assert.equal(snapshotTime(new Headers(),21000),21000);
});

test('conserva la cadencia rápida en directo y cerca del inicio',()=>{
 const kickoff_at='2026-12-27T11:00:00Z';
 const kickoff=Date.parse(kickoff_at);
 const match={status:'scheduled',kickoff_at};
 assert.equal(needsFastRefresh([match],kickoff-5*60000-1),false);
 assert.equal(needsFastRefresh([match],kickoff-5*60000),true);
 assert.equal(needsFastRefresh([match],kickoff+15*60000),true);
 assert.equal(needsFastRefresh([match],kickoff+15*60000+1),false);
 for(const status of ['live','halftime'])assert.equal(needsFastRefresh([{status}],kickoff),true);
 for(const status of ['finished','cancelled','suspended'])assert.equal(needsFastRefresh([{status,kickoff_at}],kickoff),false);
});

test('espacia la lectura en calma, escalona la reanudación y respeta Retry-After',()=>{
 assert.equal(nextPublicRefresh(0,0,()=>0,{quiet:true}),50000);
 assert.equal(nextPublicRefresh(0,0,()=>0.99999,{quiet:true}),70000);
 assert.equal(nextPublicRefresh(0,0,()=>0.99999,{quiet:true,resume:true}),5000);
 assert.equal(nextPublicRefresh(1,45000,()=>0,{quiet:true,resume:true}),45000);
});

test('una sesión de organización refresca el marcador público y deja intacto el panel privado', async ()=>{
 const {readFile} = await import('node:fs/promises');
 const {runInNewContext} = await import('node:vm');
 const html = await readFile(new URL('../index.html',import.meta.url),'utf8');
 const rule = html.match(/const canPollPublicFeed=\(\)=>[\s\S]*?;/)[0];
 const context={document:{hidden:false},navigator:{onLine:true},session:{role:'field_operator'},teamProfile:null};
 const canPoll=page=>runInNewContext(rule+'canPollPublicFeed()', {...context,page});
 assert.equal(canPoll(1),true);
 assert.equal(canPoll(2),true);
 assert.equal(canPoll(10),true);
 assert.equal(canPoll(11),false);
 context.document.hidden=true;
 assert.equal(canPoll(10),false);
});
