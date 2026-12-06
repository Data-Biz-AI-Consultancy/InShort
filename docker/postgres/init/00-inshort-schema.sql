-- Runs once on empty Postgres volume (docker-entrypoint-initdb.d).
-- App objects live in "InShort"; drop the default public schema.
CREATE SCHEMA IF NOT EXISTS "InShort" AUTHORIZATION CURRENT_USER;
ALTER DATABASE "InShort" SET search_path TO "InShort";
DROP SCHEMA IF EXISTS public CASCADE;
