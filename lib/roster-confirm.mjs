// Only call after explicit user confirmation of a validated preview.
export async function confirmRoster(client, team, preview, confirmed) {
 if (confirmed !== true || preview?.canConfirm !== true || preview.errors?.length !== 0) throw new Error('Confirmación o validación pendiente');
 if (!team?.id || !team?.category_id) throw new Error('Equipo inválido');
 const map = (rows, fields) => rows.map(row => {
  if (row.team_id !== team.id) throw new Error('Equipo incorrecto');
  return {team_id:team.id,category_id:team.category_id,...Object.fromEntries(fields.map(k=>[k,row[k]]))};
 });
 const players=map(preview.players,['full_name','shirt_number']);
 const coaches=map(preview.coaches,['full_name','role']);
 const {data,error}=await client.rpc('import_roster',{p_team:team.id,p_category:team.category_id,p_players:players,p_coaches:coaches});
 if(error) throw new Error(error.message || 'Importación rechazada');
 return data;
}
