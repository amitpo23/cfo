#!/usr/bin/env bash
# הרצת ה-CI של GitHub על המכונה הזו — בלי דקות Actions ובלי עלות.
#
# כל job ב-.github/workflows/ci.yml קיים כאן באותו שם ובאותן פקודות.
# tests/test_ci_local_script.py נכשל אם job נוסף ל-ci.yml ולא לכאן.
#
#   bash scripts/ci_local.sh                  # backend-tests + frontend-build
#   bash scripts/ci_local.sh all              # כל ה-jobs
#   bash scripts/ci_local.sh backend-tests    # job אחד או יותר בשם
#   bash scripts/ci_local.sh --list           # שמות ה-jobs
#
# משתנים:
#   PYTHON=/path/to/python      ברירת מחדל: python3
#   PYTEST_ARGS="-n 4"          תוספת ל-pytest (למשל xdist)
#   SKIP_INSTALL=1              בלי pip install / npm ci (סביבה מוכנה)
#   REZEF_CI_PG_SOURCE_URL / REZEF_CI_PG_RESTORE_URL
#       ל-postgres-migrations-restore בלבד: Postgres מקומי וזמני
#       (127.0.0.1/localhost). כתובת אחרת נדחית — לעולם לא פרוד.
#
# אין כאן קריאה ל-SUMIT, ל-Open Finance או לפרוד. לא מודפסים סודות.
set -uo pipefail

JOBS=(backend-tests frontend-build postgres-migrations-restore browser-journeys)
DEFAULT_JOBS=(backend-tests frontend-build)

RED=$'\033[31m'; GRN=$'\033[32m'; OFF=$'\033[0m'
die() { echo "${RED}✗${OFF} $*" >&2; exit 2; }

cd "$(dirname "$0")/.." || die "לא הצלחתי להיכנס לשורש הפרויקט"
PY="${PYTHON:-python3}"
export PYTHONPATH="${PYTHONPATH:-.}"

_install() { [ "${SKIP_INSTALL:-0}" = "1" ] || "$@"; }

_local_url() {
  # postgresql[+driver]://user:pass@HOST[:port]/db — HOST חייב להיות מקומי.
  local host
  host="$(printf '%s' "$1" | sed -E 's#^[a-z+]+://([^@/]*@)?(\[[^]]*\]|[^:/]*).*#\2#')"
  [ "$host" = "127.0.0.1" ] || [ "$host" = "localhost" ]
}

job_backend_tests() {
  _install "$PY" -m pip install -q -r requirements.txt pytest || return 1
  # shellcheck disable=SC2086
  "$PY" -m pytest tests/ -q ${PYTEST_ARGS:-}
}

job_frontend_build() {
  (
    cd frontend || exit 1
    _install npm ci || exit 1
    npm run lint && npm run build
  )
}

job_postgres_migrations_restore() {
  local src="${REZEF_CI_PG_SOURCE_URL:-}" dst="${REZEF_CI_PG_RESTORE_URL:-}"
  [ -n "$src" ] && [ -n "$dst" ] || die "חסרים REZEF_CI_PG_SOURCE_URL ו-REZEF_CI_PG_RESTORE_URL (Postgres 18 מקומי וזמני)"
  _local_url "$src" && _local_url "$dst" || die "ה-Postgres חייב להיות מקומי (127.0.0.1 או localhost). כתובת אחרת לא תורץ."
  command -v pg_dump >/dev/null || die "pg_dump לא מותקן (postgresql-client-18)"
  _install "$PY" -m pip install -q -r requirements.txt || return 1
  "$PY" scripts/verify_postgres_restore.py \
    --source-url "$src" --restore-url "$dst" \
    --output postgres-restore-evidence.json || return 1
  local driver_url="${src/postgresql:\/\//postgresql+psycopg://}"
  REZEF_TEST_POSTGRES_URL="$driver_url" REZEF_TEST_EVIDENCE_DIR=postgres-concurrency-evidence \
    sh -c "'$PY' tests/postgres_offline/verify_collection_concurrency.py \
      && '$PY' tests/postgres_offline/verify_payable_concurrency.py \
      && '$PY' tests/postgres_offline/verify_payable_sync_concurrency.py"
}

_journey() {
  REZEF_BROWSER_OUTPUT="$1" REZEF_BROWSER_BASE=http://127.0.0.1:5199 \
    "$PY" .agents/skills/webapp-testing/scripts/with_server.py \
    --server "cd frontend && npm run preview -- --host 127.0.0.1 --port 5199" \
    --port 5199 -- "$PY" "tests/browser_offline/$2"
}

job_browser_journeys() {
  _install "$PY" -m pip install -q playwright || return 1
  _install "$PY" -m playwright install --with-deps chromium || return 1
  ( cd frontend && { _install npm ci || exit 1; } && npm run build ) || return 1
  _journey browser-evidence stabilization_journeys.py \
    && _journey collection-browser-evidence collection_candidates.py \
    && _journey collection-workbench-evidence collection_workbench.py \
    && _journey payable-workbench-evidence payable_workbench.py
}

if [ "${1:-}" = "--list" ]; then
  printf '%s\n' "${JOBS[@]}"
  exit 0
fi

selected=("$@")
[ ${#selected[@]} -eq 0 ] && selected=("${DEFAULT_JOBS[@]}")
[ "${selected[0]}" = "all" ] && selected=("${JOBS[@]}")
for job in "${selected[@]}"; do
  [[ " ${JOBS[*]} " == *" $job "* ]] || die "job לא מוכר: $job (ראו --list)"
done

failed=()
for job in "${selected[@]}"; do
  echo "== $job"
  if "job_${job//-/_}"; then
    echo "${GRN}✓${OFF} $job"
  else
    echo "${RED}✗${OFF} $job" >&2
    failed+=("$job")
  fi
done

if [ ${#failed[@]} -gt 0 ]; then
  echo "${RED}✗${OFF} נכשלו: ${failed[*]}" >&2
  exit 1
fi
echo "${GRN}✓${OFF} כל ה-jobs עברו: ${selected[*]}"
