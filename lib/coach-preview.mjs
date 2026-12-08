export function previewCoaches(rows,team,existing=[]){
 if(!team?.id || !team?.category_id) throw new Error('Equipo no válido');
 const normalize=v=>typeof v==='string'?v.trim().replace(/\s+/g,' '):'';
 const key=(name,role)=>JSON.stringify([normalize(name).toLocaleLowerCase('es'),normalize(role).toLocaleLowerCase('es')]);
 const current=new Set(existing.filter(c=>c.team_id===team.id).map(c=>key(c.full_name,c.role)));
 const seen=new Set(),valid=[],errors=[];
 for(const [i,row] of rows.entries()){
  const name=normalize(row.full_name),role=normalize(row.role),issues=[];
  if(row.team_id!==team.id || row.category_id!==team.category_id) issues.push('Equipo o categoría incorrectos');
  if(!name || name.length>150 || name.startsWith('=')) issues.push('Nombre no válido');
  if(!role || role.length>80 || role.startsWith('=')) issues.push('Función no válida');
  const k=key(name,role);
  if(seen.has(k)) issues.push('Técnico y función duplicados');
  seen.add(k);
  if(issues.length) errors.push({row:row.sourceRow??i+2,issues});
  else valid.push({team_id:team.id,full_name:name,role,published:false,action:current.has(k)?'unchanged':'insert'});
 }
 return {canConfirm:errors.length===0,valid,errors};
}
