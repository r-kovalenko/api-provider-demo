# Migrate customer responses to version 2

Select `/v2` only after adapting affected call sites. The full upgrade is breaking.
Keep deliberate v1 consumer examples as regression fixtures. All data is synthetic;
contact previews send nothing and persist nothing.

The [machine-readable cases](migration-cases.json) map stable anchors below to both
contracts and executable HTTP examples. CI checks their source mappings and outcomes.
Contract paths omit the `/v1` or `/v2` prefix used by HTTP requests.

<a id="customer-name-rename"></a>
## Customer name rename

Before: `GET /v1/customers/1` returns `{"id":1,"name":"Demo Customer"}`.
After: `GET /v2/customers/1` returns `{"id":1,"full_name":"Demo Customer"}`.
Change the response model and `customer["name"]` access to `customer["full_name"]`.
Keep integer `id`. A v1 parser must reject missing `name`; do not hide incompatibility
with a default empty string. The migrated parser must require `full_name`.

<a id="customer-summary-removal"></a>
## Removed summary endpoint

Before: `GET /v1/customers/1/summary` returns
`{"customer_id":1,"summary":"Synthetic customer summary"}`.
After: the same route under `/v2` returns HTTP 404. There is **no replacement**.
Disable the summary feature for v2 or retain v1 until the product owner chooses an
alternative. Do not fabricate a summary from `full_name` or retry indefinitely.
The migrated outcome is explicitly unavailable, not a successful replacement call.

<a id="contact-channel-required"></a>
## Required contact channel

Before: `POST /v1/customers/1/contact-preview` with `{}` returns
`{"customer_id":1,"channel":"email","delivered":false}`.
The same body under `/v2` returns HTTP 422 with missing `body.channel`.
After migration, send `{"channel":"email"}` or `{"channel":"sms"}` explicitly.
The response contains the chosen channel and `delivered: false`.

Choose the channel from application context; do not infer consent or delivery.
Test omitted, null, unknown and numeric channels, plus valid email/sms. Both versions
reject extra fields. Successful previews never authorize or perform message delivery.

<a id="preference-revision-type"></a>
## Revision becomes an opaque string

Before: `GET /v1/customers/1/preferences` returns `{"revision":1}`.
After: `GET /v2/customers/1/preferences` returns `{"revision":"rev-1"}`.
Change the response model from integer to string. Preserve the entire token; do not
cast it to an integer, strip its prefix, increment it, or assume ordering semantics.
Test v1 integer-parser rejection and exact preservation by the migrated string parser.

<a id="capabilities-addition"></a>
## Optional capabilities discovery

`GET /v1/capabilities` returns 404. `GET /v2/capabilities` returns
`{"channels":["email","sms"]}`. Existing clients need no change for this addition
alone. New clients may opt in; mixed-version clients must handle v1 absence explicitly.
This does not make the other v2 changes compatible.

## Consumer handoff and validation

Consumer [#7](https://github.com/r-kovalenko/api-consumer-demo/issues/7) will add named
v1 call sites using these case IDs; [#8](https://github.com/r-kovalenko/api-consumer-demo/issues/8)
will add opt-in adaptations: `full_name`, explicit channel, opaque revision,
unavailable summary and optional discovery. These remain separate implementation tasks.

- Preserve v1 success and deliberate v2 incompatibility cases.
- Verify adapted v2 success where a replacement exists; summary remains unavailable.
- Handle customer 404, input 422 and HTTP/timeouts in consumer integrations.
- Use synthetic fixtures, not live services or credentials.

Run `python -m pytest tests/test_migration_guidance.py` from the repository root.
It checks source/version mappings and executes all documented HTTP cases in-process.
The broader suite checks invalid requests and full OpenAPI fixture drift.
