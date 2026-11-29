"""Guard: every SUMIT endpoint path named anywhere in src/cfo must exist in
the public OpenAPI snapshot (tests/fixtures/sumit_public_paths.json).

Reads only the committed fixture; no network access.
"""
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "cfo"
SNAPSHOT = ROOT / "tests" / "fixtures" / "sumit_public_paths.json"

# Paths the code uses that are absent from the public spec. Do NOT remove
# them here without owner review. Format: path -> note.
ABSENT_FROM_SPEC_PENDING_OWNER_REVIEW: dict[str, str] = {}

# Every SUMIT path is 2-3 lowercase segments between slashes.
_SHAPE = re.compile(r"^/[a-z]+(/[a-z]+){1,2}/$")
# 'customerservice' belongs to a path removed from the spec on 29/11/2026;
# it stays known so that re-introducing one is caught, not filtered out.
_EXTRA_KNOWN_SEGMENTS = {"customerservice"}

_MUST_CONTRIBUTE = (
    "services/recurring_billing_service.py",
    "services/sumit_quota.py",
    "services/office_capabilities.py",
)


def _spec() -> set[str]:
    return set(json.loads(SNAPSHOT.read_text(encoding="utf-8")))


def _known_segments() -> set[str]:
    return {p.split("/")[1] for p in _spec()} | _EXTRA_KNOWN_SEGMENTS


def _paths_in_source(source: str, known_segments: set[str]) -> set[str]:
    """SUMIT-shaped path literals in a module that references SUMIT.

    Modules that never mention SUMIT (Open Finance client, Rezef's own
    FastAPI routes) are skipped, and the first segment must be a SUMIT
    service name, so Rezef route strings like /payment/success/ are not
    collected.
    """
    if not re.search(r"sumit", source, re.IGNORECASE):
        return set()
    found = set()
    for node in ast.walk(ast.parse(source)):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and _SHAPE.match(node.value)
            and node.value.split("/")[1] in known_segments
        ):
            found.add(node.value)
    return found


def _code_paths() -> dict[str, set[str]]:
    segments = _known_segments()
    out: dict[str, set[str]] = {}
    for f in sorted(SRC.rglob("*.py")):
        paths = _paths_in_source(f.read_text(encoding="utf-8"), segments)
        if paths:
            out[f.relative_to(SRC).as_posix()] = paths
    return out


def test_snapshot_is_sane():
    paths = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert paths == sorted(paths)
    assert len(paths) == 88
    assert all(_SHAPE.match(p) for p in paths), "spec path outside scanner shape"


def test_scanner_flags_removed_path_and_ignores_rezef_routes():
    seg = _known_segments()
    src = (
        "# sumit\n"
        'A = "/customerservice/tickets/create/"\n'
        'B = "/payment/success/"\n'
        'C = "/api/payments/"\n'
    )
    assert _paths_in_source(src, seg) == {"/customerservice/tickets/create/"}
    assert _paths_in_source(src.replace("sumit", "x"), seg) == set()


def test_scan_covers_other_modules():
    by_module = _code_paths()
    assert by_module, "no SUMIT paths found in source; scanner is broken"
    for m in _MUST_CONTRIBUTE:
        assert by_module.get(m), f"{m} contributed no SUMIT paths"
    assert "integrations/sumit_integration.py" in by_module


def test_every_code_path_exists_in_public_spec():
    spec = _spec()
    allowed = spec | set(ABSENT_FROM_SPEC_PENDING_OWNER_REVIEW)
    missing = {
        m: sorted(p - allowed) for m, p in _code_paths().items() if p - allowed
    }
    assert not missing, f"paths absent from the public SUMIT spec: {missing}"
