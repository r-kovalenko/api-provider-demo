"""Keep the migration handoff tied to documented sources, fixtures and HTTP behavior."""

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "docs/migration-cases.json").read_text(encoding="utf-8"))
CASES = MANIFEST["cases"]


def test_catalog_has_complete_unique_source_mapping():
    catalog = (ROOT / "docs/scenarios.md").read_text(encoding="utf-8")
    expected = set(re.findall(r"^\| `([^`]+)` \|", catalog, re.MULTILINE))
    ids = [case["id"] for case in CASES]
    assert MANIFEST["schema_version"] == 1
    assert len(ids) == len(set(ids)) == 5
    assert set(ids) == expected
    changelog = (ROOT / "docs/changelog.md").read_text(encoding="utf-8")
    for case in CASES:
        assert f"(migration-v2.md#{case['id']})" in changelog
        assert case["compatibility"] in {"breaking", "compatible_addition"}


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_version_and_source_mappings_resolve(case):
    source, anchor = case["source"].split("#")
    assert source == "docs/migration-v2.md"
    text = (ROOT / source).read_text(encoding="utf-8")
    assert text.count(f'<a id="{anchor}"></a>') == 1
    assert anchor == case["id"]
    assert set(case["contracts"]) == {"v1", "v2"}
    assert {example["version"] for example in case["examples"]} == {"v1", "v2"}
    for version, ref in case["contracts"].items():
        assert ref["file"] == f"contracts/{version}.json"
        document = json.loads((ROOT / ref["file"]).read_text(encoding="utf-8"))
        assert (
            document["info"]["version"] == ref["version"] == {"v1": "1.0.0", "v2": "2.0.0"}[version]
        )
        segments = [s.replace("~1", "/").replace("~0", "~") for s in ref["pointer"].split("/")[1:]]
        assert segments == ["paths", case["path"], case["method"]]
        operation = document["paths"].get(case["path"], {}).get(case["method"])
        assert (operation is not None) == ref["present"]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_documented_before_after_examples(case):
    with TestClient(app) as client:
        for example in case["examples"]:
            assert example["url"] == f"/{example['version']}" + case["path"].replace(
                "{customer_id}", "1"
            )
            response = client.request(
                case["method"],
                example["url"],
                **({"json": example["body"]} if "body" in example else {}),
            )
            assert response.status_code == example["status"]
            if "error_location" in example:
                assert response.json()["detail"][0]["loc"] == example["error_location"]
                assert response.json()["detail"][0]["type"] == "missing"
            else:
                assert response.json() == example["response"]
