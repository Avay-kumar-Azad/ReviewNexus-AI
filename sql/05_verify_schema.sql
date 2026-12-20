-- Read-only inventory. Compare names, types and defaults against 02.
SELECT current_database() AS database_name, current_setting('server_version') AS version,
       count(DISTINCT table_name) AS public_tables
FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE';

SELECT table_name, ordinal_position, column_name, data_type, character_maximum_length,
       numeric_precision, numeric_scale, is_nullable, identity_generation, column_default
FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name, ordinal_position;
