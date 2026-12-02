# Versioned synthetic scenarios

The fixtures in `contracts/v1.json` and `contracts/v2.json` are generated from the
two mounted FastAPI applications. Paths inside a fixture omit `/v1` or `/v2`;
use that prefix when making HTTP requests. Only customer `1` exists. All data is
synthetic and deterministic; restarting the process changes no state.

| Scenario ID | Method and contract path | v1 | v2 | Compatibility / primary oasdiff rule |
| --- | --- | --- | --- | --- |
| `customer-name-rename` | GET `/customers/{customer_id}` | Required `name` | Required `full_name`; no `name` | Breaking: `response-required-property-removed` |
| `customer-summary-removal` | GET `/customers/{customer_id}/summary` | Returns `{customer_id: 1, summary: "Synthetic customer summary"}` | Route absent, HTTP 404 | Breaking: `api-path-removed-without-deprecation` |
| `contact-channel-required` | POST `/customers/{customer_id}/contact-preview` | `{}` defaults to email | `{}` returns HTTP 422; `channel` required | Breaking: `request-property-became-required` |
| `preference-revision-type` | GET `/customers/{customer_id}/preferences` | `revision: 1` (integer) | `revision: "rev-1"` (string) | Breaking: `response-property-type-changed` |
| `capabilities-addition` | GET `/capabilities` | Route absent, HTTP 404 | `{channels: ["email", "sms"]}` | Compatible addition: `endpoint-added` |

These primary rule IDs were verified against the Copilot project's pinned oasdiff
1.37.0. Its changelog also reports schema/operation-ID changes, the removed channel
default, and the added response property; the table is not an exhaustive changelog.
The addition is compatible in isolation: **the complete v2 contract is breaking**.
Keep the original customer `id` integer and v1 `name` response unchanged so the
existing consumer demo remains a valid v1 client.

## Try the required-field scenario

Start the API using the root README. These PowerShell requests demonstrate the
same empty request changing from valid to invalid:

```powershell
Invoke-RestMethod http://localhost:8000/v1/customers/1/contact-preview -Method Post -ContentType application/json -Body '{}'
# Expected: customer_id=1, channel=email, delivered=False
Invoke-WebRequest http://localhost:8000/v2/customers/1/contact-preview -Method Post -ContentType application/json -Body '{}' -SkipHttpErrorCheck
# Expected HTTP 422 (PowerShell 7); Windows PowerShell 5 reports an HTTP error instead.
Invoke-RestMethod http://localhost:8000/v2/customers/1/contact-preview -Method Post -ContentType application/json -Body '{"channel":"email"}'
# Expected: customer_id=1, channel=email, delivered=False
```

Explicit `email` and `sms` channels work in both versions. Null, numeric, unknown
channels and extra request fields are rejected with HTTP 422. Missing customer IDs
return 404, malformed integer IDs return 422. The preview never delivers a message,
creates a customer, or persists a write; repeated calls return the same result.

## Reproduce and validate

From the repository root, with the locked development environment installed:

```sh
python -m scripts.export_contracts
python -m pytest --cov=app
git diff -- contracts/
```

Commit regenerated fixtures together with implementation changes. CI compares each
full exported fixture against its runtime OpenAPI schema, and tests the HTTP behavior
and schema boundaries for all five cases. These tests do not download a comparison
engine or contact a live provider. To inspect deterministic comparison evidence,
upload the fixtures as two versions in Copilot and compare v1 → v2, or use its pinned
binary: `oasdiff changelog contracts/v1.json contracts/v2.json --format json`.

This completes provider task #7's fixture/runtime scope. Detailed migration examples,
source anchors and fixture-to-consumer mappings remain task #8. The existing
`migration-v2.md` describes only the original name rename. MCP operations and
transport remain #9/#10; no production customer data or credentials are needed.
