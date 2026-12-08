# pyetnic — Architecture

This document records the architectural decisions of the library. For the business rules
and ETNIC contracts, see `docs/SPEC.md`. Audit ids (`D1`, `D6`...) and sprint numbers
below resolve in tag `refactoring-records`: see "History" in `docs/SOURCES.md`.

## Layering

```
config → soap_client → services → public namespaces (eprom, seps)
```

- `config.py` — lazy `Config` (credentials, endpoints, env).
- `soap_client.py` — `SoapClientManager` (one zeep client per service, WSSE/X509 auth).
- `services/` — internal service classes + dataclasses (`models.py`). Not imported directly.
- `eprom/`, `seps/` — public namespaces re-exporting the stable API.

## Scope Boundary

pyetnic is a **contract-fidelity layer**, not a business layer. It accumulates business
*knowledge* in its documentation (`specs/`, `docs/SPEC.md`) but must not implement business
*logic* in its code. Decision recorded 2026-06-11 after the first full-scale production tests.

**Litmus test:** pyetnic code changes only when the ETNIC *contract* changes (WSDL, XSD,
error codes, nomenclatures). If a *circulaire* changes and pyetnic must change, the business
logic landed in the wrong place.

In scope (contract fidelity):

- Typed models mirroring the XSD contracts (including the Read/Save split).
- The typed exception hierarchy mapping ETNIC error codes (e.g. `20030`, `20028`) — error
  codes are part of the wire protocol, not policy.
- Nomenclature enums (wire-level value sets).
- Wire-safety transforms (`None`-stripping, D2) and request-shape gotchas (`implId`, D5).
- Documenting server-side business rules in docstrings and `specs/` (e.g. the 4-month
  anticipation limit, the two-school-year organisation linking semantics).

Out of scope (belongs to applications built on top, e.g. a school-management Django app):

- **Client-side pre-validation duplicating server rules** (e.g. rejecting a start date
  beyond 4 months before calling). Rules change by circulaire; the server is the authority.
  pyetnic surfaces the server's verdict as a typed exception instead of predicting it.
- **Workflow orchestration** (e.g. deciding which organisations to open from an inspector
  schedule, locating the head of a two-school-year UE and copying its dates).
- **Derived computations** the services do not expose (dixièmes, dotation/encadrement —
  the regulatory reference material lives with the consuming projects, not in this repository).
- **Convenience helpers that decide**: helpers may compose reads and fill wire-level
  requirements, never encode policy thresholds or fabricate decisions.

## Key Decisions

### Lazy Config via metaclass (Sprint 0)
`Config` uses a `_ConfigMeta` metaclass so attributes resolve on *access*, not at import.
`__getattr__` checks programmatic overrides first, then loads `.env` lazily, then reads
`os.environ`. This lets integrators (e.g. Django) set `Config.USERNAME = ...` before the
first SOAP call without manipulating `os.environ`. No side effects at `import pyetnic`.
The `.env` loader retries in cp1252 when UTF-8 decoding fails, because `.env` files edited
on Windows commonly come in that encoding.

### SOAP client manager + cache key (Sprint 1)
`SoapClientManager` caches one zeep client per `(service_name, ENV, USERNAME, SEPS_PFX_PATH,
secrets fingerprint, POOL_MAXSIZE)` tuple, so a runtime change of environment, credentials or
pool size yields a fresh client instead of a stale one (audit D1; `POOL_MAXSIZE` since #64; the
passwords since #53). The passwords themselves stay out of the key: it holds an HMAC-SHA256 of
`PASSWORD` and `SEPS_PFX_PASSWORD` under a key drawn at random for each process, so a leaked
fingerprint cannot be matched against a password list. `pyetnic.reset_clients()` (the public
face of `reset_cache()`) drops every client, for tests or a SEPS certificate renewed at the same
path. `call_service()` returns
`serialize_object(result, dict)` with a fixed shape: `{header: {requestId}, body: {success,
messages: {error/warning/info}, response}}`.

### Read/Save model split
Each document has separate dataclasses per XSD direction: read types (received, all fields)
vs `*Save` types (sent, only the modifiable subset). They are intentionally not merged —
they map to distinct XSD contracts (e.g. `Doc1PopulationLine` vs `Doc1PopulationLineSave`).

### Namespace split: eprom vs seps
Two public namespaces with different auth and maturity: `eprom` (WSSE UsernameToken, dev+prod)
and `seps` (X509 PFX, prod-only). They evolved separately; SEPS pioneered typed exceptions.

### One error mode: raise (Sprint 1, default in 0.3.0, the only mode since 1.0)
EPROM services raise the typed hierarchy (`EtnicError` ...) on a server refusal, as SEPS does:
the default since 0.3.0 (#35), the only behaviour since 1.0. The permissive mode of 0.3
(`permissive_errors()`, `Config.RAISE_ON_ERROR = False`, a `ContextVar` returning `None` or a
result with `success=False`) is gone; `strict_errors()` stays, without effect. A function
returns its model or raises, so its return type has no `Optional`. `signal_business_error()`
centralizes the raise so every `_parse_*_response` stays small and uniform, and routes each
code to its class with the service taken into account (`1545` differs between Documents 1
and 2).

### Concurrent calls (#64)
Every function of `pyetnic.eprom`, read or write, may be called from several threads at once
(pyetnic-mcp reads a school year's documents eight at a time). What a call keeps to itself,
and what the threads share:

- **Per call**: the request id, the request and its answer, and the conversion failures zeep
  reports while parsing that answer (`_conversion_failures`, a `ContextVar` set for the
  duration of the call; the log filter that collects them runs in the thread that logs).
- **Shared**: the service singletons, which hold nothing but their client manager, and, per
  service and cache key, one zeep client with its `requests.Session` and urllib3's connection
  pool. zeep 4.3 builds a new envelope for every call, keeps its per-call settings in a
  `threading.local`, and caches only pure computations on its XSD types
  (`functools.cached_property`: computed twice at worst); `UsernameToken` without digest keeps
  no state; urllib3's pool is thread-safe. Every HTTPS connection shares one `SSLContext`
  (next section): OpenSSL lets threads open connections on one context at once, and urllib3
  only writes to it the settings it already holds (`verify_mode`, ALPN).
- **Built once**: `_initialize_client` checks the cache, takes `_cache_lock` on a miss and
  checks again, so concurrent first calls of a service build one client (up to 0.3.0b5 each
  built its own and all but one were dropped). The lock is only taken on a miss: a call on a
  built client never waits. It is one lock for every service, because a build is CPU-bound
  (WSDL parsing) and under the GIL two builds side by side would not be faster.
  `reset_cache()` takes the same lock, so a client still being built when it is called does
  not survive it; a call that already holds a client finishes with it.

Not covered:

- Changing `Config` while calls are in flight. It is process-wide, read at every call (the
  cache key) and when a client is built: configure before starting the threads.
- Concurrent writes on one organisation: nothing serializes them, and
  `ajouter_attributions_document_3` reads before it writes, so two concurrent calls on one
  organisation can lose the attributions of one of them.
- SEPS: the same path plus the X509 signature (xmlsec), which no test runs from several
  threads.

`tests/regression/test_thread_safety.py` holds it: 8 threads read Document 3 through the
public function, the real `SoapClientManager` and the real zeep client, with a fake transport
that keeps every call of a round inside it until all are there; each call gets its own answer
and request id and its own conversion failures. With the WSDL load slowed down, 8 simultaneous first calls build one
client, before and after `reset_cache()`, and a build in progress does not survive a reset.

### One TLS context per process, one connection pool per client (#64)
requests (2.32 to 2.34 at least) lets urllib3 build an `SSLContext` for each new connection
and load requests' CA bundle (certifi's) into it: 0.3 s of CPU per connection with OpenSSL 3.0
(290 ms measured on Windows, Python 3.13), whereas a TLS 1.3 handshake with `ws-tq.etnic.be`
on a ready context takes 30 to 60 ms and next to no CPU. The context was the cost.

`_SharedTLSContextAdapter`, mounted on `https://` in each client's session, hands urllib3 one
context, built with the first client by `_new_tls_context()` (urllib3's defaults, certificate
and host name required, requests' bundle), through the hook requests documents for it
(`build_connection_pool_key_attributes`). It also keeps the bundle off the pool
(`cert_verify`): urllib3 loads a pool's `ca_certs` into whatever context it is given, for every
connection, so `ssl_context=` in `init_poolmanager` alone would not help. It does so only when
requests would verify with its default bundle (`verify` true, no client certificate); a bundle
from `REQUESTS_CA_BUNDLE`, `verify=False` or a client certificate take requests' own path. The
verification is the same: same bundle, same urllib3 settings. The context lives as long as the
process: it depends on no `Config` attribute, and `reset_cache()` leaves it.

The other option of #64, one `Session` per host shared by every service, would lower the number
of connections (with a session per service, up to one per thread and service) but not their
cost, which was the context's. It would also share cookies and session state between services,
and zeep's `Transport` modifies the session it is given (it mounts `file://`, sets the
User-Agent) whenever a client is built, possibly while other threads send through it. Each
client keeps its own session, hence its own pool.

`Config.POOL_MAXSIZE` (environment `PYETNIC_POOL_MAXSIZE`; unset, requests' 10) is the number of
connections each client's pool keeps. More threads than that on one service still work, but
urllib3 drops the extra connections after use ("Connection pool is full") and opens new ones:
raise it above the number of threads calling one service at once. It is part of the cache key.

Measured on TQ on 2026-12-01 (zeep 4.3.2, requests 2.32.5, urllib3 2.6.3, Python 3.13, OpenSSL
3.0, Windows), reading Documents 2 and 3 of the 84 organisations of 2025-2026 from 8 threads,
clients built beforehand: CPU from 6.5-7.5 s to 0.55-0.73 s, wall time from 2.4-3.6 s to
1.6-1.9 s, 10 to 12 connections either way. Every read had the fingerprint of the sequential
read.

### Private helpers module (Sprint 2)
`services/_helpers.py` holds `to_soap_dict()` (recursive, `exclude_none=True` — strips `None`
so partial updates don't send empty XML tags, audit D2) and `organisation_request_id()` (builds
the 4-field request id without `implId`, audit D5). Free functions, not methods, and private
(underscore) rather than public, so they stay free to change. `response_organisation_id()` (#51)
reads the identifier an answer returns, `implId` included.

### One `OrganisationId`, no key/identifier split (D6, settled for 1.0)
The audit (D6) proposed a request key without `implId` (`OrganisationReqIdCT`) beside the
response identifier (`OrganisationResIdCT`), so that the types would enforce "never send
`implId`". Since #51 every reader returns the answer's identifier, `implId` included, and the
usual call passes it back (`lire_document_3(lire_organisation(org_id).id)`): a request type
that refused `implId` would break that, and one that accepted it would enforce nothing. The rule
lives where it is cheap and certain: `organisation_request_id()` builds every request id
without `implId`, and the regression suite asserts it for each reader and writer. A single
`OrganisationId` (`implId` optional) stays both the key the caller builds and the identifier
pyetnic returns; only `creer_organisation` sends `implId`, its contract requiring it.

### Service singletons built at import, doing nothing until the first call (H7, settled for 1.0)
`pyetnic.services` instantiates one service per ETNIC service at import, and the namespaces
re-export their bound methods. The audit (H7) found this loaded the SEPS certificate at import;
it no longer does: a service only stores its name, and `SoapClientManager` builds the zeep
client, the WS-Security token and the X509 signature on the first call. Lazy module attributes
(PEP 562) would add nothing at run time and would hide the functions' signatures from type
checkers (pyetnic ships `py.typed`). `tests/regression/test_import_side_effects.py` pins that
`import pyetnic` reads no `.env`, certificate or WSDL and builds no client.

### Deprecated names removed in 1.0
`SoapError` and `TYPES_INTERVENTION_EXTERIEURE` warned through a module `__getattr__` (PEP 562)
from 0.3.0b3 and are gone since 1.0, with the permissive mode: the transport failures raise
`EtnicTransportError` itself, and the enum `TypeInterventionExterieure` replaces the list. A
name deprecated in 1.x will follow the same path: a warning that names the caller's line, then
its removal in 2.0.

### Dataclasses over Pydantic (Sprint 0 decision, kept for 1.0)
Models are stdlib dataclasses, and pyetnic has no runtime dependency on Pydantic. The field
metadata gives tools that build schemas (pydantic, an MCP server) what they need without it:
pydantic reads a stdlib dataclass as it is. Moving to Pydantic models would change every
model's construction and equality, a 2.0 change at least.

### Field metadata (2026-11-29 for EPROM, 2026-12-08 for SEPS, #63)
The meaning of a field lives next to it, for tools that read models (an MCP server first):
each field of the 41 models of `pyetnic.eprom` and the 30 of `pyetnic.seps` carries
`dataclasses.field(metadata=...)` with

- `description`: one to three sentences in French (English up to 0.3.0b6, #66), the meaning,
  the workflow phase that makes the field writable, the dated observations a reader of the
  values needs; wire values quoted verbatim, details left to the spec; the school's words
  (Doc A, Documents 1 to 3, approval by the administration, "la vérification");
- `deprecated: True` for a field the manual says is no longer used;
- `personal_data: True` for a field that identifies a person, directly or not (the teachers of
  the Document 3, every `teUserMaj`; in SEPS, the NISS, the CFWB number, names, sex, birth,
  death, address, nationality, the users of the audit). A field holding a nested model is
  flagged only when every field of that model is (`EtudiantDetails.adresse`, not
  `InscriptionResult.inscription`). A sensitive value that identifies nobody (a result, the
  FSE data) is not flagged: the convention has no key for it.

`description` and `deprecated` are JSON Schema names: pydantic copies them into the schemas it
builds from a stdlib dataclass, so the MCP SDK (2.3) publishes them for a dataclass nested in a
tool result without any catalogue of its own (verified on 2026-11-29; the SDK drops them for a
dataclass returned at top level). pydantic ignores other keys: a consumer maps `personal_data`
itself. `dataclasses.field` is called by its own name, never through a helper: type checkers
only recognise it there, and would otherwise show required fields as optional. Metadata does
not change construction, equality or `to_soap_dict`, and `help()` or an editor does not show
it, so the docstrings stay. A subclass redeclares an inherited field to give it another
description (`Organisation`'s three document statuses, always `None`): the field keeps its
position. `tests/unit/test_field_metadata.py` holds every dataclass exported by
`pyetnic.eprom` and `pyetnic.seps` to the convention and pins the fields flagged `deprecated`
and `personal_data`. The SEPS descriptions were written and then reviewed against specs 09 to
13 and 15 by one reader per family (student, inscription read, writes and results).

## Known Limitations

- Concurrent use is guaranteed for `pyetnic.eprom` only, within the limits of "Concurrent calls"
  above; SEPS is not covered.
- Each client has its own connection pool: `n` threads reading `k` services may open up to
  `n × k` connections, each a TLS handshake (cheap since #64, the context being shared).
- `Organisation.statutDocument*` fields are always `None` when the object comes from
  `lire_organisation()` — they are only populated on the `lister_formations()` aperçu.
- `ENV=dev` reaches TQ, the ETNIC test environment: never deploy with it.
- A value that does not match its simple type in a response (a decimal in an `xs:int`)
  raises `EtnicResponseError` (#52): zeep logs the conversion error and would hand `None` on,
  so `call_service` collects these log records during the call (a filter on zeep's two
  conversion loggers) and raises after parsing, with the failed values and the whole
  response. Detection depends on zeep's log: a zeep logger disabled or set above `ERROR`
  turns it off, and pyetnic then logs a warning once. A request that breaks the contract is
  refused before sending, as `EtnicValidationError`.
- An empty element is not such a failure: zeep reads it as `None` whatever its type, and
  pyetnic checks no type at run time, so a `None` lands silently in a field the model
  declares `str` (the Document 2 fields fixed in 0.3.0b4). The models follow the XSD
  (`tests/unit/test_models_contract.py`) and, where ETNIC sends a required element empty,
  admit `None`. `tests/integration/eprom/test_declared_types_integration.py` checks every
  EPROM read of TQ against the declared types (`tests/declared_types.py`). On 2026-11-29
  every EPROM read of production 2024-2025 to 2026-2027 (1,140 documents) matched them.

## Not Yet Decided

Nothing open at 1.0: the backlog lives in the GitHub issues.
