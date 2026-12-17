/** Pure local quiz utilities. No network, login or persistent server data. */
export const TOPICS=['mundial','futbol','ibiza','clubes','trofeu'];
const epoch=Date.UTC(2026,11,17),DAY=86400000;
export function ibizaDay(date=new Date()){
 return new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Madrid',year:'numeric',month:'2-digit',day:'2-digit'}).format(date);
}
export function dailyQuiz(bank,date=new Date()){
 const day=ibizaDay(date);
 const offset=Math.max(0,Math.floor((Date.parse(day+'T00:00:00Z')-epoch)/DAY));
 return TOPICS.map(topic=>{
  const pool=bank.questions.filter(q=>q.topic===topic);
  if(!pool.length)throw Error('Missing quiz topic');
  // A fixed bank order gives everybody the same challenge, in all languages.
  return pool[(offset*7)%pool.length];
 });
}
export function localizedQuestion(question,language){
 const value=obj=>obj[language]||obj.es;
 return {id:question.id,topic:question.topic,text:value(question.question),options:question.options.map(value)};
}
export function quizScore(questions,answers){
 return questions.reduce((n,q)=>n+(answers[q.id]===q.correctIndex?1:0),0);
}
