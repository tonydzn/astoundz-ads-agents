#!/usr/bin/env bash
# Apply the Supabase SQL to a throwaway Postgres and run the access-control tests.
# Usage: PGURL=postgresql://postgres:postgres@localhost:5432/postgres tests/db/run.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
PSQL="psql ${PGURL:?set PGURL} -v ON_ERROR_STOP=1 -q"
$PSQL -f tests/db/supabase_shim.sql
$PSQL -f supabase/schema.sql
$PSQL -f supabase/portal_auth.sql
$PSQL -f tests/db/test_rls.sql
