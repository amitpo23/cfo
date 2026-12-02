"""scripts/ci_local.sh runs the GitHub CI jobs on this box, at no Actions cost.

The script must stay in step with .github/workflows/ci.yml, and its Postgres job
must never point at anything but a local throwaway database.
"""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "ci_local.sh"
CI = ROOT / ".github" / "workflows" / "ci.yml"


def _ci_jobs() -> list[str]:
    text = CI.read_text(encoding="utf-8")
    body = text.split("\njobs:\n", 1)[1]
    return re.findall(r"^  ([a-z][a-z0-9-]*):\s*$", body, flags=re.MULTILINE)


def _run(*args, **env):
    return subprocess.run(
        ["bash", str(SCRIPT), *args], cwd=ROOT, capture_output=True, text=True, timeout=60,
        env={**os.environ, **env},
    )


def test_script_parses():
    assert subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True).returncode == 0


def test_every_ci_job_has_a_local_job():
    jobs = _ci_jobs()
    assert jobs, "no jobs parsed from ci.yml"
    listed = _run("--list")
    assert listed.returncode == 0, listed.stderr
    assert listed.stdout.split() == jobs


def test_unknown_job_is_refused():
    result = _run("no-such-job")
    assert result.returncode != 0
    assert "no-such-job" in result.stderr


def test_postgres_job_refuses_a_non_local_database():
    remote = "postgresql://u:p@db.example.com:5432/x"
    result = _run("postgres-migrations-restore",
                  REZEF_CI_PG_SOURCE_URL=remote, REZEF_CI_PG_RESTORE_URL=remote)
    assert result.returncode != 0
    assert "127.0.0.1" in result.stderr or "localhost" in result.stderr
    assert "p@db.example.com" not in result.stdout + result.stderr


def test_postgres_job_without_urls_says_what_is_missing():
    env = {k: v for k, v in os.environ.items() if not k.startswith("REZEF_CI_PG_")}
    result = subprocess.run(["bash", str(SCRIPT), "postgres-migrations-restore"], cwd=ROOT,
                            capture_output=True, text=True, timeout=60, env=env)
    assert result.returncode != 0
    assert "REZEF_CI_PG_SOURCE_URL" in result.stderr
