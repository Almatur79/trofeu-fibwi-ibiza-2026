import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {dailyQuiz,ibizaDay,localizedQuestion,quizScore,TOPICS} from './quiz-day.mjs';
const bank=JSON.parse(readFileSync(new URL('./Trofeu_Quiz_Challenge_2026.json',import.meta.url)));
test('160 unique identifiers and five complete translations per question and choice',()=>{
 assert.equal(bank.questions.length,160);
 assert.equal(new Set(bank.questions.map(q=>q.id)).size,160);
 const expected={mundial:50,futbol:30,ibiza:30,clubes:30,trofeu:20};
 for(const topic of TOPICS)assert.equal(bank.questions.filter(q=>q.topic===topic).length,expected[topic]);
 for(const q of bank.questions){
  assert.ok(Number.isInteger(q.correctIndex)&&q.correctIndex>=0&&q.correctIndex<4);
  assert.equal(q.options.length,4);assert.ok(q.source);
  for(const lang of bank.languages){
   assert.ok(q.question[lang]?.trim());
   assert.equal(new Set(q.options.map(o=>o[lang]?.trim().toLowerCase())).size,4);
   assert.ok(q.options.every(o=>o[lang]?.trim()));
  }
 }
});
test('daily challenge has five distinct topics, never repeats from 17 to 30 December',()=>{
 let seen=new Set();
 for(let d=17;d<=30;d++){
  const questions=dailyQuiz(bank,new Date(Date.UTC(2026,11,d,12)));
  assert.equal(questions.length,5);assert.equal(new Set(questions.map(q=>q.topic)).size,5);
  for(const q of questions){assert.ok(!seen.has(q.id));seen.add(q.id);}
 }
 assert.equal(seen.size,70);
});
test('Ibiza day switches at local midnight and scoring is language independent',()=>{
 assert.equal(ibizaDay(new Date('2026-12-27T23:00:00Z')),'2026-12-28');
 const q=dailyQuiz(bank,new Date('2026-12-27T12:00:00Z'));
 const answers=Object.fromEntries(q.map(x=>[x.id,x.correctIndex]));
 assert.equal(quizScore(q,answers),5);assert.equal(quizScore(q,{}),0);
 for(const lang of bank.languages)for(const x of q){
  const l=localizedQuestion(x,lang);assert.equal(l.id,x.id);assert.equal(l.options.length,4);assert.equal(l.correctIndex,undefined);
 }
});
