# Backwards Compatibility Policy

> **Status**: Active policy from 1.0.0 (applied to the stable API since 0.1.0)
> **Scope**: the stable API is frozen until 2.0.0

This document defines which parts of pyetnic are considered stable and cannot be broken without a major version bump, and which parts are "in construction" and may evolve freely.

---

## Principle

Since 1.0.0 every symbol listed in `PUBLIC_API_SURFACE.md` is stable. Before 1.0 we distinguished between:

- **Stable API**: used in production (by the author or known dependents), preserved across minor versions;
- **Construction API**: exported but not in production use, free to change.

1.0.0 promoted every construction API and removed the deprecated names. The construction
category stays for what a 1.x release adds: such a symbol is marked so in
`PUBLIC_API_SURFACE.md` and changes freely until a later minor release promotes it.

The authoritative list lives in [`PUBLIC_API_SURFACE.md`](./PUBLIC_API_SURFACE.md). This document describes the rules that apply to each category.

---

## Stable API rules

For any symbol listed as **stable** in `PUBLIC_API_SURFACE.md`:

### Functions

- **Names** are frozen. Renaming requires a deprecation alias and a major version bump.
- **Parameter names** are frozen. Renaming a parameter is a breaking change.
- **Parameter order** for positional args is frozen.
- **Adding new parameters** is allowed only if they have default values.
- **Return types** are frozen. The concrete dataclass returned may gain new optional fields but cannot remove or rename existing ones.
- **Exception types raised** may be refined (a function may start raising a more specific subclass), but the base type expected by callers must remain compatible.

### Dataclasses

- **Existing fields** cannot be removed or renamed.
- **New fields** must have defaults (so existing constructor calls still work).
- **Field types** may be widened (e.g. `int` → `int | None`) but not narrowed.

### Configuration

- `Config` attribute names are frozen.
- Environment variable names (`DEV_USERNAME`, `PROD_PASSWORD`, `DEFAULT_ETABID`, etc.) are frozen.
- `.env` file format is frozen.

### Error handling contract

When a stable function changes its error handling behavior (e.g. starts raising instead of returning `None`), the new behavior must be:

1. **Opt-in** via a parameter defaulting to the old behavior, OR
2. **Backward compatible** in the sense that old callers' error paths still work (e.g. the raised exception subclasses a type they were already handling)

### Message texts

The text pyetnic writes is not part of the API, stable or not: exception messages (`str(exc)`,
`exc.message`), warning messages, and the field descriptions in the models' metadata may change
at any version (they went from English to French in #66). Callers test the exception type and
its attributes (`code`, `description`, `request_id`, and those of a subclass such as `values`,
`cf_num`, `niss`), never the message. On a refusal by ETNIC, `description` is ETNIC's own text,
passed on verbatim.

## Construction API rules

For any symbol listed as **construction** in `PUBLIC_API_SURFACE.md`:

- No rétrocompatibility guarantee.
- May be renamed, refactored, rewritten, or removed at any minor version.
- Should still be tested (unit tests at minimum), but not via regression tests of the public API.
- Documentation should make clear the API is unstable (docstrings, README warnings).

---

## Deprecation process

When we want to change a stable symbol, the process is:

1. **Introduce the new behavior** alongside the old one, typically via a new parameter or a new function.
2. **Mark the old behavior as deprecated** using `warnings.warn(DeprecationWarning, ...)` with a clear message including the target removal version.
3. **Update documentation** (README, docstrings, CHANGELOG) to point to the new way.
4. **Wait at least one minor version** before removing the old behavior.
5. **Remove in the next major version** (e.g. deprecated in 0.2.0, removed in 1.0.0).

Example: typed errors. Until 0.2, readers and writers returned `None` when the server refused
a call, and callers opted in to typed exceptions with `strict_errors()`. In 0.3.0 the default
switched to raising (#35), a breaking change announced in the CHANGELOG with its migration
path; the old behaviour stayed available, deprecated and warning, as `permissive_errors()`
or `Config.RAISE_ON_ERROR = False`. 1.0.0 removed it, once every known consumer ran on 0.3
without a deprecation warning. `strict_errors()` stays, without effect.

---

## Version bumping rules

This project follows [Semantic Versioning](https://semver.org/):

| Version | Meaning |
|---|---|
| `0.x.y` | Pre-1.0. Minor bumps could contain breaking changes to construction APIs but not to stable APIs. |
| `1.0.0` | First stable release (2026-12). Stable API frozen; every construction API promoted. |
| `1.x.y` | Minor bumps add features (new symbols, optional parameters, new optional fields) and may deprecate; patch bumps fix bugs. Neither breaks the stable API. |
| `2.0.0` | The next breaking change: it removes what 1.x deprecated. |

A new ETNIC contract version that changes a stable model or function follows the same rules:
an added optional field is a minor change, a removed or renamed one waits for 2.0 behind a
deprecation.

Trajectory:
- **0.0.12** -> **0.1.0b1**: end of Sprint 4, stable beta.
- **0.2.0b1**: SEPS follows the live contracts (construction APIs changed).
- **0.3.0b1**: EPROM catches up (Organisation v8, Document 1D); two announced breaking changes
  to stable functions, each with its migration path in the CHANGELOG: refusals raise by
  default (the old mode stays, deprecated, until 1.0) and `approuver_document_1` requires
  the population (a call without it never succeeded).
- **Before 1.0.0**: every deprecated name warns (`SoapError` and
  `TYPES_INTERVENTION_EXTERIEURE` through their namespace's `__getattr__`, the permissive mode
  since 0.3.0); D6 (one `OrganisationId`) and H7 (no I/O at import) are settled without a
  breaking change (`docs/ARCHITECTURE.md`, Key Decisions).
- **1.0.0** (#53): the deprecated behaviours go (permissive mode, `SoapError`,
  `TYPES_INTERVENTION_EXTERIEURE`), every construction API is promoted, and the stable API
  freezes. Every known consumer ran on 0.3.0b7 without a deprecation warning before it
  (the horaires application in production, 2026-12-07). 1.0 deprecates three misleading enum
  member names (`CodeSanction.EN_HORAIRE`, `MotifAbandon.MEMOIRE`,
  `MotifAbandon.FORMATION_JEUNES`), aliases of their new names until 2.0.

---

## Testing rétrocompatibility

Stable API symbols are covered by regression tests in `tests/regression/`:

- `test_public_api_eprom.py` — all EPROM stable symbols
- `test_public_api_seps_read.py` — SEPS lecture stable symbols

These tests are mock-based (no network), run in CI on every push, and serve as the automated enforcement mechanism for this policy. If a refactoring breaks a regression test, either the refactoring is wrong, or the regression test captures outdated behavior and needs explicit review before being updated.

A construction symbol added in 1.x is covered by unit tests; its promotion adds it to the regression tests.

---

## What to do when you want to break something stable

1. **Double-check** it's actually on the stable list. If not, go ahead.
2. If it is, document the proposed change (rationale + migration path) in a GitHub issue or a design note.
3. Introduce the change via the deprecation process above.
4. Update `PUBLIC_API_SURFACE.md` if the symbol's classification changes.
5. Add a CHANGELOG entry.
