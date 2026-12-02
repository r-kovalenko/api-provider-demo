"""Observable compatibility cases; fixture drift is checked separately."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parents[1]


def contract(version):
    return json.loads((ROOT / "contracts" / f"{version}.json").read_text(encoding="utf-8"))


def schema(document, path, method="get", request=False):
    operation = document["paths"][path][method]
    media = operation["requestBody"] if request else operation["responses"]["200"]
    reference = media["content"]["application/json"]["schema"]["$ref"]
    return document["components"]["schemas"][reference.rsplit("/", 1)[1]]


def test_removed_endpoint():
    assert client.get("/v1/customers/1/summary").json() == {
        "customer_id": 1,
        "summary": "Synthetic customer summary",
    }
    assert client.get("/v2/customers/1/summary").status_code == 404
    path = "/customers/{customer_id}/summary"
    assert path in contract("v1")["paths"]
    assert path not in contract("v2")["paths"]


def test_new_required_field_rejects_previously_valid_request():
    old = client.post("/v1/customers/1/contact-preview", json={})
    assert old.status_code == 200
    assert old.json() == {"customer_id": 1, "channel": "email", "delivered": False}
    new = client.post("/v2/customers/1/contact-preview", json={})
    assert new.status_code == 422
    assert new.json()["detail"][0]["loc"] == ["body", "channel"]
    path = "/customers/{customer_id}/contact-preview"
    old_schema = schema(contract("v1"), path, "post", request=True)
    new_schema = schema(contract("v2"), path, "post", request=True)
    assert "channel" not in old_schema.get("required", [])
    assert "channel" in new_schema["required"]


@pytest.mark.parametrize("version", ["v1", "v2"])
@pytest.mark.parametrize("channel", ["email", "sms"])
def test_explicit_contact_channel_remains_compatible_and_never_delivers(version, channel):
    before = client.get(f"/{version}/customers/1").json()
    for _ in range(2):
        response = client.post(f"/{version}/customers/1/contact-preview", json={"channel": channel})
        assert response.status_code == 200
        assert response.json() == {"customer_id": 1, "channel": channel, "delivered": False}
    assert client.get(f"/{version}/customers/1").json() == before


@pytest.mark.parametrize("version", ["v1", "v2"])
@pytest.mark.parametrize(
    "payload",
    [{"channel": "fax"}, {"channel": None}, {"channel": 1}, {"channel": "email", "send": True}],
)
def test_invalid_contact_requests(version, payload):
    assert client.post(f"/{version}/customers/1/contact-preview", json=payload).status_code == 422


def test_response_type_change():
    assert client.get("/v1/customers/1/preferences").json() == {"revision": 1}
    assert client.get("/v2/customers/1/preferences").json() == {"revision": "rev-1"}
    path = "/customers/{customer_id}/preferences"
    assert schema(contract("v1"), path)["properties"]["revision"]["type"] == "integer"
    assert schema(contract("v2"), path)["properties"]["revision"]["type"] == "string"


def test_compatible_addition_preserves_existing_route():
    assert client.get("/v1/capabilities").status_code == 404
    assert client.get("/v2/capabilities").json() == {"channels": ["email", "sms"]}
    assert "/capabilities" not in contract("v1")["paths"]
    assert "/capabilities" in contract("v2")["paths"]
    # A client using the preserved id remains compatible; the rename is a separate case.
    assert client.get("/v1/customers/1").json()["id"] == client.get("/v2/customers/1").json()["id"]


@pytest.mark.parametrize("version", ["v1", "v2"])
@pytest.mark.parametrize("identifier,status", [(99, 404), ("invalid", 422)])
def test_unknown_or_invalid_customer_on_new_routes(version, identifier, status):
    assert client.get(f"/{version}/customers/{identifier}/preferences").status_code == status
    assert (
        client.post(
            f"/{version}/customers/{identifier}/contact-preview", json={"channel": "email"}
        ).status_code
        == status
    )
    if version == "v1":
        assert client.get(f"/{version}/customers/{identifier}/summary").status_code == status


def test_rename_is_explicit_in_contracts():
    path = "/customers/{customer_id}"
    old, new = schema(contract("v1"), path), schema(contract("v2"), path)
    assert "name" in old["required"] and "name" not in new["properties"]
    assert "full_name" in new["required"] and "full_name" not in old["properties"]
    assert old["properties"]["id"] == new["properties"]["id"]
