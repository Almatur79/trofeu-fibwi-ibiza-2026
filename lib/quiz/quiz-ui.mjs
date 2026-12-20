import {dailyQuiz,ibizaDay,localizedQuestion,quizScore} from './quiz-day.mjs';

const labels={
 es:['Reto diario','Comprobar respuestas','Puntuación','No se pudo cargar el reto. Vuelve a abrirlo.','Respuestas marcadas','Reto completado','Respuesta correcta','Respuesta incorrecta'],
 ca:['Repte diari','Comprova les respostes','Puntuació','No s’ha pogut carregar el repte. Torna’l a obrir.','Respostes marcades','Repte completat','Resposta correcta','Resposta incorrecta'],
 en:['Daily challenge','Check answers','Score','Could not load the challenge. Open it again.','Answers selected','Challenge complete','Correct answer','Incorrect answer'],
 pt:['Desafio diário','Verificar respostas','Pontuação','Não foi possível carregar o desafio. Abre-o novamente.','Respostas selecionadas','Desafio concluído','Resposta correta','Resposta incorreta'],
 uz:['Kunlik sinov','Javoblarni tekshirish','Natija','Sinovni yuklab bo‘lmadi. Uni qayta oching.','Belgilangan javoblar','Sinov yakunlandi','To‘g‘ri javob','Noto‘g‘ri javob']
};
let bankPromise, remembered;
const bank=()=>bankPromise??=(fetch('/lib/quiz/Trofeu_Quiz_Challenge_2026.json').then(response=>{
 if(!response.ok)throw Error('Quiz unavailable');
 return response.json();
}).catch(error=>{bankPromise=null;throw error;}));
const make=(tag,label='',className='')=>{
 const output=document.createElement(tag);
 output.textContent=label;
 if(className)output.className=className;
 return output;
};

export function mountQuiz(host,language){
 const t=labels[language]||labels.es;
 let loading=false, rendered=false;
 const details=make('details','','quiz-challenge'), content=make('div','','quiz-body');
 const heading=make('summary','','quiz-hero');
 const title=make('span','','quiz-title');
 title.append(make('span','Trofeu Quiz'),make('span','Challenge'));
 const arrow=make('span','','quiz-chevron');
 arrow.setAttribute('aria-hidden','true');
 heading.append(make('span',t[0],'quiz-kicker'),title,arrow);
 details.append(heading,content);
 host.append(details);
 details.addEventListener('toggle',async()=>{
  if(!details.open||loading||rendered)return;
  loading=true;
  content.replaceChildren();
  try{
   const questions=dailyQuiz(await bank()), key='trofeu-quiz-v1:'+ibizaDay(), form=make('form','','quiz-form');
   const progress=make('div','','quiz-progress'), track=make('div','','quiz-track'), count=make('span','','quiz-count');
   const result=make('section','','quiz-result'), submit=make('button',t[1],'quiz-submit'), fields=[];
   progress.append(make('span',t[4]),count,track);
   track.setAttribute('role','progressbar');
   track.setAttribute('aria-label',t[4]);
   track.setAttribute('aria-valuemin','0');
   track.setAttribute('aria-valuemax',String(questions.length));
   for(const question of questions)track.append(make('span'));
   form.append(progress);
   result.setAttribute('role','status');
   result.hidden=true;
   result.tabIndex=-1;
   function updateProgress(){
    const total=form.querySelectorAll('input:checked').length;
    count.textContent=total+' / '+questions.length;
    track.setAttribute('aria-valuenow',String(total));
    Array.from(track.children).forEach((segment,index)=>segment.classList.toggle('is-filled',index<total));
   }
   let answers=null;
   try{answers=JSON.parse(localStorage.getItem(key));}catch{}
   if(!answers&&remembered?.key===key)answers=remembered.answers;
   for(const [index,question] of questions.entries()){
    const localized=localizedQuestion(question,language), field=make('fieldset','','quiz-question');
    const card=make('div','','quiz-options'), legend=make('legend');
    const serial=make('span',String(index+1).padStart(2,'0'),'quiz-number');
    serial.setAttribute('aria-hidden','true');
    legend.append(serial,make('span',localized.text));
    field.append(legend);
    localized.options.forEach((value,i)=>{
     const option=make('input'), label=make('label','','quiz-option');
     const letter=make('span','ABCD'[i],'quiz-letter');
     letter.setAttribute('aria-hidden','true');
     option.type='radio';option.name=localized.id;option.value=String(i);option.required=true;
     label.append(option,letter,make('span',value,'quiz-option-text'));
     card.append(label);
    });
    fields.push(field);
    field.append(card);
    form.append(field);
   }
   function showScore(saved,announce=false){
    for(const [index,field] of fields.entries()){
     for(const option of field.querySelectorAll('input')){
      const value=Number(option.value);
      option.checked=value===saved[option.name];option.disabled=true;
      const correct=value===questions[index].correctIndex;
      if(correct||option.checked){
       const marker=make('span',correct?'✓':'×','quiz-feedback');
       marker.setAttribute('aria-hidden','true');
       const label=option.parentElement;
       label.dataset.feedback=correct?'correct':'incorrect';
       label.append(marker,make('span',correct?t[6]:t[7],'quiz-sr'));
      }
     }
    }
    submit.hidden=true;
    progress.hidden=true;
    if(announce)form.classList.add('quiz-scored');
    const score=quizScore(questions,saved);
    result.replaceChildren(make('p',t[5],'quiz-kicker'),make('h3',t[2],'quiz-result-title'),
     make('p',score+' / '+questions.length,'quiz-score'));
    const marks=make('div','','quiz-score-marks');
    marks.setAttribute('aria-hidden','true');
    questions.forEach((_,index)=>marks.append(make('span','',index<score?'is-filled':'')));
    result.append(marks);
    result.hidden=false;
    if(announce)result.focus();
   }
   form.addEventListener('change',updateProgress);
   updateProgress();
   submit.type='submit';form.append(submit,result);
   form.addEventListener('submit',event=>{
    event.preventDefault();
    if(answers)return;
    const picked=new FormData(form);
    answers=Object.fromEntries(questions.map(q=>[q.id,Number(picked.get(q.id))]));
    remembered={key,answers};
    try{localStorage.setItem(key,JSON.stringify(answers));}catch{}
    showScore(answers,true);
   });
   if(answers)showScore(answers);
   content.replaceChildren(form);
   rendered=true;
  }catch{content.replaceChildren(make('p',t[3]));}
  finally{loading=false;}
 });
}
