// Pure preview validator; no database writes or publication.
export function previewRoster(rows, team, existing = []) {
  if (!team?.id || !team?.category_id) throw new Error('Equipo no válido');
  const seen = new Set(), errors = [], valid = [];
  const current = new Map(existing.filter(p => p.team_id === team.id).map(p => [p.shirt_number,p]));
  for (const [i,row] of rows.entries()) {
    const name = typeof row.full_name === 'string' ? row.full_name.trim().replace(/\s+/g,' ') : '';
    const raw = row.shirt_number;
    const number = typeof raw === 'number' ? raw : typeof raw === 'string' && /^\d+$/.test(raw.trim()) ? Number(raw.trim()) : NaN;
    const issues = [];
    if (row.team_id !== team.id || row.category_id !== team.category_id) issues.push('Equipo o categoría incorrectos');
    if (!name || name.length > 150) issues.push('Nombre no válido');
    if (!Number.isSafeInteger(number) || number < 0 || number > 999) issues.push('Dorsal no válido');
    else if (seen.has(number)) issues.push('Dorsal duplicado');
    if (Number.isSafeInteger(number)) seen.add(number);
    const old = current.get(number);
    if (old && old.full_name.trim().replace(/\s+/g,' ') !== name) issues.push('Dorsal ocupado por otro jugador');
    if (issues.length) errors.push({row:i+2,issues});
    else valid.push({team_id:team.id,full_name:name,shirt_number:number,published:false,action:old?'unchanged':'insert'});
  }
  return {canConfirm:rows.length>0 && errors.length===0,valid,errors};
}
