import {parseRosterSheet} from './roster-sheet.mjs';
import {previewCoaches} from './coach-preview.mjs';
import {previewRoster} from './roster-preview.mjs';
// Inject a compatible XLSX decoder; no dependency or deployment changes.
export function previewWorkbook(bytes, XLSX, team, existing=[], existingCoaches=[]){
 if (!(bytes instanceof Uint8Array) || bytes.byteLength===0 || bytes.byteLength>2*1024*1024) throw new Error('Archivo inválido o demasiado grande');
 const book=XLSX.read(bytes,{type:'array',cellFormula:true,sheetRows:1002});
 const read=(name,kind)=>{
  const sheet=book.Sheets[name];
  if(!sheet || !sheet['!ref']) throw new Error('Falta hoja '+name);
  const range=XLSX.utils.decode_range(sheet['!fullref'] || sheet['!ref']);
  if(range.s.r!==0 || range.s.c!==0 || range.e.r>1000 || range.e.c>3) throw new Error('Dimensiones incorrectas: '+name);
  for(const [key,cell] of Object.entries(sheet)) if(!key.startsWith('!') && (cell.f!=null || cell.F!=null || cell.t==='e')) throw new Error('Fórmula o error en '+name+' '+key);
  return parseRosterSheet(XLSX.utils.sheet_to_json(sheet,{header:1,raw:true,defval:null,blankrows:true}),kind);
 };
 const players=read('Jugadores','players'), coaches=read('Entrenadores','coaches');
 const preview=previewRoster(players.rows,team,existing);
 const coachPreview=previewCoaches(coaches.rows,team,existingCoaches);
 const errors=[...players.errors.map(e=>({...e,sheet:'Jugadores'})),...preview.errors.map(e=>({...e,row:players.rows[e.row-2]?.sourceRow??e.row,sheet:'Jugadores'})),...coaches.errors.map(e=>({...e,sheet:'Entrenadores'})),...coachPreview.errors.map(e=>({...e,sheet:'Entrenadores'}))];
 return {players:preview.valid,coaches:coachPreview.valid,errors,canConfirm:errors.length===0 && coachPreview.canConfirm && (players.rows.length===0 || preview.canConfirm) && (players.rows.length+coaches.rows.length>0)};
}
