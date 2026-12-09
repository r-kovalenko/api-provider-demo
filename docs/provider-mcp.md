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

The tests initialize real SDK client/server pairs over memory streams and subprocess
stdio. No credentials, network services, or model providers are required.

## Start the stdio server

From the checkout, run `python -m app.mcp_server`. An MCP client must own its stdin
and stdout; stdout contains only newline-delimited MCP protocol messages, and
diagnostics go to stderr. It waits for the client's initialization handshake.
For a synthetic client that starts, exercises and closes the process:

```sh
python scripts/smoke_provider_mcp.py
```

After installing the built wheel with `python -m pip install .`, clients may launch
`provider-mcp` or `python -m app.mcp_server` from any directory. The wheel bundles
only `contracts/v1.json`, `contracts/v2.json`, and `docs/changelog.md`, copied from
the authoritative sources during build. Source references and fingerprints stay
the same. CI installs the wheel outside the checkout and calls all operations.

For Docker, build first and configure a stdio client with command `docker` and
arguments `compose run --rm --no-deps -T provider-mcp`, using this checkout as its
working directory:

```sh
docker compose build provider-mcp
docker compose run --rm --no-deps -T provider-mcp
# Synthetic client against the built image:
docker build -t api-provider-demo .
python scripts/smoke_provider_mcp.py --image api-provider-demo
```

Do not allocate a TTY: it corrupts the protocol stream. Compose disables networking,
publishes no ports, runs as UID 10001, uses a read-only filesystem, drops capabilities,
and caps memory, CPU and process count. No secrets or host directories are mounted.
The default image command still serves the synthetic HTTP API; the MCP command is
explicit. There is no HTTP MCP endpoint or public authentication in this checkpoint.

Clients should allow 30 seconds for cold initialization and bound requests. The
synthetic client enforces a 60-second overall deadline; CI adds a 90-second process
limit. EOF closes the session, the SDK client owns child-process cleanup, and Compose
allows five seconds for stop before termination. Tests enforce EOF and rejected-frame
exit deadlines. A stdio frame exceeding 16 KiB or invalid UTF-8 closes the session
before parsing; malformed JSON uses SDK protocol error handling. The trusted local
client must close stdin or terminate an idle process; this is not a public server.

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
