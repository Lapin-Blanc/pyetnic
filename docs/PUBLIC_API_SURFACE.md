# Public API Surface

> **Status**: Authoritative reference for `BACKWARDS_COMPAT.md`
> **Last reviewed**: 2026-12-08 for 1.0.0, every construction API promoted to stable and the deprecated names removed (#53); 2026-12-07, names and signatures of the construction APIs before their promotion (#53); 2026-11-25 for 0.3.0b3 (#50 to #53; SEPS writers called in production); 2026-11-24 for 0.3.0b1 (EPROM: #32 to #36; SEPS read functions: #24); first classification at Sprint 0

This document enumerates every symbol exported from `pyetnic` and classifies it as either **stable** (subject to the backwards compatibility rules) or **construction** (free to evolve).

**Since 1.0.0 every symbol listed here is stable** (#53). Up to 0.3, a symbol was stable once used in production by the author's scripts or a known consumer, construction otherwise; 1.0 promoted every construction API, each exercised against the live service first, and removed the deprecated names (`permissive_errors`, `Config.RAISE_ON_ERROR`, `SoapError`, `TYPES_INTERVENTION_EXTERIEURE`). A symbol added in a 1.x release may enter as **construction**, marked so here, and changes freely until a later minor release promotes it.

---

## `pyetnic.eprom` — EPROM namespace

### Stable — Functions

| Symbol | Notes |
|---|---|
| `lister_formations` | Used in production scripts |
| `lister_formations_organisables` | Used in production scripts |
| `lire_organisation` | Used in production scripts |
| `creer_organisation` | Used in production scripts |
| `modifier_organisation` | Used in production scripts |
| `supprimer_organisation` | Used in production scripts |
| `lire_document_1` | Used in production scripts |
| `modifier_document_1` | Used in production scripts |
| `approuver_document_1` | Used in production scripts. `population_liste` required since 0.3.0 (#34): the server refused every call without it (20104) |
| `lire_document_2` | Used in production scripts |
| `modifier_document_2` | Used in production scripts |
| `lire_document_3` | Used in production scripts |
| `modifier_document_3` | Used in production scripts |

### Stable — Dataclasses

| Symbol | Notes |
|---|---|
| `OrganisationId` | Constructed by callers |
| `Organisation` | Returned by `lire_organisation`, `creer_organisation`, `modifier_organisation`. Gained `BESAeSI` (last field) in 0.3.0, Organisation v8 |
| `OrganisationApercu` | Returned by `lister_formations` |
| `Formation` | Returned by `lister_formations` |
| `FormationsListeResult` | Returned by `lister_formations*` |
| `StatutDocument` | Nested in `OrganisationApercu` |
| `Doc1PopulationLine` | Nested in `FormationDocument1` (read) |
| `Doc1PopulationList` | Nested in `FormationDocument1` (read) |
| `Doc1PopulationLineSave` | Constructed by callers for `modifier_document_1` |
| `Doc1PopulationListSave` | Constructed by callers |
| `FormationDocument1` | Returned by `lire_document_1`, `modifier_document_1`, `approuver_document_1` |
| `Doc2ActiviteEnseignementLine` | Read model |
| `Doc2ActiviteEnseignementList` | Read model |
| `Doc2ActiviteEnseignementDetail` | Read model |
| `Doc2PeriodeExtLine` | Read model |
| `Doc2PeriodeExtList` | Read model |
| `Doc2InterventionExtLine` | Read model |
| `Doc2InterventionExtList` | Read model |
| `Doc2ActiviteEnseignementLineSave` | Constructed by callers |
| `Doc2ActiviteEnseignementListSave` | Constructed by callers |
| `Doc2PeriodeExtLineSave` | Constructed by callers |
| `Doc2PeriodeExtListSave` | Constructed by callers |
| `Doc2InterventionExtLineSave` | Constructed by callers |
| `Doc2InterventionExtListSave` | Constructed by callers |
| `FormationDocument2` | Returned by `lire_document_2`, `modifier_document_2` |
| `Doc3EnseignantDetail` | Read model |
| `Doc3EnseignantList` | Read model |
| `Doc3ActiviteDetail` | Read model |
| `Doc3ActiviteListe` | Read model |
| `Doc3EnseignantDetailSave` | Constructed by callers |
| `Doc3EnseignantListSave` | Constructed by callers |
| `Doc3ActiviteDetailSave` | Constructed by callers |
| `Doc3ActiviteListeSave` | Constructed by callers |
| `FormationDocument3` | Returned by `lire_document_3`, `modifier_document_3` |

### Stable - Writer helpers (#34, promoted in 1.0)

| Symbol | Notes |
|---|---|
| `ajouter_attributions_document_3` | Reads Doc 3, then writes the branches given with their current lines plus the new ones |
| `Doc1PopulationListSave.from_document` | Classmethod: the population of a Doc 1 read, for `approuver_document_1` |

### Stable - Document 1D (droits d'inscription, #33, promoted in 1.0)

| Symbol | Notes |
|---|---|
| `lire_document_1d`, `modifier_document_1d`, `approuver_document_1d` | Functions, new in 0.3.0 |
| `FormationDocument1D`, `Doc1DDroitInscriptionLine`, `Doc1DDroitInscriptionList` | Read models |
| `Doc1DDroitInscriptionLineSave`, `Doc1DDroitInscriptionListSave` | Write models (`modifier_document_1d`) |
| `Doc1DDroitInscriptionLineAppr`, `Doc1DDroitInscriptionListAppr` | Approval models; `Doc1DDroitInscriptionListAppr.from_document` |

### Stable - Field metadata (every EPROM model, promoted in 1.0; SEPS models since #63)

| Symbol | Notes |
|---|---|
| `dataclasses.fields(Model)[i].metadata` of the 41 dataclasses above, and of the 30 of `pyetnic.seps` | `description` on every field, `deprecated: True` and `personal_data: True` where they apply (`docs/ARCHITECTURE.md`, "Field metadata"). The three keys are stable; the texts follow the specs and may change at any version (`docs/BACKWARDS_COMPAT.md`, "Message texts") |

### Stable — Nomenclatures (Enums)

All use `(str, Enum)` base — members compare equal to their raw string value.

| Symbol | Notes |
|---|---|
| `TypeInterventionExterieure` | Intervention types for organisations (14 codes, `G` added in 0.3.0). Exported from `pyetnic.eprom`. |
| `CodeAdmission` | Admission codes. Exported from `pyetnic.eprom` and `pyetnic.seps`. |
| `CodeSanction` | Sanction codes. Exported from `pyetnic.eprom` and `pyetnic.seps`. `ECHEC` (`EH`) since 1.0; `EN_HORAIRE`, its former name, is a deprecated alias that warns, removed in 2.0. |
| `MotifAbandon` | Abandon reasons. Exported from `pyetnic.eprom` and `pyetnic.seps`. `MISE_A_L_EMPLOI` (`MEM`) and `FORCE_MAJEURE` (`FMJ`) since 1.0; `MEMOIRE` and `FORMATION_JEUNES`, their former names, are deprecated aliases that warn, removed in 2.0. |
| `DureeInoccupation` | Inoccupation duration codes, named by the lower bound of their range. Exported from `pyetnic.eprom` and `pyetnic.seps`. `MOINS_DE_SIX_MOIS`, alias of `ZERO` (`C00`), since 1.0. |
| `SituationMenage` | Household situation codes. Exported from `pyetnic.eprom` and `pyetnic.seps`. |
| `CodeStatut` | Inscription status (DE/AN). Exported from `pyetnic.seps`. |
| `Indicateur` | Boolean indicator (O/N). Exported from `pyetnic.seps`. |
| `IndicateurX` | Ternary indicator (O/N/X). Exported from `pyetnic.seps`. |
| `MotifExemption` | DI exemption reasons (C01-C07). Exported from `pyetnic.seps`. |
| `MotifExemptionSpec` | DIS exemption reasons (C01-C13, non-EEC). Exported from `pyetnic.seps`. |
| `TypeEnseignement` | Education type (9 codes). Exported from `pyetnic.seps`. |
| `TitreDelivre` | Delivered titles (23 codes). Exported from `pyetnic.seps`. |
| `Equivalence` | Foreign-title equivalence (C01-C04). Exported from `pyetnic.seps`. |
| `ValorisationAcquis` | Prior-learning valorisation at admission. Exported from `pyetnic.seps`. |
| `ValorisationAcquisSanction` | Prior-learning valorisation at sanction. Exported from `pyetnic.seps`. |
| `StatutFinFormation` | End-of-training status (C01-C06, FSE). Exported from `pyetnic.seps`. |
| `CodeNiveau` | UE level code (SI/SS/SC/SL). Exported from `pyetnic.seps`. |
| `Sexe` | Student sex (M/F/X), `SexeType`. Exported from `pyetnic.seps` (#50). |
| `ModeEnregistrement` | `enregistrer_etudiant` mode (NISS/DETAILS). Exported from `pyetnic.seps` (#50). |

All SEPS inscription enums are pinned against `inscription_v1.xsd`; `Sexe` against
`etudiantDetails_v1.xsd` and `ModeEnregistrement` against the EnregistrerEtudiant messages
XSD. A member may be passed wherever its code is expected: it goes on the wire as its value
(up to 0.3.0b2, zeep wrote `str(member)`, the member's name).

### Stable — Exceptions

| Symbol | Notes |
|---|---|
| `EtnicError` | Base class, catch to handle any pyetnic error |
| `EtnicTransportError` | Network/SOAP-level failures |
| `EtnicResponseError` | New (#52): a response value that does not match its type in the contract (`values`, `response`, `request_id`); zeep would have read it `None` |
| `EtnicBusinessError` | Server-side refusals (`success=False`) |
| `EtnicDocumentNotAccessibleError` | Document not yet reachable in the workflow (e.g. error 20102) |
| `EtnicNotFoundError` | Resource not found (e.g. error 00009) |
| `EtnicValidationError` | Input rejected by validation (most `20xxx`/`30xxx` codes, `4004`-`4012`, …) |
| `EtnicAlreadyApprovedError` | Document already approved: by the administration (1530) or, for Documents 1 and 1D, by the school (1545) |
| `EtnicConcurrencyError` | Record modified since read (00011), or an approval sent with values that differ from the stored ones (20104): re-read and retry |

Every EPROM function raises on a refusal since 1.0: a function returns its model or raises, never
`None` (their return types lost their `Optional`), and `supprimer_organisation` returns `True`.
`lister_formations*` return a `FormationsListeResult` whose `success` is always true.

---

## `pyetnic.seps` — SEPS namespace

### Stable — Functions (read only)

| Symbol | Notes |
|---|---|
| `lire_etudiant` | Used or planned for use in reading student records |
| `rechercher_etudiants` | Used for searches |
| `rechercher_inscriptions` | Promoted from construction (#24): used in production by a consuming application. Returns `[]` on 30102 / 30103 |

### Stable — Exceptions

| Symbol | Notes |
|---|---|
| `SepsEtnicError` | Base class, may be caught by callers |
| `SepsAuthError` | Subclass, may be caught |
| `NissMutationError` | Subclass with `ancien_niss`/`nouveau_niss` attrs, may be caught and inspected |
| `TropDeResultatsError` | Subclass, may be caught |

`SepsEtnicError` derives from `EtnicBusinessError` (#20): `except EtnicBusinessError` catches SEPS
refusals too. Every SEPS operation raises on `success=false`, whether the code comes as an error or
as a warning.

### Stable - Exceptions (#20, promoted in 1.0)

| Symbol | Notes |
|---|---|
| `SepsValidationError` | BAD_REQUEST codes; also an `EtnicValidationError` |
| `SepsNotFoundError` | NOT_FOUND codes on writes; also an `EtnicNotFoundError` |
| `SepsUEInconnueError` | 30100, 30101 |
| `SepsEtudiantInconnuError` | 30011, 30120 |
| `SepsConflictError` | CONFLICT codes |
| `SepsInscriptionExisteError` | 30200 |
| `SepsEtudiantExisteError` | 30201, `cf_num` |
| `SepsDoublonsError` | 30202-30204, `cf_nums`, `niss` |
| `SepsAucuneModificationError` | 30443 |

### Stable — Dataclasses (read only)

| Symbol | Notes |
|---|---|
| `Etudiant` | Returned by `lire_etudiant`, `rechercher_etudiants` |
| `EtudiantDetails` | Nested in `Etudiant` |
| `SepsAdresse` | Nested |
| `SepsLocalite` | Nested |
| `SepsNaissance` | Nested |
| `SepsDeces` | Nested |
| `Inscription` | Returned by `rechercher_inscriptions`; promoted with it (#24) |
| `SepsUE` | Nested in `Inscription` |
| `SepsLieuCours` | Nested |
| `SepsSpecificite` | Nested |
| `SepsDroitInscription` | Nested |
| `SepsExempteDroitInscription` | Nested |
| `SepsDroitInscriptionSpecifique` | Nested |
| `SepsExempteDroitInscriptionSpec` | Nested |
| `SepsAdmission` | Nested |
| `SepsSanction` | Nested |

Adding optional fields to these read models (as the live SEPS contracts do) is a backwards-compatible change.

### Stable - Functions (write, promoted in 1.0)

Each was called against the production service before its promotion (#53); no consumer calls them from its committed code yet.

| Symbol | Notes |
|---|---|
| `enregistrer_etudiant` | Called in production (2026-11-24, NISS mode, a creation). `etudiant_details` required since #53 (30042 without it) |
| `modifier_etudiant` | Called in production (2026-11-25). `etudiant_details` required since #53 |
| `enregistrer_inscription` | Called in production (2026-11-10, 2026-11-25: two creations). `inscription_input_data` required since #53 |
| `modifier_inscription` | Called in production (2026-11-25). `inscription_input_data` required since #53 |
| `mettre_a_jour_etudiant`, `mettre_a_jour_inscription` | Read, merge the changes given, write the complete record (#47); `EtudiantDetailsSave.from_details`, `InscriptionInputDataSave.from_inscription`, `SepsSpecificiteSave.from_specificite` |

### Stable - Notifications (#23, promoted in 1.0)

| Symbol | Notes |
|---|---|
| `lire_notifications` | `lireNotifications`; X509 like the other SEPS services |
| `SepsNotification` | `id`, `cfNum`, `date`, `code`, `description` (absent for code 08) |
| `CodeNotification` | 02, 04, 05, 06, 07, 08 (manual 2.3; the contract only declares two digits) |

### Stable - Dataclasses (write, promoted in 1.0)

| Symbol | Notes |
|---|---|
| `EtudiantDetailsSave` | Input to `enregistrer_etudiant` / `modifier_etudiant` |
| `SepsAdresseSave` | Nested in `EtudiantDetailsSave` |
| `SepsNaissanceSave` | Nested in `EtudiantDetailsSave` |
| `InscriptionInputDataSave` | Input to `enregistrer_inscription` / `modifier_inscription` |
| `InscriptionInputSave` | Nested in `InscriptionInputDataSave` |
| `SepsUESave` | Nested in `InscriptionInputSave` |
| `SepsSpecificiteSave` | Nested in `InscriptionInputSave` |

### Stable - Dataclasses (write results, #21, promoted in 1.0)

The four SEPS writers return these. A refusal raises a `SepsEtnicError` instead: a result is always a success.

| Symbol | Notes |
|---|---|
| `SepsMessage` | One message of the answer: `niveau` (`error` / `warning` / `info`), `code`, `description` |
| `SepsEcritureResult` | Base: `code`, `messages`, `avertissements`, `a_le_code()` |
| `EnregistrerEtudiantResult` | `etudiant`, `bis_cree`, `cree` (201), `fusionne` (200) |
| `ModifierEtudiantResult` | `etudiant` |
| `InscriptionResult` | `inscription`, `plus_de_4_ue` (30051); returned by `enregistrer_inscription` and `modifier_inscription` |

### Stable - Dataclasses (inscription read, #22, promoted in 1.0)

| Symbol | Notes |
|---|---|
| `SepsAudit` | `Inscription.audit`: creation and modification date and user kept by the server. Read in production (2026-11-24) |

---

## `pyetnic.config` — Configuration

### Stable

| Symbol | Notes |
|---|---|
| `Config` | The class itself |
| `Config.ENV` | Attribute |
| `Config.USERNAME` | Attribute (dynamic, depends on ENV) |
| `Config.PASSWORD` | Attribute (dynamic) |
| `Config.ANNEE_SCOLAIRE` | Attribute |
| `Config.ETAB_ID` | Attribute (type change allowed: `str` → `int` is a widening acceptable change per Sprint 2 Q4) |
| `Config.IMPL_ID` | Attribute (same) |
| `Config.SEPS_PFX_PATH` | Attribute |
| `Config.SEPS_PFX_PASSWORD` | Attribute |
| `Config.load_from_dotenv()` | Method |
| `Config.validate()` | Method |
| `Config.get_verify_ssl()` | Method (always true since 0.3.0) |
| `Config.POOL_MAXSIZE` | Attribute, new in #64, promoted in 1.0: connections each service's HTTP pool keeps (unset: requests' 10); part of the client cache key. Environment variable `PYETNIC_POOL_MAXSIZE` |

### Stable — Environment variables

| Variable | Purpose |
|---|---|
| `ENV` | `dev` or `prod` |
| `DEV_USERNAME`, `DEV_PASSWORD` | Dev credentials |
| `PROD_USERNAME`, `PROD_PASSWORD` | Prod credentials |
| `DEFAULT_SCHOOLYEAR` | Default school year |
| `DEFAULT_ETABID` | Default etabId |
| `DEFAULT_IMPLID` | Default implId |
| `SEPS_PFX_PATH` | PFX certificate path |
| `SEPS_PFX_PASSWORD` | PFX password |
| `PYETNIC_POOL_MAXSIZE` | `Config.POOL_MAXSIZE` (#64) |

A change of `ENV`, `USERNAME`, `PASSWORD`, `SEPS_PFX_PATH`, `SEPS_PFX_PASSWORD` or `POOL_MAXSIZE`
takes effect on the next call: the services rebuild their SOAP client (`reset_clients` below).

---

## `pyetnic` — Top-level

### Stable

| Symbol | Notes |
|---|---|
| `pyetnic.eprom` | Namespace |
| `pyetnic.seps` | Namespace |
| `pyetnic.Config` | Re-exported |
| `pyetnic.__version__` | Version string |
| `reset_clients` | Function, new for 1.0 (#53): drops the built SOAP clients, rebuilt on the next call. A changed password or environment needs no reset (part of the cache key); for tests, or a SEPS certificate renewed at the same path |
| `strict_errors` | Context manager, also in `pyetnic.eprom`: no effect since 1.0, every refusal raises; kept for the code written under 0.3 |
| Exceptions | `EtnicError` and its EPROM subclasses, re-exported (see `pyetnic.eprom`) |

### Stable - Modules of definition

The classes listed above may also be imported from the module that defines them:
`pyetnic.exceptions` (the `Etnic*Error` classes) and `pyetnic.nomenclatures` (the enums).
The functions of `pyetnic.exceptions` (`signal_business_error`, `extract_error_info`,
`map_etnic_error_code_to_class`) are internal.

---

## Explicitly NOT stable (internal)

The following are internal implementation details. Direct imports from these modules are **not supported** and may break at any time:

- `pyetnic.soap_client` — internal SOAP client manager
- `pyetnic.services.*` — internal service classes (`OrganisationService`, `Document1Service`, etc.)
- `pyetnic.services.models` — if you need models, import from `pyetnic.eprom` or `pyetnic.seps`
- `pyetnic.error_mode` — import `strict_errors` from `pyetnic` or `pyetnic.eprom`
- `pyetnic.log_config` — logging helpers of the examples and the CLI
- `pyetnic.cli` — internal CLI entry point

If a user needs something from these modules, the correct action is to open an issue and have it properly exported through the stable namespace.

---

## Review cadence

This document is reviewed before every release. A symbol added, promoted to stable or deprecated is recorded here in the same pull request, with its CHANGELOG entry.
