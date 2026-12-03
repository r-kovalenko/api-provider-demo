# Customer API changelog

## 2.0.0

Four breaking scenarios and one compatible addition relative to 1.0.0:

- [customer-name-rename](migration-v2.md#customer-name-rename): required response `name`
  becomes `full_name`; integer `id` is unchanged.
- [customer-summary-removal](migration-v2.md#customer-summary-removal): customer summary
  GET endpoint removed with no replacement.
- [contact-channel-required](migration-v2.md#contact-channel-required): contact-preview
  POST now requires an explicit channel; `{}` returns 422.
- [preference-revision-type](migration-v2.md#preference-revision-type): preferences
  response revision changes from integer to string.
- [capabilities-addition](migration-v2.md#capabilities-addition): capabilities GET added.
  Compatible in isolation; the complete v2 contract is breaking.

See the [scenario catalog](scenarios.md) for verified primary oasdiff 1.37.0 rules and
[migration cases](migration-cases.json) for version/source mappings and HTTP outcomes.
Secondary schema and operation-ID changes also appear in oasdiff.

## 1.0.0

Customer reads return integer `id` and required `name`. Summary is available,
contact preview defaults the channel to email, preferences use an integer revision,
and capabilities discovery is absent. Only synthetic customer `1` exists; other integer
identifiers return 404. Neither version sends messages or persists preview requests.
