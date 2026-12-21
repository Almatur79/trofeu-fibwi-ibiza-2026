\set ON_ERROR_STOP on
SET TIME ZONE 'UTC';
SELECT format(
    'SELECT %L, count(*), coalesce(md5(string_agg(to_jsonb(t)::text, ''|'' ORDER BY to_jsonb(t)::text COLLATE "C")), md5('''')) FROM %I.%I t',
    n.nspname || '.' || c.relname, n.nspname, c.relname)
FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname IN ('public','trofeu_private','auth','storage','supabase_migrations','trofeu_awards','trofeu_audience')
  AND c.relkind IN ('r','p')
ORDER BY n.nspname COLLATE "C", c.relname COLLATE "C"
\gexec
