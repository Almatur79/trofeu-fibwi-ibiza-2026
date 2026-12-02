-- Revierte la lectura añadida. Conserva la retirada de privilegios de mantenimiento.
begin;
revoke select on public.group_qualifications from authenticated;
commit;
