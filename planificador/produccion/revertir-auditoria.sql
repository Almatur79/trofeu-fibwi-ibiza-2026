-- Detiene la captura y conserva todas las filas auditadas.
begin;
drop trigger tournament_match_audit on public.matches;
drop function trofeu_private.record_match_change();
commit;
