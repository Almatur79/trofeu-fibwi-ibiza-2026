import {dailyQuiz,ibizaDay,localizedQuestion,quizScore} from './quiz-day.mjs';

const labels={
 es:['Reto diario','Comprobar respuestas','Puntuación','No se pudo cargar el reto. Vuelve a abrirlo.'],
 ca:['Repte diari','Comprova les respostes','Puntuació','No s’ha pogut carregar el repte. Torna’l a obrir.'],
 en:['Daily challenge','Check answers','Score','Could not load the challenge. Open it again.'],
 pt:['Desafio diário','Verificar respostas','Pontuação','Não foi possível carregar o desafio. Abre-o novamente.'],
 uz:['Kunlik sinov','Javoblarni tekshirish','Natija','Sinovni yuklab bo‘lmadi. Uni qayta oching.']
};
let bankPromise, remembered;
const bank=()=>bankPromise??=(fetch('/lib/quiz/Trofeu_Quiz_Challenge_2026.json').then(response=>{
 if(!response.ok)throw Error('Quiz unavailable');
 return response.json();
}).catch(error=>{bankPromise=null;throw error;}));
const make=(tag,label='')=>{const output=document.createElement(tag);output.textContent=label;return output;};

export function mountQuiz(host,language){
 const t=labels[language]||labels.es;
 let loading=false, rendered=false;
 const details=make('details'), content=make('div');
 details.className='panel';
 details.append(make('summary','Trofeu Quiz Challenge · '+t[0]),content);
 host.append(details);
 details.addEventListener('toggle',async()=>{
  if(!details.open||loading||rendered)return;
  loading=true;
  content.replaceChildren();
  try{
   const questions=dailyQuiz(await bank()), key='trofeu-quiz-v1:'+ibizaDay(), form=make('form'), result=make('p');
   const submit=make('button',t[1]), fields=[];
   let answers=null;
   try{answers=JSON.parse(localStorage.getItem(key));}catch{}
   if(!answers&&remembered?.key===key)answers=remembered.answers;
   result.setAttribute('role','status');
   for(const question of questions){
    const localized=localizedQuestion(question,language), field=make('fieldset');
    field.append(make('legend',localized.text));
    localized.options.forEach((value,i)=>{
     const option=make('input'), label=make('label');
     option.type='radio';option.name=localized.id;option.value=String(i);option.required=true;
     label.append(option,' '+value);field.append(label,make('br'));
    });
    fields.push(field);
    form.append(field);
   }
   function showScore(saved){
    for(const field of fields){
     for(const option of field.querySelectorAll('input')){
      option.checked=Number(option.value)===saved[option.name];option.disabled=true;
     }
    }
    submit.hidden=true;
    result.textContent=t[2]+' '+quizScore(questions,saved)+' / '+questions.length;
   }
   submit.type='submit';form.append(submit,result);
   form.addEventListener('submit',event=>{
    event.preventDefault();
    if(answers)return;
    const picked=new FormData(form);
    answers=Object.fromEntries(questions.map(q=>[q.id,Number(picked.get(q.id))]));
    remembered={key,answers};
    try{localStorage.setItem(key,JSON.stringify(answers));}catch{}
    showScore(answers);
   });
   if(answers)showScore(answers);
   content.replaceChildren(form);
   rendered=true;
  }catch{content.replaceChildren(make('p',t[3]));}
  finally{loading=false;}
 });
}
