# DyFile Connector and Pipeline Contract — v1
Connectors are optional extensions. The DyFile storage core does not import provider SDKs or call external services.

## Manifest
Every connector must publish a signed, versioned manifest containing:
- connector_id: reverse-DNS identifier controlled by its publisher
- display_name, publisher, version, contract_version
- supported_platforms and minimum DyFile version
- requested_capabilities and data_scopes
- event_types and action_types with JSON schemas
- secret_reference_ids (never secret values)
- network destinations, egress classes and data residency
- timeout, concurrency, rate and retry limits
- signature algorithm, signer key id and signature

## Capability model
Default is deny. Capabilities are granted per tenant, user, device, connector and collection. Examples: metadata.read, content.read, content.import, content.export, events.subscribe, pipeline.execute. A connector may not expand its own permissions.

## Execution boundary
Connectors execute in a separate process with a narrow IPC protocol. The host validates input/output schemas, enforces timeouts and quotas, records audit events, and can revoke a connector. Native code is never loaded into the storage core. File contents are passed only for the selected operation and only after explicit authorization.

## Pipeline contract
A pipeline is a versioned directed acyclic graph of typed steps:
- trigger
- filter
- transform
- approval
- action
- verify
- audit

Each execution receives a unique run id, idempotency key, tenant id, actor identity, immutable input reference and policy snapshot. Retries are bounded and only allowed for idempotent steps. Side-effecting actions require explicit policy and optional human approval. Cancellation and replay protection are mandatory.

## AI/provider integrations
ChatGPT, Gemini/Google AI Studio, Grok, Mistral and other AI services are separate provider adapters, not privileged core components. A provider receives no file data unless the user selects the files, reviews the payload summary and approves export. Local models and offline workflows remain available. API availability, terms, quotas and provider capabilities vary and must be checked by the adapter at runtime.

## Acceptance tests before connector marketplace release
- Invalid or unsigned manifest rejected.
- Connector cannot access ungranted file or collection.
- Revoked connector loses all new grants immediately.
- Secret material is never returned by manifest or logs.
- Timeouts, oversized payloads, malformed schemas and retry storms are bounded.
- Duplicate pipeline delivery does not duplicate non-idempotent effects.
- Cross-tenant connector access is denied.
- All file exports and provider transmissions are audit-visible.
