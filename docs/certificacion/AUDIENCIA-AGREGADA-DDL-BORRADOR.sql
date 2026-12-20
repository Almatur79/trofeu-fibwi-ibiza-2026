-- DRAFT ONLY. Not an applied migration or a production script.
-- Exercise in an isolated PostgreSQL/Supabase certification database first.
-- The role below matches the current private preproduction server role;
-- confirm it, schema exposure and grants in the isolated target before use.
BEGIN;
CREATE TABLE trofeu_audience.marginals_v2 (
 channel text NOT NULL CHECK (channel IN ('public','demo','technical')),
 kind text NOT NULL CHECK (kind IN ('hour','page','device')),
 period text COLLATE "C" NOT NULL,
 label text NOT NULL,
 visits bigint NOT NULL CHECK (visits > 0),
 CHECK ((kind='hour' AND period ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:00Z$' AND label='total')
 OR (kind='page' AND period ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND label IN
 ('home','matches','standings','teams','knockouts','groups','venues','favorites','news','ibiza','more'))
 OR (kind='device' AND period ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' AND label IN ('mobile','tablet','desktop'))),
 PRIMARY KEY(channel,period,kind,label)
);
CREATE INDEX marginals_v2_period_idx ON trofeu_audience.marginals_v2(period);
CREATE TABLE trofeu_audience.receipts_v2 (
 id uuid PRIMARY KEY,
 created bigint NOT NULL CHECK(created > 0)
);
CREATE INDEX receipts_v2_created_idx ON trofeu_audience.receipts_v2(created);
ALTER TABLE trofeu_audience.marginals_v2 ENABLE ROW LEVEL SECURITY;
ALTER TABLE trofeu_audience.receipts_v2 ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON trofeu_audience.marginals_v2, trofeu_audience.receipts_v2 FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON trofeu_audience.marginals_v2 TO trofeu_preprod;
GRANT SELECT, INSERT, DELETE ON trofeu_audience.receipts_v2 TO trofeu_preprod;
CREATE POLICY marginals_v2_server ON trofeu_audience.marginals_v2 FOR ALL TO trofeu_preprod USING (true) WITH CHECK (true);
CREATE POLICY receipts_v2_server ON trofeu_audience.receipts_v2 FOR ALL TO trofeu_preprod USING (true) WITH CHECK (true);
COMMIT;
