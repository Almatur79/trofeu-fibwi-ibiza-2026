// Pure preview validator; no database writes or publication.
export function previewRoster(rows, team, existing = []) {
  if (!team?.id || !team?.category_id) throw new Error('Equipo no válido');
  if (!Array.isArray(rows) || !Array.isArray(existing)) return {canConfirm:false,valid:[],errors:[{row:null,issues:['Datos de importación no válidos']}]};
  const seen = new Set(), errors = [], valid = [];
  const normalizeName = value => typeof value === 'string' ? value.trim().replace(/\s+/g,' ') : '';
  const normalizeNumber = raw => typeof raw === 'number' ? raw : typeof raw === 'string' && /^\d+$/.test(raw.trim()) ? Number(raw.trim()) : NaN;
  const unsafeName = name => /^[=+@-]/.test(name.normalize('NFKC').replace(/^[\p{White_Space}\p{Cf}\p{Cc}]+/u,''));
  const current = new Map();
  for (const p of existing) {
    if (!p || typeof p !== 'object' || Array.isArray(p)) return {canConfirm:false,valid:[],errors:[{row:null,issues:['Jugador existente no válido']}]};
    if (p.team_id !== team.id) continue;
    if (p.category_id != null && p.category_id !== team.category_id) return {canConfirm:false,valid:[],errors:[{row:null,issues:['Categoría existente incompatible']}]};
    const n = normalizeNumber(p.shirt_number);
    const name=normalizeName(p.full_name);
    if (!Number.isSafeInteger(n) || n<1 || n>99 || !name || name.length>150 || unsafeName(name) || current.has(n))
      return {canConfirm:false,valid:[],errors:[{row:null,issues:['Jugador existente no válido o dorsal duplicado']}]};
    current.set(n, p);
  }
  for (const [i,row] of rows.entries()) {
    if (!row || typeof row !== 'object' || Array.isArray(row)) { errors.push({row:i+2,issues:['Fila no válida']}); continue; }
    const name = normalizeName(row.full_name);
    const number = normalizeNumber(row.shirt_number);
    const issues = [];
    if (row.team_id !== team.id || row.category_id !== team.category_id) issues.push('Equipo o categoría incorrectos');
    if (!name || name.length > 150 || unsafeName(name)) issues.push('Nombre no válido');
    if (!Number.isSafeInteger(number) || number < 1 || number > 99) issues.push('Dorsal no válido');
    else if (seen.has(number)) issues.push('Dorsal duplicado');
    if (Number.isSafeInteger(number)) seen.add(number);
    const old = current.get(number);
    if (current.has(number) && (!old || normalizeName(old.full_name) !== name)) issues.push('Dorsal ocupado por otro jugador');
    if (issues.length) errors.push({row:i+2,issues});
    else valid.push({team_id:team.id,full_name:name,shirt_number:number,published:false,action:old?'unchanged':'insert'});
  }
  return {canConfirm:rows.length>0 && errors.length===0,valid,errors};
}
