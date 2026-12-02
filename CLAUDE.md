# pyetnic - Claude Code Instructions

## Overview

Python client for the ETNIC SOAP web services of the Belgian adult education
("Enseignement pour adultes", formerly "promotion sociale"). Typed access to EPROM
(formations, organisations, documents 1/2/3) and SEPS (student registry) services.

## Scope

pyetnic implements and documents **the ETNIC SOAP contracts, nothing else**. Regulatory
material (circulars, allocation and staffing computations, staff codes), derived
computations and school-specific reports belong to the consuming applications: see
"Scope Boundary" in `docs/ARCHITECTURE.md`. Do not add them back, in code or in docs.

## Tech Stack

- Python 3.10+ (CI matrix 3.10-3.13)
- `zeep` - SOAP client
- `requests` - HTTP transport
- `python-dotenv` - config loading
- `cryptography` + `xmlsec` (extra `[seps]`) - X509 signing for SEPS
- `openpyxl` (extra `[excel]`) - only for the Excel examples

## Project Structure

```
pyetnic/
├── eprom/               # Public namespace for EPROM services
├── seps/                # Public namespace for SEPS services
├── services/            # Service implementations (internal)
├── resources/           # Embedded WSDL and XSD files, one folder per service
├── config.py            # Lazy Config with metaclass
├── soap_client.py       # SoapClientManager (zeep + WSSE)
└── cli.py               # `pyetnic init-config` command
```

## Development Commands

- Install dev: `pip install -e ".[seps]"`
- Run tests (mock only): `pytest tests/regression/ tests/unit/`
- Run tests (integration, needs `.env`): `pytest tests/integration/`
- Build and check: `python -m build` then `python -m twine check dist/*`
- Contract watch: `python tools/refresh_contracts.py --check` (without `--check`: refresh `pyetnic/resources`)

## Key Documentation

Start with `docs/SOURCES.md`, the map of what answers which question.

- **`docs/SPEC.md`** - business rules and ETNIC contracts as implemented (workflow, `implId` rule, error codes)
- **`docs/ARCHITECTURE.md`** - layering, scope boundary, key decisions, known limitations
- **`docs/PUBLIC_API_SURFACE.md`** - stable vs construction symbols
- **`docs/BACKWARDS_COMPAT.md`** - backwards compatibility policy
- **`specs/`** - exhaustive per-service reference, built from the WSDL/XSD and the ETNIC manuals in `documentation/`
- **GitHub issues** - the backlog

Audit ids (`D2`, `Q4`, `H9`...) and sprint numbers in comments resolve in tag
`refactoring-records`: see "History" in `docs/SOURCES.md`.

## Production

`ENV=prod` reaches the real data of a school. Exploratory tests run on TQ (`ENV=dev`)
first: create, read, then delete an organisation there to settle a wire value. Ask before
any write against production, and record what a production test teaches in the matching
`specs/` file.

## Release

1. Bump `__version__` in `pyetnic/__init__.py`: `pyproject.toml` reads it (`dynamic`), and the
   publish workflow checks that the tag matches it.
2. Move the `[Unreleased]` entries of `CHANGELOG.md` under the new version.
3. Build and `twine check`, then push an annotated tag `vX.Y.Z` (or `vX.Y.ZbN`).
4. `.github/workflows/publish-pypi.yml` publishes through PyPI Trusted Publishing (OIDC):
   no API token is involved. Pre-releases need `pip install --pre`.

## Conventions de code

- Langue : celle du CLAUDE.md global, français partout sauf les identifiants. Restent tels
  qu'ils sont nommés : les noms de champs, de types et d'opérations ETNIC (`numAdmFormation`,
  `LireDocument2`…), les valeurs ETNIC (« Encodé école », codes d'erreur) et l'API publique
  déjà publiée (`lire_document_2`, `OrganisationId`…).
- Les descriptions de champs (métadonnée `description`) sont en français depuis #66, avec le
  vocabulaire de l'école : Doc A, Documents 1, 1D, 2 et 3, statut, approbation par
  l'administration (la vérification). README et `specs/` sont en français.
- Les messages propres aux exceptions sont en français depuis #66, sauf les `AttributeError`
  des `__getattr__` de module, calqués sur ceux de Python. Leur texte n'est pas contractuel
  (`docs/BACKWARDS_COMPAT.md`, « Message texts ») : un appelant teste le type et les attributs.
- Transition : les docstrings, les commentaires, les messages de log et d'avertissement,
  `docs/` et ce fichier sont encore en anglais ; ils seront traduits en un commit dédié, pas
  fichier par fichier.
- Commits : Conventional Commits, description en français.
- Type hints obligatoires sur toutes les fonctions publiques.
- Dataclasses pour les modèles de données (pas Pydantic, pour l'instant).
- Pas de `except Exception` dans le code de la bibliothèque.
- Loggers nommés, jamais `basicConfig` dans le code de la bibliothèque.
- Pas de f-string dans `logger.debug()` : formatage `%s`.
- `serialize_object` reste un import au niveau du module dans `soap_client.py` : les tests le
  patchent là.
- Les petites corrections peuvent aller directement sur `main` ; tout ce qui est structurel
  passe par une branche et une pull request, fusionnée par commit de fusion (pas de squash).
