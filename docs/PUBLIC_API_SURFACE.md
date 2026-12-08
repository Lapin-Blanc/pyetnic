# Surface de l'API publique

> **Statut** : référence qui fait foi pour `BACKWARDS_COMPAT.md`
> **Dernière relecture** : 2026-12-08 pour 1.0.0, toutes les API en construction promues stables et les noms dépréciés retirés (#53) ; 2026-12-07, noms et signatures des API en construction avant leur promotion (#53) ; 2026-11-25 pour 0.3.0b3 (#50 à #53 ; fonctions d'écriture SEPS appelées en production) ; 2026-11-24 pour 0.3.0b1 (EPROM : #32 à #36 ; fonctions de lecture SEPS : #24) ; première classification au Sprint 0

Ce document énumère chaque symbole exporté par `pyetnic` et le classe soit **stable** (soumis aux règles de compatibilité), soit **en construction** (libre d'évoluer).

**Depuis 1.0.0, chaque symbole listé ici est stable** (#53). Jusqu'à 0.3, un symbole était stable dès qu'il servait en production dans les scripts de l'auteur ou chez un consommateur connu, en construction sinon ; 1.0 a promu toutes les API en construction, chacune exercée d'abord contre le service réel, et retiré les noms dépréciés (`permissive_errors`, `Config.RAISE_ON_ERROR`, `SoapError`, `TYPES_INTERVENTION_EXTERIEURE`). Un symbole ajouté dans une version 1.x peut entrer **en construction**, marqué comme tel ici, et change librement jusqu'à ce qu'une version mineure ultérieure le promeuve.

---

## `pyetnic.eprom` - espace de noms EPROM

### Stable - Fonctions

| Symbole | Notes |
|---|---|
| `lister_formations` | Utilisée dans des scripts de production |
| `lister_formations_organisables` | Utilisée dans des scripts de production |
| `lire_organisation` | Utilisée dans des scripts de production |
| `creer_organisation` | Utilisée dans des scripts de production |
| `modifier_organisation` | Utilisée dans des scripts de production |
| `supprimer_organisation` | Utilisée dans des scripts de production |
| `lire_document_1` | Utilisée dans des scripts de production |
| `modifier_document_1` | Utilisée dans des scripts de production |
| `approuver_document_1` | Utilisée dans des scripts de production. `population_liste` obligatoire depuis 0.3.0 (#34) : le serveur refusait tout appel sans elle (20104) |
| `lire_document_2` | Utilisée dans des scripts de production |
| `modifier_document_2` | Utilisée dans des scripts de production |
| `lire_document_3` | Utilisée dans des scripts de production |
| `modifier_document_3` | Utilisée dans des scripts de production |

### Stable - Dataclasses

| Symbole | Notes |
|---|---|
| `OrganisationId` | Construit par les appelants |
| `Organisation` | Rendu par `lire_organisation`, `creer_organisation`, `modifier_organisation`. A gagné `BESAeSI` (dernier champ) en 0.3.0, Organisation v8 |
| `OrganisationApercu` | Rendu par `lister_formations` |
| `Formation` | Rendu par `lister_formations` |
| `FormationsListeResult` | Rendu par `lister_formations*` |
| `StatutDocument` | Imbriqué dans `OrganisationApercu` |
| `Doc1PopulationLine` | Imbriqué dans `FormationDocument1` (lecture) |
| `Doc1PopulationList` | Imbriqué dans `FormationDocument1` (lecture) |
| `Doc1PopulationLineSave` | Construit par les appelants pour `modifier_document_1` |
| `Doc1PopulationListSave` | Construit par les appelants |
| `FormationDocument1` | Rendu par `lire_document_1`, `modifier_document_1`, `approuver_document_1` |
| `Doc2ActiviteEnseignementLine` | Modèle de lecture |
| `Doc2ActiviteEnseignementList` | Modèle de lecture |
| `Doc2ActiviteEnseignementDetail` | Modèle de lecture |
| `Doc2PeriodeExtLine` | Modèle de lecture |
| `Doc2PeriodeExtList` | Modèle de lecture |
| `Doc2InterventionExtLine` | Modèle de lecture |
| `Doc2InterventionExtList` | Modèle de lecture |
| `Doc2ActiviteEnseignementLineSave` | Construit par les appelants |
| `Doc2ActiviteEnseignementListSave` | Construit par les appelants |
| `Doc2PeriodeExtLineSave` | Construit par les appelants |
| `Doc2PeriodeExtListSave` | Construit par les appelants |
| `Doc2InterventionExtLineSave` | Construit par les appelants |
| `Doc2InterventionExtListSave` | Construit par les appelants |
| `FormationDocument2` | Rendu par `lire_document_2`, `modifier_document_2` |
| `Doc3EnseignantDetail` | Modèle de lecture |
| `Doc3EnseignantList` | Modèle de lecture |
| `Doc3ActiviteDetail` | Modèle de lecture |
| `Doc3ActiviteListe` | Modèle de lecture |
| `Doc3EnseignantDetailSave` | Construit par les appelants |
| `Doc3EnseignantListSave` | Construit par les appelants |
| `Doc3ActiviteDetailSave` | Construit par les appelants |
| `Doc3ActiviteListeSave` | Construit par les appelants |
| `FormationDocument3` | Rendu par `lire_document_3`, `modifier_document_3` |

### Stable - Aides d'écriture (#34, promu en 1.0)

| Symbole | Notes |
|---|---|
| `ajouter_attributions_document_3` | Lit le Doc 3, puis écrit les branches données avec leurs lignes actuelles suivies des nouvelles |
| `Doc1PopulationListSave.from_document` | Méthode de classe : la population d'un Doc 1 lu, pour `approuver_document_1` |

### Stable - Document 1D (droits d'inscription, #33, promu en 1.0)

| Symbole | Notes |
|---|---|
| `lire_document_1d`, `modifier_document_1d`, `approuver_document_1d` | Fonctions, nouvelles en 0.3.0 |
| `FormationDocument1D`, `Doc1DDroitInscriptionLine`, `Doc1DDroitInscriptionList` | Modèles de lecture |
| `Doc1DDroitInscriptionLineSave`, `Doc1DDroitInscriptionListSave` | Modèles d'écriture (`modifier_document_1d`) |
| `Doc1DDroitInscriptionLineAppr`, `Doc1DDroitInscriptionListAppr` | Modèles d'approbation ; `Doc1DDroitInscriptionListAppr.from_document` |

### Stable - Métadonnées de champ (chaque modèle EPROM, promu en 1.0 ; modèles SEPS depuis #63)

| Symbole | Notes |
|---|---|
| `dataclasses.fields(Model)[i].metadata` des 41 dataclasses ci-dessus, et des 30 de `pyetnic.seps` | `description` sur chaque champ, `deprecated: True`, `personal_data: True` et `sensitive_data: True` (depuis 1.1.0) là où ils s'appliquent (`docs/ARCHITECTURE.md`, « Métadonnées de champ »). Les quatre clés sont stables ; les textes suivent les specs et peuvent changer à toute version (`docs/BACKWARDS_COMPAT.md`, « Textes des messages ») |

### Stable - Nomenclatures (énumérations)

Toutes ont pour base `(str, Enum)` : un membre est égal à sa valeur brute (la chaîne).

| Symbole | Notes |
|---|---|
| `TypeInterventionExterieure` | Types d'intervention des organisations (14 codes, `G` ajouté en 0.3.0). Exporté par `pyetnic.eprom`. |
| `CodeAdmission` | Codes d'admission. Exporté par `pyetnic.eprom` et `pyetnic.seps`. |
| `CodeSanction` | Codes de sanction. Exporté par `pyetnic.eprom` et `pyetnic.seps`. `ECHEC` (`EH`) depuis 1.0 ; `EN_HORAIRE`, son ancien nom, est un alias déprécié qui avertit, retiré en 2.0. |
| `MotifAbandon` | Motifs d'abandon. Exporté par `pyetnic.eprom` et `pyetnic.seps`. `MISE_A_L_EMPLOI` (`MEM`) et `FORCE_MAJEURE` (`FMJ`) depuis 1.0 ; `MEMOIRE` et `FORMATION_JEUNES`, leurs anciens noms, sont des alias dépréciés qui avertissent, retirés en 2.0. |
| `DureeInoccupation` | Codes de durée d'inoccupation, nommés d'après la borne basse de leur tranche. Exporté par `pyetnic.eprom` et `pyetnic.seps`. `MOINS_DE_SIX_MOIS`, alias de `ZERO` (`C00`), depuis 1.0. |
| `SituationMenage` | Codes de situation du ménage. Exporté par `pyetnic.eprom` et `pyetnic.seps`. |
| `CodeStatut` | Statut de l'inscription (DE/AN). Exporté par `pyetnic.seps`. |
| `Indicateur` | Indicateur booléen (O/N). Exporté par `pyetnic.seps`. |
| `IndicateurX` | Indicateur ternaire (O/N/X). Exporté par `pyetnic.seps`. |
| `MotifExemption` | Motifs d'exemption du DI (C01-C07). Exporté par `pyetnic.seps`. |
| `MotifExemptionSpec` | Motifs d'exemption du DIS (C01-C13, hors CEE). Exporté par `pyetnic.seps`. |
| `TypeEnseignement` | Type d'enseignement (9 codes). Exporté par `pyetnic.seps`. |
| `TitreDelivre` | Titres délivrés (23 codes). Exporté par `pyetnic.seps`. |
| `Equivalence` | Équivalence d'un titre étranger (C01-C04). Exporté par `pyetnic.seps`. |
| `ValorisationAcquis` | Valorisation des acquis à l'admission. Exporté par `pyetnic.seps`. |
| `ValorisationAcquisSanction` | Valorisation des acquis à la sanction. Exporté par `pyetnic.seps`. |
| `StatutFinFormation` | Statut de fin de formation (C01-C06, FSE). Exporté par `pyetnic.seps`. |
| `CodeNiveau` | Code de niveau de l'UE (SI/SS/SC/SL). Exporté par `pyetnic.seps`. |
| `Sexe` | Sexe de l'étudiant (M/F/X), `SexeType`. Exporté par `pyetnic.seps` (#50). |
| `ModeEnregistrement` | Mode d'`enregistrer_etudiant` (NISS/DETAILS). Exporté par `pyetnic.seps` (#50). |

Toutes les énumérations SEPS des inscriptions sont vérifiées contre `inscription_v1.xsd` ;
`Sexe` contre `etudiantDetails_v1.xsd` et `ModeEnregistrement` contre le XSD des messages
d'EnregistrerEtudiant. Un membre peut être passé partout où son code est attendu : il est
envoyé sous sa valeur (jusqu'à 0.3.0b2, zeep écrivait `str(member)`, le nom du membre).

### Stable - Exceptions

| Symbole | Notes |
|---|---|
| `EtnicError` | Classe de base : l'attraper traite toute erreur de pyetnic |
| `EtnicTransportError` | Échecs au niveau du réseau ou de SOAP |
| `EtnicResponseError` | Nouvelle (#52) : une valeur de réponse qui ne correspond pas à son type dans le contrat (`values`, `response`, `request_id`) ; zeep l'aurait lue `None` |
| `EtnicBusinessError` | Refus du serveur (`success=False`) |
| `EtnicDocumentNotAccessibleError` | Document pas encore accessible dans le workflow (par exemple erreur 20102) |
| `EtnicNotFoundError` | Ressource introuvable (par exemple erreur 00009) |
| `EtnicValidationError` | Entrée refusée par la validation (la plupart des codes `20xxx`/`30xxx`, `4004`-`4012`, …) |
| `EtnicAlreadyApprovedError` | Document déjà approuvé : par l'administration (1530) ou, pour les Documents 1 et 1D, par l'école (1545) |
| `EtnicConcurrencyError` | Enregistrement modifié depuis la lecture (00011), ou approbation envoyée avec des valeurs qui diffèrent de celles enregistrées (20104) : relire et réessayer |

Depuis 1.0, toute fonction EPROM lève sur un refus : une fonction rend son modèle ou lève,
jamais `None` (leurs types de retour ont perdu leur `Optional`), et `supprimer_organisation`
rend `True`. Les `lister_formations*` rendent un `FormationsListeResult` dont `success` est
toujours vrai.

---

## `pyetnic.seps` - espace de noms SEPS

### Stable - Fonctions (lecture seule)

| Symbole | Notes |
|---|---|
| `lire_etudiant` | Utilisée, ou prévue, pour lire les fiches d'étudiants |
| `rechercher_etudiants` | Utilisée pour les recherches |
| `rechercher_inscriptions` | Promue de construction (#24) : utilisée en production par une application cliente. Rend `[]` sur 30102 / 30103 |

### Stable - Exceptions

| Symbole | Notes |
|---|---|
| `SepsEtnicError` | Classe de base, peut être attrapée par les appelants |
| `SepsAuthError` | Sous-classe, peut être attrapée |
| `NissMutationError` | Sous-classe avec les attributs `ancien_niss`/`nouveau_niss`, peut être attrapée et inspectée |
| `TropDeResultatsError` | Sous-classe, peut être attrapée |

`SepsEtnicError` hérite d'`EtnicBusinessError` (#20) : `except EtnicBusinessError` attrape
aussi les refus SEPS. Toute opération SEPS lève sur `success=false`, que le code arrive en
erreur ou en avertissement.

### Stable - Exceptions (#20, promu en 1.0)

| Symbole | Notes |
|---|---|
| `SepsValidationError` | Codes BAD_REQUEST ; c'est aussi une `EtnicValidationError` |
| `SepsNotFoundError` | Codes NOT_FOUND des écritures ; c'est aussi une `EtnicNotFoundError` |
| `SepsUEInconnueError` | 30100, 30101 |
| `SepsEtudiantInconnuError` | 30011, 30120 |
| `SepsConflictError` | Codes CONFLICT |
| `SepsInscriptionExisteError` | 30200 |
| `SepsEtudiantExisteError` | 30201, `cf_num` |
| `SepsDoublonsError` | 30202-30204, `cf_nums`, `niss` |
| `SepsAucuneModificationError` | 30443 |

### Stable - Dataclasses (lecture seule)

| Symbole | Notes |
|---|---|
| `Etudiant` | Rendu par `lire_etudiant`, `rechercher_etudiants` |
| `EtudiantDetails` | Imbriqué dans `Etudiant` |
| `SepsAdresse` | Imbriqué |
| `SepsLocalite` | Imbriqué |
| `SepsNaissance` | Imbriqué |
| `SepsDeces` | Imbriqué |
| `Inscription` | Rendu par `rechercher_inscriptions` ; promu avec elle (#24) |
| `SepsUE` | Imbriqué dans `Inscription` |
| `SepsLieuCours` | Imbriqué |
| `SepsSpecificite` | Imbriqué |
| `SepsDroitInscription` | Imbriqué |
| `SepsExempteDroitInscription` | Imbriqué |
| `SepsDroitInscriptionSpecifique` | Imbriqué |
| `SepsExempteDroitInscriptionSpec` | Imbriqué |
| `SepsAdmission` | Imbriqué |
| `SepsSanction` | Imbriqué |

Ajouter des champs facultatifs à ces modèles de lecture (comme le font les contrats SEPS de production) est un changement rétrocompatible.

### Stable - Fonctions (écriture, promu en 1.0)

Chacune a été appelée contre le service de production avant sa promotion (#53) ; aucun consommateur ne les appelle encore depuis le code de son dépôt.

| Symbole | Notes |
|---|---|
| `enregistrer_etudiant` | Appelée en production (2026-11-24, mode NISS, une création). `etudiant_details` obligatoire depuis #53 (30042 sans lui) |
| `modifier_etudiant` | Appelée en production (2026-11-25). `etudiant_details` obligatoire depuis #53 |
| `enregistrer_inscription` | Appelée en production (2026-11-10, 2026-11-25 : deux créations). `inscription_input_data` obligatoire depuis #53 |
| `modifier_inscription` | Appelée en production (2026-11-25). `inscription_input_data` obligatoire depuis #53 |
| `mettre_a_jour_etudiant`, `mettre_a_jour_inscription` | Lisent, fusionnent les changements donnés, écrivent la fiche complète (#47) ; `EtudiantDetailsSave.from_details`, `InscriptionInputDataSave.from_inscription`, `SepsSpecificiteSave.from_specificite` |

### Stable - Notifications (#23, promu en 1.0)

| Symbole | Notes |
|---|---|
| `lire_notifications` | `lireNotifications` ; X509 comme les autres services SEPS |
| `SepsNotification` | `id`, `cfNum`, `date`, `code`, `description` (absente pour le code 08) |
| `CodeNotification` | 02, 04, 05, 06, 07, 08 (manuel 2.3 ; le contrat ne déclare que deux chiffres) |

### Stable - Dataclasses (écriture, promu en 1.0)

| Symbole | Notes |
|---|---|
| `EtudiantDetailsSave` | Entrée d'`enregistrer_etudiant` / `modifier_etudiant` |
| `SepsAdresseSave` | Imbriqué dans `EtudiantDetailsSave` |
| `SepsNaissanceSave` | Imbriqué dans `EtudiantDetailsSave` |
| `InscriptionInputDataSave` | Entrée d'`enregistrer_inscription` / `modifier_inscription` |
| `InscriptionInputSave` | Imbriqué dans `InscriptionInputDataSave` |
| `SepsUESave` | Imbriqué dans `InscriptionInputSave` |
| `SepsSpecificiteSave` | Imbriqué dans `InscriptionInputSave` |

### Stable - Dataclasses (résultats d'écriture, #21, promu en 1.0)

Les quatre fonctions d'écriture SEPS rendent ces modèles. Un refus lève plutôt une `SepsEtnicError` : un résultat est toujours un succès.

| Symbole | Notes |
|---|---|
| `SepsMessage` | Un message de la réponse : `niveau` (`error` / `warning` / `info`), `code`, `description` |
| `SepsEcritureResult` | Base : `code`, `messages`, `avertissements`, `a_le_code()` |
| `EnregistrerEtudiantResult` | `etudiant`, `bis_cree`, `cree` (201), `fusionne` (200) |
| `ModifierEtudiantResult` | `etudiant` |
| `InscriptionResult` | `inscription`, `plus_de_4_ue` (30051) ; rendu par `enregistrer_inscription` et `modifier_inscription` |

### Stable - Dataclasses (lecture des inscriptions, #22, promu en 1.0)

| Symbole | Notes |
|---|---|
| `SepsAudit` | `Inscription.audit` : date et utilisateur de création et de modification, conservés par le serveur. Lu en production (2026-11-24) |

---

## `pyetnic.config` - Configuration

### Stable

| Symbole | Notes |
|---|---|
| `Config` | La classe elle-même |
| `Config.ENV` | Attribut |
| `Config.USERNAME` | Attribut (dynamique, dépend d'`ENV`) |
| `Config.PASSWORD` | Attribut (dynamique) |
| `Config.ANNEE_SCOLAIRE` | Attribut |
| `Config.ETAB_ID` | Attribut (changement de type permis : `str` → `int` est un élargissement acceptable, selon Sprint 2 Q4) |
| `Config.IMPL_ID` | Attribut (idem) |
| `Config.SEPS_PFX_PATH` | Attribut |
| `Config.SEPS_PFX_PASSWORD` | Attribut |
| `Config.load_from_dotenv()` | Méthode |
| `Config.validate()` | Méthode |
| `Config.get_verify_ssl()` | Méthode (toujours vrai depuis 0.3.0) |
| `Config.POOL_MAXSIZE` | Attribut, nouveau dans #64, promu en 1.0 : nombre de connexions que garde le pool HTTP de chaque service (non défini : les 10 de requests) ; fait partie de la clé du cache des clients. Variable d'environnement `PYETNIC_POOL_MAXSIZE` |

### Stable - Variables d'environnement

| Variable | Rôle |
|---|---|
| `ENV` | `dev` ou `prod` |
| `DEV_USERNAME`, `DEV_PASSWORD` | Identifiants de dev |
| `PROD_USERNAME`, `PROD_PASSWORD` | Identifiants de prod |
| `DEFAULT_SCHOOLYEAR` | Année scolaire par défaut |
| `DEFAULT_ETABID` | etabId par défaut |
| `DEFAULT_IMPLID` | implId par défaut |
| `SEPS_PFX_PATH` | Chemin du certificat PFX |
| `SEPS_PFX_PASSWORD` | Mot de passe du PFX |
| `PYETNIC_POOL_MAXSIZE` | `Config.POOL_MAXSIZE` (#64) |

Un changement d'`ENV`, `USERNAME`, `PASSWORD`, `SEPS_PFX_PATH`, `SEPS_PFX_PASSWORD` ou
`POOL_MAXSIZE` prend effet à l'appel suivant : les services reconstruisent leur client SOAP
(`reset_clients` plus bas).

---

## `pyetnic` - Racine du paquet

### Stable

| Symbole | Notes |
|---|---|
| `pyetnic.eprom` | Espace de noms |
| `pyetnic.seps` | Espace de noms |
| `pyetnic.Config` | Réexporté |
| `pyetnic.__version__` | Chaîne de version |
| `reset_clients` | Fonction, nouvelle pour 1.0 (#53) : oublie les clients SOAP construits, reconstruits à l'appel suivant. Un mot de passe ou un environnement changé ne demande aucune réinitialisation (ils font partie de la clé du cache) ; pour les tests, ou un certificat SEPS renouvelé au même chemin |
| `strict_errors` | Gestionnaire de contexte, aussi dans `pyetnic.eprom` : sans effet depuis 1.0, tout refus lève ; gardé pour le code écrit sous 0.3 |
| Exceptions | `EtnicError` et ses sous-classes EPROM, réexportées (voir `pyetnic.eprom`) |

### Stable - Modules de définition

Les classes listées ci-dessus peuvent aussi s'importer depuis le module qui les définit :
`pyetnic.exceptions` (les classes `Etnic*Error`) et `pyetnic.nomenclatures` (les énumérations).
Les fonctions de `pyetnic.exceptions` (`signal_business_error`, `extract_error_info`,
`map_etnic_error_code_to_class`) sont internes.

---

## Explicitement hors API (interne)

Les éléments suivants sont des détails internes d'implémentation. Importer directement depuis ces modules **n'est pas pris en charge** et peut casser à tout moment :

- `pyetnic.soap_client` - gestionnaire interne des clients SOAP
- `pyetnic.services.*` - classes de service internes (`OrganisationService`, `Document1Service`, etc.)
- `pyetnic.services.models` - pour les modèles, importer depuis `pyetnic.eprom` ou `pyetnic.seps`
- `pyetnic.error_mode` - importer `strict_errors` depuis `pyetnic` ou `pyetnic.eprom`
- `pyetnic.log_config` - aides de journalisation des exemples et de la CLI
- `pyetnic.cli` - point d'entrée interne de la CLI

Si un utilisateur a besoin de quelque chose dans ces modules, la bonne démarche est d'ouvrir une issue pour que ce soit exporté proprement par l'espace de noms stable.

---

## Relecture

Ce document est relu avant chaque publication. Un symbole ajouté, promu stable ou déprécié y est consigné dans la même pull request, avec son entrée au CHANGELOG.
