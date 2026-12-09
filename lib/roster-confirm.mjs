// Only call after explicit user confirmation of a validated preview.
export async function confirmRoster(client, team, preview, confirmed) {
 if (confirmed !== true || preview?.canConfirm !== true || !Array.isArray(preview.errors) || preview.errors.length !== 0) throw new Error('Confirmación o validación pendiente');
 if (!team?.id || !team?.category_id) throw new Error('Equipo inválido');
 if (!Array.isArray(preview.players) || !Array.isArray(preview.coaches) || !(preview.players.length + preview.coaches.length)) throw new Error('Importación inválida o vacía');
 const clean = (v,max) => { if(typeof v !== 'string') throw new Error('Texto inválido'); const s=v.trim().replace(/\s+/g,' '); if(!s || s.length>max || s.startsWith('=')) throw new Error('Texto inválido'); return s; };
 const base = row => { if(!row || typeof row !== 'object' || Array.isArray(row) || row.team_id !== team.id || (row.category_id != null && row.category_id !== team.category_id)) throw new Error('Equipo o categoría incorrectos'); return {team_id:team.id,category_id:team.category_id,full_name:clean(row.full_name,150)}; };
 const numbers=new Set(), keys=new Set();
 const players=preview.players.map(row=>{ const p=base(row), n=row.shirt_number; if(!Number.isSafeInteger(n)||n<1||n>99||numbers.has(n)) throw new Error('Dorsal inválido o duplicado'); numbers.add(n); return {...p,shirt_number:n}; });
 const coaches=preview.coaches.map(row=>{ const c=base(row), role=clean(row.role,80), key=JSON.stringify([c.full_name.toLocaleLowerCase('es'),role.toLocaleLowerCase('es')]); if(keys.has(key)) throw new Error('Técnico duplicado'); keys.add(key); return {...c,role}; });
 const {data,error}=await client.rpc('import_roster',{p_team:team.id,p_category:team.category_id,p_players:players,p_coaches:coaches});
 if(error) throw new Error(error.message || 'Importación rechazada');
 return data;
}
