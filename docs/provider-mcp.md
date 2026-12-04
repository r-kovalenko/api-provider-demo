# Provider MCP metadata operations

The official Python MCP SDK exposes three read-only operations through
`app.mcp_server.create_server()`. Each requires exactly `{"version":"v1"}` or
`{"version":"v2"}`; extra arguments, paths, URLs, and other versions are rejected.

| Operation | Returned data |
| --- | --- |
| `get_openapi_spec` | Complete checked-in OpenAPI fixture, API version, source reference and SHA-256 |
| `get_api_version` | API version, contract source reference and SHA-256 |
| `get_changelog` | Selected version's changelog heading and content, source reference and SHA-256 |

Successful results contain a typed `data` object in both `structuredContent` and
JSON text content. Tool discovery publishes input/output JSON schemas. `v1` maps
to `1.0.0` and `v2` to `2.0.0`; the fixture's version must agree. Contracts are
authoritative local files, with tests verifying agreement with FastAPI OpenAPI.
Contract hashes use sorted, compact UTF-8 JSON, independent of file indentation.
Changelog hashes cover the returned section with LF line endings and a trailing
newline. Source references are relative paths, never absolute host paths.

## Try it offline

After installing development requirements from the README, run from the checkout:

```sh
python -m pytest tests/test_provider_mcp.py -q
python -c "from app.mcp_server import call_metadata; from app.provider_metadata import ProviderMetadata; print(call_metadata(ProviderMetadata(), 'get_api_version', {'version': 'v2'}).model_dump_json(by_alias=True, indent=2))"
```

The tests initialize a real SDK client/server pair over in-memory streams, discover
schemas, and call every operation for both versions. No credentials, network
services, or model providers are required. Process transport, startup commands,
and container fixture packaging are the separate follow-up task #10. The existing
HTTP service/container does not expose these MCP operations yet.

## Boundaries and failures

Only fixed files under the trusted checkout root are read. Symlink fixtures and
directories are rejected. External OpenAPI references remain data and are never
fetched. Documentation and description text cannot authorize actions. There are
no writes, subprocesses, or outbound requests in these operations. Fixture files
must be regular UTF-8 files, at most 1 MiB each; serialized results (including both
structured and text content) are limited to 1 MiB. One operation runs at a time;
overlapping calls return `busy` rather than queueing work. The checkout must remain
controlled by the host; this is not a sandbox against concurrent local file edits.

Failures set `isError` and return `{"error":{"code":"..."}}` in both content
forms. Error responses deliberately do not satisfy the success `data` schema.

| Code | Meaning |
| --- | --- |
| `unknown_tool` | Operation is outside the three-tool allowlist |
| `unknown_version` | A string version is not `v1` or `v2` |
| `invalid_arguments` | Missing, wrongly typed, or extra arguments |
| `fixture_unavailable` | Missing, unreadable, nonregular, or symlinked source |
| `invalid_fixture` | Invalid UTF-8/JSON, malformed contract metadata, version mismatch, or missing/duplicate/empty changelog section |
| `fixture_too_large` | Source exceeds the read budget |
| `response_too_large` | Serialized success result exceeds the output budget |
| `busy` | Another metadata operation is running |

Errors expose stable codes without source contents, filesystem paths, or exception
details. Clients should surface these failures rather than invent missing evidence.
