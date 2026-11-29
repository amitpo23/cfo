"""Guard: every SUMIT endpoint path the integration names must exist in the
public OpenAPI snapshot (tests/fixtures/sumit_public_paths.json).

Reads only the committed fixture; no network access.
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "src" / "cfo" / "integrations" / "sumit_integration.py"
SNAPSHOT = ROOT / "tests" / "fixtures" / "sumit_public_paths.json"

# Paths the code uses that are absent from the public spec. Do NOT remove
# them here without owner review. Format: path -> note.
ABSENT_FROM_SPEC_PENDING_OWNER_REVIEW: dict[str, str] = {}


def _code_paths() -> set[str]:
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node.value.startswith("/")
            and node.value.endswith("/")
            and len(node.value) > 2
            and " " not in node.value
        ):
            found.add(node.value)
    return found


def test_snapshot_is_sane():
    paths = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert paths == sorted(paths)
    assert len(paths) == 88


def test_every_code_path_exists_in_public_spec():
    spec = set(json.loads(SNAPSHOT.read_text(encoding="utf-8")))
    code = _code_paths()
    assert code, "no SUMIT paths found in source; scanner is broken"
    missing = sorted(code - spec - set(ABSENT_FROM_SPEC_PENDING_OWNER_REVIEW))
    assert not missing, f"paths absent from the public SUMIT spec: {missing}"
