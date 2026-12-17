import {test} from 'node:test';
import assert from 'node:assert/strict';
import {nextPublicRefresh,snapshotTime} from '../lib/actualizacion-publica.mjs';

test('escalona las actualizaciones y amplía la espera ante fallos',()=>{
 assert.equal(nextPublicRefresh(0,0,()=>0),15000);
 assert.equal(nextPublicRefresh(0,0,()=>0.99999),30000);
 assert.equal(nextPublicRefresh(2,45000,()=>0),45000);
 assert.equal(nextPublicRefresh(20,0,()=>0),120000);
});

test('usa la antigüedad de la copia en vez de la hora del último intento',()=>{
 assert.equal(snapshotTime(new Headers({'X-Trofeu-Snapshot-Age':'14'}),21000),7000);
 assert.equal(snapshotTime(new Headers(),21000),21000);
});
