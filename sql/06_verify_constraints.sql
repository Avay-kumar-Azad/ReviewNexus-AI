-- PostgreSQL 18 also catalogs NOT NULL constraints (n).
SELECT c.relname AS table_name, k.contype, k.conname, k.convalidated,
       pg_get_constraintdef(k.oid) AS definition
FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid
JOIN pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname='public' ORDER BY 1,2,3;

SELECT t.relname AS table_name, i.indisprimary, i.indisunique, i.indisvalid,
       pg_get_indexdef(i.indexrelid) AS definition
FROM pg_index i JOIN pg_class t ON t.oid=i.indrelid
JOIN pg_namespace n ON n.oid=t.relnamespace
WHERE n.nspname='public' ORDER BY 1,5;
