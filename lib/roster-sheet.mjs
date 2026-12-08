// Accept decoded worksheet cell matrices, not raw XLSX bytes.
export function parseRosterSheet(matrix, kind='players') {
  if (!['players','coaches'].includes(kind)) throw new Error('Tipo de hoja incorrecto');
  const headers=['team_id','category_id','full_name',kind==='players'?'shirt_number':'role'];
  if (!Array.isArray(matrix) || !Array.isArray(matrix[0]) || matrix[0].length!==4 || headers.some((h,i)=>matrix[0][i]!==h)) throw new Error('Cabeceras incorrectas');
  if (matrix.length>1001) throw new Error('Demasiadas filas');
  const rows=[], errors=[];
  for(let i=1;i<matrix.length;i++){
    const cells=matrix[i];
    if(!Array.isArray(cells)){errors.push({row:i+1,issue:'Fila incorrecta'});continue;}
    const blank=v=>v==null || (typeof v==='string' && !v.trim());
    if(cells.every(blank)) continue;
    if(cells.slice(4).some(v=>!blank(v)) || headers.some((_,j)=>blank(cells[j])) || cells.some(v=>!blank(v)&& !['string','number'].includes(typeof v)) || cells.some(v=>typeof v==='string'&&v.trim().startsWith('='))){
      errors.push({row:i+1,issue:'Fila incompleta, fórmula o valor incorrecto'});continue;
    }
    rows.push({sourceRow:i+1,...Object.fromEntries(headers.map((h,j)=>[h,typeof cells[j]==='string'?cells[j].trim():cells[j]]))});
  }
  return {rows,errors};
}
// XLSX decoder must independently reject formula cells before converting to scalar values.
