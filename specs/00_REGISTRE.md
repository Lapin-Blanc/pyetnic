# Registre des types XSD partagés — Services ETNIC EPROM + SEPS

> Ce fichier centralise tous les types XSD réutilisés par plusieurs services ETNIC.
> Il est enrichi à chaque session d'analyse d'un nouveau service.
> Dernière mise à jour : 2026-11-24 (#36 : sections 1 à 6, famille EPROM, relues sur les contrats en direct, les derniers manuels du catalogue et les essais sur TQ ; #24 : section 7, **famille SEPS**, refondue sur les manuels de juin 2026, les contrats de production et les observations de production)
>
> **Deux familles distinctes** : **EPROM** (sections 1-6, organisation des formations) et **SEPS**
> (section 7, étudiants & inscriptions — Enseignement pour Adultes). Patterns techniques différents
> (auth, namespaces, bloc retour). Voir section 7 pour SEPS.

---

## 1. Types simples

### AnneeScolaireST
- **Fichier XSD** : `AnneeScolaire_v1.xsd`
- **Namespace** : `http://enseignement.cfwb.be/types/AnneeScolaire/v1`
- **Type de base** : `xsd:string`
- **Pattern** : `\d{4}-\d{4}`
- **Exemple** : `"2023-2024"`
- **Utilisé par** : Formations Liste, Formation Organisation, Document 1/2/3, Population, Périodes

### EtabIdST
- **Fichier XSD** : `Etablissement_v1.xsd`
- **Namespace** : `http://enseignement.cfwb.be/types/etablissement/v1`
- **Type de base** : `xsd:int`
- **Description** : Identifiant FASE de l'établissement
- **Utilisé par** : tous les services EPROM

### ImplIdST
- **Fichier XSD** : `Etablissement_v1.xsd`
- **Namespace** : `http://enseignement.cfwb.be/types/etablissement/v1`
- **Type de base** : `xsd:int`
- **Description** : Identifiant FASE de l'implantation
- **Obligatoire/Facultatif** : toujours facultatif en entrée (si omis, couvre toutes les implantations)
- **Règle métier** : JAMAIS envoyé en Lire/Modifier/Supprimer pour Organisation et Documents (seulement en Créer)
- **Utilisé par** : tous les services EPROM

### CodeUniteST (énumération)
- **Fichier XSD** : `Etablissement_v1.xsd`
- **Namespace** : `http://enseignement.cfwb.be/types/etablissement/v1`
- **Type de base** : `xsd:string` (3 chiffres, pattern `[0-9]{3}`)
- **Valeurs pertinentes pour la promotion sociale** :
  - `212` → Promotion Sociale ordinaire secondaire
  - `215` → Promotion Sociale ordinaire supérieur
  - `219` → Promotion Sociale ordinaire secondaire en alternance
  - `222` → Promotion Sociale spécial secondaire
- **Utilisé par** : à confirmer (probablement Organisation)

### UUIDType (requestId)
- **Fichier XSD** : `requestId_v1.xsd`
- **Namespace** : `http://etnic.be/types/technical/requestId/v1`
- **Type de base** : `xsd:string`
- **Pattern** : `[\da-fA-F]{8}-[\da-fA-F]{4}-[\da-fA-F]{4}-[\da-fA-F]{4}-[\da-fA-F]{12}`
- **Utilisation** : header SOAP optionnel en requête, obligatoire en réponse (endpoint EPROM)
- **Note** : si non fourni, l'ETNIC en génère un — toujours le joindre aux demandes de support
- **Utilisé par** : tous les services EPROM

---

## 2. Types complexes communs

### AbstractExternalResponseType (bloc retour v1)
- **Fichier XSD** : `Common_v1.xsd` (DEPRECATED, mais toujours utilisé par certains services)
- **Namespace** : `http://etnic.be/types/technical/common/v1`
- **Structure** :
  ```
  AbstractExternalResponseType (abstract)
  ├── success : xsd:boolean [obligatoire]
  │   → true = requête traitée avec succès
  │   → false = erreur (voir messages)
  └── messages : messagesType [0..1]
      ├── error   : MessageType [0..*]
      ├── warning : MessageType [0..*]
      └── info    : MessageType [0..*]
  ```
- **Hérité par** : réponses des services utilisant Common_v1
- **Utilisé par** : Formations Liste v2

### ResponseType (bloc retour v2)
- **Fichier XSD** : `Common_v2.xsd`
- **Namespace** : `http://etnic.be/types/technical/common/v2`
- **Structure** :
  ```
  ResponseType (abstract, extends ResponseAttributesType)
  ├── @requestId    : UUIDType   [attribut, obligatoire]
  ├── @transactionId : Str36Type [attribut, obligatoire]
  ├── success       : xsd:boolean [obligatoire]
  └── messages      : messagesType [0..1]
      ├── error   : MessageType [0..*]
      ├── warning : MessageType [0..*]
      └── info    : MessageType [0..*]
  ```
- **Types auxiliaires** :
  - `ResponseAttributesType` : porte les attributs `requestId` et `transactionId`
  - `Str36Type` : `xsd:string` (maxLength 36), identifiant de transaction
- **Différence avec v1** : `requestId` et `transactionId` sont des **attributs XML** de la réponse
  (et non plus un header SOAP séparé). Ajout de `transactionId`.
- **Utilisé par** : Formation Organisation v8

### MessageType
- **Fichier XSD** : `ResponseStatus_v3.xsd`
- **Namespace** : `http://etnic.be/types/technical/ResponseStatus/v3`
- **Structure** :
  ```
  MessageType
  ├── code        : xsd:string [obligatoire, max 10 car.]
  ├── description : xsd:string [0..1]
  └── zone        : xsd:string [0..1]
  ```
- **Utilisé par** : tous les services (via AbstractExternalResponseType)

### StatutCT
- **Fichier XSD** : `FormationOrganisation_v2.xsd` (Formations Liste) / `FormationOrganisation_v8.xsd` (Formation Organisation)
- **Namespace** : `http://enseignement.cfwb.be/types/formation/organisation/v2` (ou `/v8`)
- **Structure** :
  ```
  StatutCT
  ├── statut     : xsd:string [obligatoire]
  └── dateStatut : xsd:date   [obligatoire]
  ```
- **Valeurs possibles de `statut`** (la liste vient du manuel ; les gloses sont déduites des libellés) :
  - `"Encodé école"` - encodé par l'école, pas encore approuvé
  - `"Encodé PO"` - encodé par le pouvoir organisateur (jamais observé)
  - `"Approuvé"` - approuvé par l'administration
- **Utilisé par** : Formations Liste (OrganisationApercuCT), Formation Organisation v8
- **Note** : structure identique entre v2 et v7, seul le namespace change
- **`dateStatut`** date l'entrée dans le statut, pas la dernière modification ; c'est le `tsMaj` de
  chaque document qui date la dernière écriture (observé une fois, 2026-09-18)

### OrganisationApercuCT
- **Fichier XSD** : `FormationOrganisation_v2.xsd`
- **Namespace** : `http://enseignement.cfwb.be/types/formation/organisation/v2`
- **Structure** :
  ```
  OrganisationApercuCT
  ├── implId                              : ImplIdST [0..1]
  ├── numOrganisation                     : xsd:int  [obligatoire]
  ├── dateDebutOrganisation               : xsd:date [obligatoire]
  ├── dateFinOrganisation                 : xsd:date [obligatoire]
  ├── statutDocumentOrganisation          : StatutCT [0..1]
  ├── statutDocumentPopulationPeriodes    : StatutCT [0..1]
  ├── statutDocumentDroitsInscription     : StatutCT [0..1]
  └── statutDocumentAttributions          : StatutCT [0..1]
  ```
- **Rôle** : vue résumée d'une organisation, retournée dans les listes
- **Utilisé par** : Formations Liste (réponse ListerFormations)
- **Mapping des 4 statuts ↔ services (confirmé session 5)** :
  - `statutDocumentOrganisation` → Formation Organisation v8 (statut `StatutCT`)
  - `statutDocumentPopulationPeriodes` → Document 1 (Population) **+** Document 2 (Périodes)
  - `statutDocumentDroitsInscription` → **Document 1D (Droits d'Inscription)** — switches `swAppPopD1D` + `swAppD1D`
  - `statutDocumentAttributions` → Document 3 (Attributions)
  - → le Doc 1D a **son propre statut**, distinct de Population+Périodes ; les valeurs de `StatutCT.statut`
    (« Encodé école »/« Encodé PO »/« Approuvé ») projettent l'état des switches dans la vue Liste

### OrganisationReqIdCT (NOUVEAU — session 3)
- **Fichier XSD** : `Organisation_v1.xsd`
- **Namespace** : `http://enseignement.cfwb.be/types/organisation/v1`
- **Structure** :
  ```
  OrganisationReqIdCT
  ├── anneeScolaire   : AnneeScolaireST [obligatoire]
  ├── etabId          : EtabIdST        [obligatoire]
  ├── numAdmFormation : int             [obligatoire]
  └── numOrganisation : int             [obligatoire]
  ```
- **Différence avec OrganisationIdCT** (namespace `/v2` ou `/v7`) : pas de `implId`
- **Utilisé par** : Document 1 (Population), Document 2 (Périodes), Document 3 (Attributions), Document 1D (Droits d'inscription) - en requête (Lire/Modifier/Approuver)

### OrganisationResIdCT (NOUVEAU — session 3)
- **Fichier XSD** : `Organisation_v1.xsd`
- **Namespace** : `http://enseignement.cfwb.be/types/organisation/v1`
- **Structure** :
  ```
  OrganisationResIdCT
  ├── anneeScolaire   : AnneeScolaireST [obligatoire]
  ├── etabId          : EtabIdST        [obligatoire]
  ├── implId          : ImplIdST        [0..1]
  ├── numAdmFormation : int             [obligatoire]
  └── numOrganisation : int             [obligatoire]
  ```
- **⚠️ Divergence** : le PDF dit `implId` « obligatoire » (Document 1 page 8 pour le texte, `ImplIdST` page 9, Document 2, **et Document 3 page 8**),
  mais le XSD déclare `minOccurs="0"` — divergence **confirmée sur les 3 documents** (le diagramme UML affiche `[0..1]`)
- **Utilisé par** : Document 1 (Population), Document 2 (Périodes), Document 3 (Attributions), Document 1D (Droits d'inscription) - en réponse uniquement

### OrganisationIdCT
- **Fichier XSD** : `FormationOrganisation_v2.xsd`
- **Namespace** : `http://enseignement.cfwb.be/types/formation/organisation/v2`
- **Structure** :
  ```
  OrganisationIdCT
  ├── anneeScolaire   : AnneeScolaireST [obligatoire]
  ├── etabId          : EtabIdST        [obligatoire]
  ├── implId          : ImplIdST        [0..1]
  ├── numAdmFormation : xsd:int         [obligatoire]
  └── numOrganisation : xsd:int         [obligatoire]
  ```
- **Utilisé par** : Formation Organisation, Document 1/2/3

### FormationCT
- **Fichier XSD** : `Formation_v2.xsd`
- **Namespace** : `http://enseignement.cfwb.be/types/formation/v2`
- **Structure** :
  ```
  FormationCT
  ├── numAdmFormation : xsd:int                [obligatoire]
  ├── libelleFormation : xsd:string            [obligatoire]
  ├── codeFormation    : xsd:string            [obligatoire]
  └── organisation     : OrganisationApercuCT  [0..*]
  ```
- **Note fonctionnelle** : le champ `organisation` est **« ignoré »** (terme du manuel Formations Liste rév 2.0)
  dans la réponse de `ListerFormationsOrganisables`, mais **renseigné** dans
  la réponse de `ListerFormations`
- **Utilisé par** : Formations Liste

### FormationOrganisationCT
- **Fichier XSD** : `FormationOrganisation_v8.xsd` (remplace v2 ; v7 jusqu'à pyetnic 0.2, v8 ajoute `BESAeSI`)
- **Namespace** : `http://enseignement.cfwb.be/types/formation/organisation/v8`
- **Structure** :
  ```
  FormationOrganisationCT
  ├── id                              : OrganisationIdCT [obligatoire]
  ├── dateDebutOrganisation           : xsd:date         [obligatoire]
  ├── dateFinOrganisation             : xsd:date         [obligatoire]
  ├── nombreSemaineFormation          : xsd:int          [obligatoire] (calculé)
  ├── organisationPeriodesSupplOuEPT  : xsd:boolean      [0..1]
  ├── valorisationAcquis             : xsd:boolean      [0..1]
  ├── eLearning                      : xsd:boolean      [0..1] (supprimé depuis 2022-2023)
  ├── enPrison                       : xsd:boolean      [0..1]
  ├── reorientation7TP               : xsd:boolean      [0..1] (ajouté v7, 2025-2026)
  ├── activiteFormation              : xsd:boolean      [0..1]
  ├── conseillerPrevention           : xsd:boolean      [0..1]
  ├── partiellementDistance          : xsd:boolean      [0..1] (supprimé depuis 2022-2023)
  ├── enseignementHybride            : xsd:boolean      [0..1] (ajouté 2022-2023)
  ├── numOrganisation2AnneesScolaires : xsd:int          [0..1]
  ├── typeInterventionExterieure     : xsd:string       [0..1]
  ├── interventionExterieure50p      : xsd:boolean      [0..1]
  └── statut                         : StatutCT         [0..1]
  ```
- **Utilisé par** : Formation Organisation v8 (réponses Créer, Lire, Modifier)

### FormationDocument3CT (NOUVEAU — session 4)
- **Fichier XSD** : `FormationDocument3_v1.xsd` (version 1.1)
- **Namespace** : `http://enseignement.cfwb.be/types/formation/document3/v1`
- **Structure** :
  ```
  FormationDocument3CT
  ├── id            : OrganisationResIdCT  [obligatoire] (avec implId [0..1])
  └── activiteListe : Doc3ActiviteListeCT  [0..1]
      └── activite  : Doc3ActiviteDetailCT [0..*]
  ```
- **Particularité** : **aucun switch d'approbation** (contrairement à Doc 1 `swAppPopD1`/`swAppD1` et Doc 2 `swAppD2`)
- **Utilisé par** : Document 3 (Attributions) — réponses Lire et Modifier (type partagé `Document3ReponseCT`)

### Doc3ActiviteDetailCT (NOUVEAU — session 4)
- **Fichier XSD** : `FormationDocument3_v1.xsd`
- **Structure** (réponse, tous `[0..1]` au XSD) :
  ```
  Doc3ActiviteDetailCT
  ├── coNumBranche          : int     — numéro de l'activité d'enseignement
  ├── coCategorie           : string  — code catégorie (table identique au Doc 2, 30 codes)
  ├── teNomBranche          : string  — nom de l'activité
  ├── noAnneeEtude          : string  — numéro de l'année d'étude
  ├── nbPeriodesDoc8        : int     — périodes au Doc 8bis ("24.0" seulement dans l'exemple du manuel)
  ├── nbPeriodesPrevuesDoc2 : int     - ⚠️ texte du manuel : float ; diagramme et XSD : int
  ├── nbPeriodesReellesDoc2 : int     - ⚠️ texte du manuel : float ; diagramme et XSD : int
  └── enseignantListe       : Doc3EnseignantLstCT [0..1] → enseignant [0..*]
  ```
- **Type Save (requête)** `Doc3ActiviteDetailSaveCT` : `coNumBranche` + `noAnneeEtude` + `enseignantListe`
  (obligatoires au XSD et dans les diagrammes du manuel ; facultatifs selon son texte)

### Doc3EnseignantDetailCT (NOUVEAU — session 4)
- **Fichier XSD** : `FormationDocument3_v1.xsd`
- **Structure** (réponse, 11 champs, tous `[0..1]`) :
  ```
  Doc3EnseignantDetailCT
  ├── coNumAttribution     : int     — numéro de l'attribution
  ├── noMatEns             : string  — matricule enseignant
  ├── teNomEns             : string  — nom
  ├── tePrenomEns          : string  — prénom
  ├── teAbrEns             : string  — abréviation
  ├── teEnseignant         : string  — "NOM PRENOM MATRICULE"
  ├── coDispo              : string  - code disponibilité (60 codes au manuel rév 1.3, hors contrat XML)
  ├── teStatut             : string  — code statut (C/P/A/D/E/X/T, hors contrat XML)
  ├── nbPeriodesAttribuees : float   — périodes attribuées
  ├── tsMaj                : string  — timestamp dernière MAJ
  └── teUserMaj            : string  — userid dernière MAJ
  ```
- **Type Save (requête)** `Doc3EnseignantDetailSaveCT` : `coNumAttribution` (⚠️ absent du texte du manuel, présent dans son diagramme p. 15),
  `noMatEns`, `coDispo`, `teStatut`, `nbPeriodesAttribuees` — tous `[0..1]`
- **Note** : `coCategorie` (table) **partagé avec Document 2** ; `coDispo` et `teStatut` sont **propres au Document 3**

### FormationDocument1DCT (NOUVEAU — session 5)
- **Fichier XSD** : `FormationDocument1D_v1.xsd` (version 1.0)
- **Namespace** : `http://enseignement.cfwb.be/types/formation/document1D/v1`
- **Structure** :
  ```
  FormationDocument1DCT
  ├── id                    : OrganisationResIdCT          [obligatoire] (avec implId [0..1])
  └── droitInscriptionListe : Doc1DDroitInscriptionLstCT   [obligatoire au XSD / « facultatif » PDF]
      └── droitInscription  : Doc1DDroitInscriptionLineCT  [0..*]  (une ligne par année d'études)
  ```
- **Particularité** : **deux switches d'approbation** dans la ligne (cf. ci-dessous), structure parallèle
  au Document 1 (Population). Service « Droits d'Inscription », nom interne **Document 1D**.
- **Utilisé par** : Document 1D — réponses Lire / Modifier / Approuver (type partagé `Document1DReponseCT`)

### Doc1DDroitInscriptionLineCT (NOUVEAU — session 5)
- **Fichier XSD** : `FormationDocument1D_v1.xsd`
- **Structure** (réponse, 8 champs, tous obligatoires au XSD) :
  ```
  Doc1DDroitInscriptionLineCT
  ├── coAnnEtude                       : string   — code année d'études (clé de ligne) ⚠️ PDF dit « int »
  ├── nbEleves5ieme                    : int      — population scolaire au 5/10ᵉ de la formation
  ├── mtDroitsInscription              : float    — montant des droits d'inscription
  ├── mtDroitsInscriptionOccupationnel : float    — ⚠️ « n'est plus utilisé »
  ├── swAppPopD1D                      : boolean  — approuvé école / PO
  ├── swAppD1D                         : boolean  — approuvé administration
  ├── tsMaj                            : string   — timestamp MAJ ⚠️ PDF dit « boolean »
  └── teUserMaj                        : string   — userid MAJ ⚠️ PDF dit « boolean »
  ```
- **Type Save (requête Modifier)** `Doc1DDroitInscriptionSaveLineCT` : `coAnnEtude` (oblig.) +
  `nbEleves5ieme` `[0..1]` + `mtDroitsInscription` `[0..1]`.
- **Type Appr (requête Approuver)** `Doc1DDroitInscriptionApprLineCT` : `coAnnEtude` (oblig.) +
  `nbEleves5ieme` (**obligatoire** au XSD+UML, « facultatif » au texte PDF — contrôle de concurrence).
- **Règle métier** : `nbEleves5ieme` modifiable *jusqu'à* approbation population (`swAppPopD1D`),
  `mtDroitsInscription` modifiable *après* (erreurs `20112`/`1545`/`1530` ; `1546` au manuel).

---

## 3. Namespaces de référence

| Préfixe courant | URI | Description |
|---|---|---|
| `ann` | `http://enseignement.cfwb.be/types/AnneeScolaire/v1` | Année scolaire |
| `etab` | `http://enseignement.cfwb.be/types/etablissement/v1` | Établissement |
| `org` | `http://enseignement.cfwb.be/types/formation/organisation/v2` | Organisation de formation |
| `form` | `http://enseignement.cfwb.be/types/formation/v2` | Formation |
| `common` | `http://etnic.be/types/technical/common/v1` | Types communs (DEPRECATED) |
| `status` | `http://etnic.be/types/technical/ResponseStatus/v3` | Statut de réponse |
| `req` | `http://etnic.be/types/technical/requestId/v1` | Request ID |
| `addr` | `http://etnic.be/types/technical/addressing/v2` | Adressage (DEPRECATED) |
| `auth` | `http://etnic.be/types/technical/authorisation/v2` | Autorisation (DEPRECATED) |
| `orgdoc` | `http://enseignement.cfwb.be/types/organisation/v1` | Organisation (Documents 1/2/3) |
| `doc1` | `http://enseignement.cfwb.be/types/formation/document1/v1` | Formation Document 1 (Population) |
| `doc2` | `http://enseignement.cfwb.be/types/formation/document2/v1` | Formation Document 2 (Périodes) |
| `doc3` | `http://enseignement.cfwb.be/types/formation/document3/v1` | Formation Document 3 (Attributions) |
| `doc1D` | `http://enseignement.cfwb.be/types/formation/document1D/v1` | Formation Document 1D (Droits d'Inscription) |

---

## 4. Codes d'erreur communs (cross-service)

> Enrichi au fil des sessions. Certains codes sont spécifiques à un service.

| Code | Success | Description | Services concernés |
|---|---|---|---|
| *(pas de code)* | `true` | Exécution sans erreur | tous |
| `00009` | `false` | Aucun enregistrement correspondant aux critères | Formations Liste, Organisation, Documents |
| `00025` | `false` | Problème de sécurité — contacter l'administrateur | tous |
| `00999` | `false` | Erreur SQL interne | tous |
| `20005` | `false` | Numéro d'organisation incorrect | Organisation |
| `20006` | `false` | Date début doit être < date fin d'organisation | Organisation |
| `20007` | `false` | Switch périodes supplémentaires incorrect (O/N) | Organisation |
| `20010` | `false` | Date début d'organisation ne peut être inférieure à xx/xx/xxxx | Organisation |
| `20011` | `false` | Date fin d'organisation ne peut être supérieure à xx/xx/xxxx | Organisation |
| `20012` | `false` | Date fin ne peut être supérieure d'1 an à la date de début | Organisation |
| `20013` | `false` | Nombre de semaines doit être entre 1 et 52 | Organisation |
| `20016` | `false` | Type d'intervention n'existe pas | Organisation |
| `20019` | `false` | Switch en-prison incorrect (O/N) | Organisation |
| `20023` | `false` | Switch uniquement VAE incorrect (O/N) | Organisation |
| `20024` | `false` | Switch Activité de formation incorrect (O/N) | Organisation |
| `20025` | `false` | Veuillez sélectionner le type d'intervention extérieure | Organisation |
| `20026` | `false` | Switch conseiller prévention/DPO incorrect (O/N) | Organisation |
| `20027` | `false` | Switch Partiellement à distance incorrect (O/N) | Organisation |
| `20028` | `false` | Numéro d'organisation année précédente incorrect | Organisation |
| `20029` | `false` | Date début ne peut être ≥ date fermeture formation | Organisation |
| `20030` | `false` | Date début ne peut excéder 4 mois max | Organisation |
| `20031` | `false` | Switch Enseignement hybride incorrect (O/N) | Organisation |
| `20034` | `false` | Type d'intervention n'est plus disponible à l'encodage | Organisation |
| `20037` | `false` | Switch réorientation 7TQ 7P incorrect (O/N) | Organisation |
| `20038` | `false` | Switch réorientation 7TQ 7P doit être oui pour cette implantation | Organisation |
| `20042` | `false` | Switch BES AeSI incorrect (O/N) (Organisation v8) | Organisation |
| `30001` | `false` | Numéro d'établissement incorrect | Formations Liste, Organisation |
| `30002` | `false` | Numéro d'implantation incorrect | Formations Liste, Organisation (Créer) |
| `30003` | `false` | Statut des documents ne permet pas cette opération | Organisation (Modifier, Supprimer) |
| `30004` | `false` | Type d'intervention extérieure incorrect | Organisation |
| `30005` | `false` | Numéro administratif de la formation incorrect | Organisation |
| `30006` | `false` | Opération impossible (Passage PO non actif) | Organisation |
| `30007` | `false` | Paramètre anneeScolaire incorrect (format xxxx-xxxx) ; aussi pour une année bien formée que le serveur ne connaît pas (`2030-2031`, testé sur TQ, 2026-11-24) | Formations Liste, Organisation |
| `30008` | `false` | enseignementHybride disponible qu'à partir 2022-2023 | Organisation |
| `30009` | `false` | reorientation7TP disponible qu'à partir 2025-2026 | Organisation |
| `30010` | `false` | BESAeSI disponible qu'à partir 2026-2027 (Organisation v8) | Organisation |
| `00011` | `false` | Enregistrement modifié par un autre utilisateur | Documents 1, 2, 3 |
| `1113` | `false` | Paramètre anneeScolaire incorrect (xxxx-xxxx) | Documents 1, 2, 3 |
| `1114` | `false` | Numéro d'établissement incorrect | Documents 1, 2, 3 |
| `1530` | `false` | Document déjà approuvé par l'administration | Document 1 (Approuver), Document 2 (Modifier) |
| `1545` | `false` | Doc 1 approuvé (Doc 1) / « Vous ne pouvez pas créer une 5ième intervention extérieure » (Doc 2 : 4 au plus) | Document 1 (Modifier), Document 2 (Modifier) |
| `2106` | `false` | Code Année d'études de la population scolaire incorrect | Document 1, Document 2 |
| `4004`-`4012` | `false` | Contrôles cohérence population (totaux, ventilations) | Document 1 |
| `20101` | `false` | « Doc A » doit être approuvé pour accéder au document suivant (workflow ; testé sur TQ, 2026-11-10 ; Doc 1D observé en production, 2026-11-24) | Document 1 (Lire), Document 1D (Lire) |
| `20103` | `false` | « Doc 1 » doit être approuvé pour accéder au document suivant : population non validée (`swAppPopD1`) (workflow ; testé sur TQ, 2026-11-10) | Document 2 (Lire) |
| `20104` | `false` | Valeurs à valider différentes de celles enregistrées (recharger avant la validation) ; population absente ou différente (observé en production, 2026-09-18) ; `nbEleves5ieme` différent au Doc 1D (testé sur TQ, 2026-11-24) | Document 1 (Approuver), Document 1D (Approuver) |
| `20112` | `false` | Mise à jour du champ "mtDroitsInscription" impossible : population au 5/10 non approuvée (testé sur TQ, 2026-11-24 ; le manuel annonce `1546`) | Document 1D (Modifier) |
| `1527`-`1528` | `false` | Données regroupement invalides | Document 2 |
| `1598`-`1604` | `false` | Erreurs type/sous-type intervention extérieure | Document 2 |
| `2118` | `false` | Numéro activité d'enseignement incorrect | Document 2 |
| `20015`-`20036` | `false` | Erreurs intervention extérieure (type, sous-type, relation) | Document 2 |
| `20041` | `false` | « Le sous-type d'intervention "x" est obligatoire avec le type d'intervention "x" » (type `J` -> sous-type `OA`, type `G` -> `AI` ; manuel Périodes rév 1.4, §4) | Document 2 |
| `30016`-`30017` | `false` | Contraintes métier (date valorisation, part supplémentaire) | Document 2 |
| `1538` | `false` | Périodes Doc3 > périodes Doc2 + IE par branche | Document 3 |
| `1574` | `false` | Total attributions > total périodes organisées dans formation | Document 3 |
| `1575` | `false` | Périodes CG attribuées > réel CG + IE CG | Document 3 |
| `1576` | `false` | Périodes CP attribuées > réel CP + IE CP | Document 3 |
| `20102` | `false` | **« Doc A » et « Doc 2 » doivent être approuvés pour accéder au « Doc 3 »** (workflow ; observé sur TQ et en production, 2026-11-29, spec 05) | Document 3 |
| `20108` | `false` | Numéro de matricule d'enseignement incorrect | Document 3 |
| `20109` | `false` | Code dispo d'enseignement incorrect | Document 3 |
| `20110` | `false` | Statut d'enseignement incorrect | Document 3 |
| `2106` | `false` | Année d'étude invalide *(Doc 1D)* / Code année d'études population incorrect *(Doc 1/2)* | Doc 1, Doc 2, **Doc 1D** |
| `1545` | `false` | **« Document déjà approuvé ! »** *(Doc 1D)* - ⚠️ libellé ≠ Doc 1/2 (« Doc 1 approuvé » / « 5ième intervention extérieure ») | **Document 1D** (sens propre) |
| `1546` | `false` | **« Document non encore approuvé ! »** (modif. montants avant approbation population) ; au manuel seulement : TQ répond `20112` (2026-11-24) | **Document 1D** |
| `1530` | `false` | « Mise à jour impossible; document déjà approuvé par l'administration ! » | Doc 1 (Approuver), Doc 2 (Modifier), **Doc 1D** (Modifier) |
| `1114` | `false` | **« Matricule école inexistant »** *(Doc 1D)* / « Numéro d'établissement incorrect » *(Doc 1/2/3)* | Doc 1/2/3, **Doc 1D** |

> ⚠️ **Codes non universels** : un même code numérique peut avoir un **libellé/sens différent selon le
> service** (ex. `1545` = « Document déjà approuvé » aux Doc 1 et 1D, mais « Vous ne pouvez pas créer une
> 5ième intervention extérieure » au Doc 2).

### Routage pyetnic (`pyetnic/exceptions.py`, état au 2026-11-24)

| Classe levée | Codes |
|---|---|
| `EtnicNotFoundError` | `00009` |
| `EtnicDocumentNotAccessibleError` | `20101`, `20102`, `20103`, `20112`, `1546`, `30003`, `30006` |
| `EtnicConcurrencyError` | `00011`, `20104` |
| `EtnicAlreadyApprovedError` | `1530`, `1545` (sauf au Document 2) |
| `EtnicValidationError` | `1113`, `1114`, `2106`, `2118`, les `200xx` et `300xx` de l'Organisation, `4004`-`4012`, `1527`-`1528`, `1598`-`1604`, `20015`-`20036`, `20041`, `30016`-`30017`, ceux du Document 3 (`1538`, `1574`-`1576`, `20108`-`20110`), et `1545` **au Document 2** |
| `EtnicBusinessError` (classe de base) | les autres, dont `00025`, `00999` et `99999` |

Le routage tient compte du service qui répond (`map_etnic_error_code_to_class(code, service)`) : seul
`1545` en dépend aujourd'hui. Tout refus lève : par défaut depuis 0.3.0, toujours depuis 1.0 (le
mode permissif, qui rendait `None`, est retiré).

---

## 5. Infrastructure commune

### Endpoints EPROM

| Environnement | URL spécifique EPROM (catalogue SOA, pyetnic) | URL générique Ecole (déprécié) |
|---|---|---|
| TQ (dev) | `https://ws-tq.etnic.be/eprom/{service}/v{n}` | `https://services-web.tq.etnic.be/ecole` (manuels) |
| PROD | `https://ws.etnic.be/eprom/{service}/v{n}` | `https://services-web.etnic.be/ecole` (manuels) |

- **Adresses** : celles que le catalogue SOA annonce pour les six services EPROM (relevé du 2026-11-24) et
  que pyetnic appelle depuis 0.3.0, certificat TLS vérifié sur TQ comme en production. Les manuels de
  2023 donnaient aussi `services-web(.tq).etnic.be:11443` (TLS 1.2), qu'appelait pyetnic jusqu'en 0.2 ;
  le manuel Organisation v8 (2026) ne les mentionne plus.
- **Contrats** : chaque service publie son WSDL à l'adresse suivie de `?wsdl`. Organisation sert aussi ses
  schémas (URL absolues) ; les autres les importent en relatif, et la passerelle les refuse (« Policy
  Falsified ») : leurs XSD viennent de l'archive du catalogue. `tools/refresh_contracts.py` compare les
  deux sources à l'embarqué.
- **Protocole** : SOAP 1.1, document/literal : les six WSDL EPROM n'ont qu'une liaison SOAP 1.1 (vérifié le 2026-11-24), et les manuels Formations Liste, Population, Périodes et Organisation le disent
- **Authentification** : WS-Security Username Token Profile
- **Endpoint spécifique EPROM** : pas de WS-Addressing requis
- **Endpoint générique Ecole** : WS-Addressing requis (Action + To), déprécié

### WS-Addressing (endpoint générique Ecole uniquement)

| Paramètre | Valeur |
|---|---|
| Action | `eprom.formationsListeV2?mode=sync` |
| To | `http://services-web.etnic.be/eprom` |

---

## 6. Suivi des XSD par service

> Tableau de traçabilité : quel XSD est utilisé par quel service.
> ✓ = confirmé par analyse WSDL, ? = probable, à confirmer. « identique » : même forme canonique (C14N, sans
> annotations ni mise en forme) dans tous les dossiers de `pyetnic/resources` qui le portent (vérifié le
> 2026-11-24 avec la fonction `canonical` de `tools/refresh_contracts.py`) ; les octets diffèrent entre les
> dossiers repris de l'archive du catalogue et les plus anciens.

| Fichier XSD | Formations Liste v2 | Organisation v8 | Document 1 | Document 2 | Document 3 | Document 1D (Droits Insc.) |
|---|---|---|---|---|---|---|
| AnneeScolaire_v1.xsd | ✓ | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) |
| Etablissement_v1.xsd | ✓ | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) |
| Organisation_v1.xsd | — | — | ✓ (NOUVEAU) | ✓ (identique) | ✓ (identique) | ✓ (identique) |
| Formation_v2.xsd | ✓ | — | — | — | — | — |
| FormationOrganisation_v2.xsd | ✓ | — (remplacé par v8) | — | — | — | — |
| FormationOrganisation_v8.xsd | — | ✓ | — | — | — | — |
| FormationDocument1_v1.xsd | — | — | ✓ (spécifique) | — | — | — |
| FormationDocument2_v1.xsd | — | — | — | ✓ (spécifique) | — | — |
| FormationDocument3_v1.xsd | — | — | — | — | ✓ (spécifique, v1.1) | — |
| FormationDocument1D_v1.xsd | — | — | — | — | — | ✓ (spécifique, v1.0) |
| ResponseStatus_v3.xsd | ✓ | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) |
| Common_v1.xsd | ✓ | — (remplacé par v2) | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) |
| Common_v2.xsd | — | ✓ | — | — | — | — |
| requestId_v1.xsd | ✓ | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) |
| Addressing_v2.xsd | ✓ | — | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) |
| Authorisation_v2.xsd | ✓ | — | ✓ (identique) | ✓ (identique) | ✓ (identique) | ✓ (identique) |

---

# 7. Famille SEPS (Étudiants et inscriptions, Enseignement pour Adultes)

> Session 7, refondue le 2026-11-24 (#24). Famille **distincte d'EPROM**. Specs 09 à 13 (services) et 15 (référentiels). Les circulaires sont du réglementaire, hors de ce dépôt.
> 5 services : Recherche Étudiants (09), Sauvegarde Étudiant (10), Enregistrer Inscription (11), Recherche Inscriptions (12), Notifications (13). Contrat **external v1**.
> **Sources** : manuels de juin 2026 (Enregistrer Étudiants **2.3**, Enregistrer Inscriptions **2.4**, Recherche Inscriptions **2.4**, Notifications **2.3**) ; manuel général **2.1.9** (18/01/2023) pour Recherche Étudiants, dont le manuel 2.3 n'est pas accessible (lien du catalogue en 404) ; contrats servis par la production (relevé du 2026-11-24, embarqués dans `pyetnic/resources/SEPS_*`) ; observations de production, datées dans chaque spec.

## 7.1. Particularités techniques SEPS vs EPROM

| Aspect | EPROM | SEPS |
|---|---|---|
| Auth | WS-Security UsernameToken | WS-Security certificat X.509 (BinarySecurityToken + signature), manuels 2.3/2.4 §2.1. Notifications : la page du catalogue annonce UsernameToken, à confirmer (spec 13) |
| Transport | | TLS 1.2 et 1.3 (manuels 2.3/2.4 ; le 2.1.9 disait TLS 1.0) |
| SOAP | 1.1 ou 1.2 | **1.1 uniquement** |
| Namespace WSDL | `services-web.etnic.be/eprom/...` | `ws.etnic.be/seps/{service}/v1` |
| Namespace types | `enseignement.cfwb.be/types/...` | `enseignement.cfwb.be/types/seps/...` |
| Bloc retour | `AbstractExternalResponseType` (`common/v1`) | `AbstractExternalResponseType` (**`external/v1`**) |
| Identité métier | etabId + numAdmFormation + numOrganisation | **cfNum** (+ idEtab/idImplantation pour les inscriptions) |
| Host endpoint | `services-web(.tq).etnic.be` | `ws(-tq).etnic.be` (manuels 2.3/2.4 §2.2, contrat de production) ; `services-web(.tq).etnic.be` du manuel 2.1.9 abandonné (`services-web.tq.etnic.be/seps/...` ne répond pas, 2026-11-24) |
| Environnement de test | TQ utilisable | TQ inutilisable avec le certificat de production : SOAP Fault `SECU-0102` (observé le 2026-11-24 ; `docs/SPEC.md` consigne `SECU-0104`) |

## 7.2. Namespaces SEPS

| Préfixe | URI | Description |
|---|---|---|
| `cfNum` | `http://enseignement.cfwb.be/types/seps/cfNum/v1` | Identifiant étudiant (cfNumType) |
| `etu` | `http://enseignement.cfwb.be/types/seps/etudiant/v1` | EtudiantType |
| `etd` | `http://enseignement.cfwb.be/types/seps/etudiantDetails/v1` | EtudiantDetailsType + sous-types |
| `insc` | `http://enseignement.cfwb.be/types/seps/inscription/v1` | InscriptionType + énumérations |
| `noti` | `http://enseignement.cfwb.be/types/seps/notification/v1` | NotificationType |
| `ext` | `http://etnic.be/types/technical/external/v1` | AbstractExternalResponseType (SEPS) |
| (msg) | `http://ws.etnic.be/seps/{service}/messages/v1` | Éléments d'opération par service |

## 7.3. AbstractExternalResponseType (external_v1.xsd), bloc retour SEPS
```
AbstractExternalResponseType (abstract, ns external/v1)
├── success  : boolean       [obligatoire]  (ns ResponseStatus/v3)
└── messages : messagesType  [0..1]         (ns ResponseStatus/v3) -> error/warning/info : MessageType[]
```
- **Forme identique** à Common_v1 mais **namespace différent** (`external/v1` au lieu de `common/v1`).
- `ResponseStatus_v3.xsd` et `requestId_v1.xsd` : même contenu qu'EPROM (comparaison des déclarations le 2026-11-24 ; les fichiers de production ne sont plus identiques octet pour octet, mise en forme différente).
- **Conventions des manuels** : succès via `messages/info` (`200`, `201`) ; absence de résultat souvent en `messages/warning` avec `success=false` (`30103`, `30105`, `30115`).
- **Un warning peut porter un refus** : `enregistrerInscription` a répondu `success=false` avec le seul warning `30101` (observé en production, 2026-11-10).
- **Exemples à `success=false` et `info` seul** : `modifierEtudiant` (`info 200` = succès, `info 30443` = rien à changer), manuel 2.3. Se fier au code.
- **Message de version** : un `info` de code `2.4.6` et de description « version » peut accompagner la réponse (observé en production, 2026-11-24, `enregistrerEtudiant`).

## 7.4. Types signalétique étudiant (etudiant_v1.xsd, etudiantDetails_v1.xsd)
```
cfNumType        : string, pattern [0-9]{1,10}\-[0-9]{2}        (ex. 1234567-89, fictif)
EtudiantType     : cfNum[0..1] + bisCreated[0..1] (string, contrat de production) + rnDetails[0..1] + cfwbDetails[0..1]
EtudiantDetailsType :
  niss[0..1] (NISSType [0-9]{6}(-)?[0-9]{3}(-)?[0-9]{2}, contrôle mod 97)
  nom[0..1] (1..80) | prenom[0..1] (0..50) | autrePrenom[0..3] | sexe[0..1] (M/F/X)
  naissance[0..1] (date:IncompleteDateType + codePays:INS5 + localite[0..1])
  deces[0..1] (date) | adresse[0..1] | codeNationalite[0..1] (INS5)
AdresseType   : rue[0..1]* + numero[0..1] + boite[0..1] + extension[0..1] + codePostal + localite[0..1] + localiteExtension[0..1] + codePays[0..1]*
                * obligatoires au catalogue 2.1 et au manuel 2.3, facultatifs au contrat de production (2026-11-24)
LocaliteType  : code[0..1] (INS 5 ch. si belge) + description[0..1]
IncompleteDateType : pattern [1-2][0-9]{3}(\-[0-1][0-9]\-[0-3][0-9])?  (date complète OU année seule)
```
- **`bisCreated`** : `O` quand l'enregistrement DETAILS a créé un NISS bis (exemple du manuel 2.3, §3.3.1.4.1).
- **`etudiant` sans `cfNum`** : une recherche par NISS d'une personne connue du RN mais pas de SEPS rend un `etudiant` avec `rnDetails` seul (observé en production, 2026-11-24, 20 cas ; spec 09).
- **Hors contrat** (exemples du manuel 2.1.9, non observés) : attribut `rnValidityEndDate`, élément `codeEtatCivil` (cfwbDetails). pyetnic analyse en mode non strict.
- **Nommage** : texte des manuels `rnDetail`/`cfwbDetail` (singulier) contre XSD, diagrammes et exemples `rnDetails`/`cfwbDetails` (pluriel, fait foi).

## 7.5. Types inscription (inscription_v1.xsd)
```
InscriptionInputDataType : cfNum + idEtab(int) + idImplantation(int) + codePostalLieuCours(≤7) + inscription:InscriptionInputType
InscriptionInputType : dateInscription(DateType ≤10) + statut(DE/AN) + anneeScolaire(int)⚠ + ue(UEInputType)⚠ + specificite(SpecificiteDataType)⚠ + fse(boolean, défaut true)
  ⚠ minOccurs=0 au contrat mais OBLIGATOIRES selon le manuel (30101 / 30100 / 30025)
UEInputType  : noAdministratif(ShortType) + noOrganisation(ShortType)
SpecificiteDataType : regulier1 + regulier3† + regulier5 (IndicateurType) + droitInscription + droitInscriptionSpecifique
                      + dureeInoccupation + situationMenage + enfantACharge + difficulteHandicap + difficulteAutre
                      + admission + sanction   (tous [0..1] ; conditionnels FSE / admission / sanction)
DroitInscriptionType / DroitInscriptionSpecifiqueType : indicateur + montant[0..1](string) + exempte[0..1]
SanctionType : codeSanction[0..1] + valorisationAcquisSanction + motifAbandon + statutFinFormation
               + pourcentageAttribue(string) + codeSectionFlag(boolean) + codeSection(CodeSectionType, 11 car.) + point(string)
               + ajournement1Session†(IndicateurType)          (tous [0..1])
InscriptionType (sortie) : cfNum + anneeScolaire + idEtab + idImplantation + dateInscription + lieuCours + statut + ue:UEType + specificite + audit:AuditType
AuditType : dateCreation + utilisateurCreation + dateModification + utilisateurModification   (xs:string)
UEType (sortie) : noAdministratif + noOrganisation + label + code + codeNiveau(SI/SS/SC/SL) + nombreSemaine + dateDebut + dateFin + fse + noOrganisationPrecedent + activiteDeFormation
LieuCoursType : codePostal[0..1] + ville[0..1]
† seulement au contrat d'enregistrerInscription en production ; absents de rechercheInscriptions (production) et de TQ
```
- **`SpecificiteDataInputType`**, type mort du catalogue 2.1 (jamais référencé), a **disparu** du contrat de production.
- **`UEType.code`** : année (4) + idEtab (10) + noAdministratif (5) + noOrganisation (5), soit 24 chiffres (déduit de trois exemples des manuels, non documenté).
- **`audit`** : absent des manuels ; présent dans les réponses de production de `rechercherInscriptions`.
- Tableau des trois états du schéma (catalogue, production `rechercheInscriptions` et TQ, production `enregistrerInscription`) : spec 11, « Versions du contrat ».

### Énumérations inscription
| Type | Valeurs |
|---|---|
| CodeStatutType | `DE` (définitive), `AN` (annulée) |
| IndicateurType | `O`, `N` |
| IndicateurXType | `O`, `N`, `X` (n'accepte pas de préciser) |
| MotifExemptionType (DI) | `C01`-`C07` (mineur / chômeur / handicap / revenu d'intégration / personnel enseignant / autorité publique / autre) |
| MotifExemptionSpecType (DIS) | `C01`-`C13`, **`C50`** (séjour limité aux études) |
| DureeInoccupationType (FSE) | `C00` (<6m), `C06` (6-12m), `C12` (12-24m), `C24` (>24m) |
| SituationMenageType (FSE) | `ISOL`, `SSEM`, `A1EM`, `X` |
| CodeAdmissionType | `REUSSITE`, `TITREBEL`, `TITREETR`, `AUTRE`, **`AUCUN`** (aucun titre requis) |
| TypeEnseignementType | `PRI`, `SIPE`, `SSPE`, `SIPS`, `SSPS`, `SCPE`, `SLPE`, `SCPS`, `SLPS` |
| TitreDelivreType | 23 valeurs (CEB, CE1D, CESI, CE2D, CQ4, CESSG/T/Q/P/A, CE6P, CQ6, CQ7, DAES, BES, BACH, MAST, CESS, CQINF, CQSUP, BACHSPE, MASTSPE, DOC) |
| EquivalenceType (TITREETR) | `C01`-`C04` |
| ValorisationAcquisType (AUTRE) | `C01`-`C04`, `C10`, `C20`, `C30`, `C40`, **`C50`** (inconnu, années scolaires antérieures à 2023) |
| CodeSanctionType | `RE` (réussite), `AB` (abandon), `EH` (échec) |
| ValorisationAcquisSanctionType (RE) | `C00`-`C05` |
| MotifAbandonType (AB) | `TPS`, `PRO`, `FAM`, `SAN`, `ATT`, `MEM`, `FMJ`, `NUM`, `AUT`, `INC` |
| StatutFinFormationType (FSE) | `C01`-`C06` (le manuel 2.4 écrit aussi `C01`-`C06` ; le 2.1.9 écrivait `01`-`06`) |
| CodeNiveauType | `SI`, `SS`, `SC`, `SL` |
| CodeSectionType | string de 11 caractères exactement |

## 7.6. NotificationType (notification_v1.xsd)
```
NotificationType : id(unsignedLong) + cfNum + date + code(NotificationCodeType \d{2}) + description[0..1](NotificationDescriptionType)
```
- Codes (manuel Notifications 2.3) : `02` sexe, `04` nom/prénom, `05` adresse, `06` nationalité, `07` NISS, `08` statut.
- `code` = pattern libre `\d{2}` ; `NotificationDescriptionType` = **5 valeurs** (SEXE / NOM-PRENOM / ADRESSE / NATIONALITE / NISS) : **le code `08` n'a pas de description dans l'énumération**. Contrat de production identique au catalogue 1.0.8 (2026-11-24).

## 7.7. Référentiels SEPS (codes, spec 15)
- **codePays / codeNationalite** = code INS (`Codes_Pays.xls`), **5 chiffres**. `codePays` = `CO_ONSS_ID`, `codeNationalite` = `CO_NATIO_ID` (différents pour 43 territoires). Belgique = `00150`. Codes spéciaux 900/901/999. Envoyer `00150`, pas `BE` (l'exemple DETAILS du manuel 2.3 garde `BE`).
- **localite.code** = code INS commune (`INS_communesNais200723.xlsx`), **5 chiffres**, obligatoire si la commune est belge ; historique de fusions (601 actives, 2 789 codes).
- Extraits exploitables : `specs/referentiels/codes_pays.{csv,json}`, `codes_communes_ins.{csv,json}`, `codes_communes_ins_actives.csv`. pyetnic ne les embarque pas.

## 7.8. Codes d'erreur SEPS (non universels : indexer par (service, code))

> Les codes `300xx` d'EPROM (section 4) et de SEPS ne partagent pas leur sens : `30010` à `30017` existent dans les deux familles avec des significations différentes.
> Colonne « pyetnic » : la classe levée par `pyetnic/services/seps_errors.py` (état au 2026-11-24). Tout `success=false` lève, que le code arrive en `error`, en `warning` ou seul en `info` ; les lectures rendent `None` / `[]` sur leurs codes « rien trouvé ».

| Code | Sens | Service(s) | pyetnic |
|---|---|---|---|
| `200` / `201` | Succès (trouvé / modifié / créé). En mode NISS d'`enregistrerEtudiant`, `201` = création, `200` = fusion (diagramme du manuel 2.3 ; `201` observé en production pour une création, 2026-11-24) | tous | succès |
| `30010`, `30012`-`30035` | Validations métier de l'inscription (FSE, admission, sanction, DI exclusifs, âge ≥ 15 ans…) | Enr. Insc. | `SepsValidationError` |
| `30011` | Aucun étudiant pour ce CF | Enr. Insc. | `SepsEtudiantInconnuError` |
| `30036` / `30037` | Combinaison de critères invalide / date de requête invalide | Rech. Insc. | `SepsValidationError` |
| `30039` | `modeEnregistrement` requis | Sauv. Étud. | `SepsValidationError` |
| `30040` | Validation SSIN | Sauv. Étud. | `SepsValidationError` |
| `30041` | Validation cfNum | Sauv. Étud., Enr. Insc., Rech. Insc. | `SepsValidationError` |
| `30042` | **Validation SSIN** (Recherche Étudiants) / **pas d'EtudiantDetail fourni** (Sauvegarde) : deux sens | Rech. Étud., Sauv. Étud. | `SepsValidationError` |
| `30043`-`30046` | Validation nom / prénom / date de naissance / sexe | Rech. Étud. | `SepsValidationError` (depuis #24) |
| `30047` / `30048` | Validation cfNum / fromDate | `lireEtudiant` | `SepsValidationError` (depuis #24) |
| `30049` / `30050` | Validation etabId / dateDebut (`dateFrom`) | Notifications, Rech. Insc. (30049) | `SepsValidationError` |
| `30051` | OK, création, mais inscrit dans plus de 4 UE (succès) | Enr. Insc. | succès, `InscriptionResult.plus_de_4_ue` |
| `30052` | Compte multi-profil : etabId requis | Rech. Insc. | `SepsValidationError` |
| `30060`-`30078` | Validations des champs de la signalétique | Sauv. Étud. | `SepsValidationError` |
| `30070` / `30079` / `30080` | Annulation refusée (flag 1/10) / regulier1 / regulier5 verrouillés | Enr. Insc. | `SepsValidationError` |
| `30100` / `30101` | UE incomplète / inconnue de SEPS. `30101` arrive en warning, y compris quand SEPS n'a pas encore reçu une organisation déclarée 18 minutes plus tôt dans EPROM (production, 2026-11-10) | Enr. Insc. | `SepsUEInconnueError` |
| `30102` / `30103` | Aucune inscription. `30103` (warning) ne distingue pas une UE inconnue d'une UE vide (production, 2026-11-24) | Enr. Insc. / Rech. Insc. | `[]` en lecture ; `SepsNotFoundError` sinon |
| `30105` | Aucune notification (warning) | Notifications | `[]` en lecture |
| `30110` / `30115` | Aucun étudiant trouvé | Rech. Étud. | `None` / `[]` en lecture |
| `30120` | Personne introuvable au RN (fin du traitement) | Sauv. Étud. | `SepsEtudiantInconnuError` |
| `30200` | Inscription déjà existante pour l'UE | Enr. Insc. | `SepsInscriptionExisteError` |
| `30201` | Étudiant déjà en SEPS (CF dans la description) | Sauv. Étud. | `SepsEtudiantExisteError` (`cf_num`) |
| `30202` / `30203` / `30204` | Doublons : plusieurs en NISS (Phonex) / doublon DETAILS avec `doubleFlag=false` ou plusieurs CF / plusieurs à la BCED (liste de NISS). Le diagramme NISS du manuel 2.3 renvoie `30203` là où son tableau dit `30202` | Sauv. Étud. | `SepsDoublonsError` (`cf_nums`, `niss`) |
| `30401` | Mutation de NISS détectée (nouveau NISS dans la description) | Rech. Étud., Sauv. Étud. | `NissMutationError` |
| `30402` | Étudiant non enregistrable (RGPD), manuel 2.1.9 ; **retiré du tableau du manuel 2.3** | Sauv. Étud. | classe de base |
| `30443` | Aucune modification à appliquer (en `error` ou en `info`) | Sauv. Étud., Enr. Insc. (modifier) | `SepsAucuneModificationError` |
| `30501` / `30503` | Trop de résultats | Rech. Étud., Rech. Insc., Sauv. Étud. | `TropDeResultatsError` |
| `30502` | Erreur de l'appel BCED ; **aussi** la réponse d'une recherche par nom qui ne trouve personne nulle part (production, 2026-11-24, trois requêtes) | Rech. Étud., Sauv. Étud. | classe de base |
| `30504` | Erreur à la sauvegarde | Sauv. Étud. | classe de base |
| `30550` | Authentification (interne) | tous | `SepsAuthError` |
| `50505`-`50509` | Erreurs internes Phonex / BCED / création du bis | Sauv. Étud. | classe de base |

**SOAP Fault (technique, distinct du métier)** : `SECU-0102/0103/0104` (authentification ; `SECU-0102` pour le certificat de production présenté à TQ, 2026-11-24), `SECU-1101` (autorisation), `ROUT-1001` (technique), `VALI-0100/1100` (validation XSD requête/réponse).

## 7.9. Traçabilité XSD par service SEPS
> md5 vérifié le 2026-11-24 sur les contrats embarqués : `cfNum_v1`, `external_v1`, `requestId_v1`, `ResponseStatus_v3` identiques sur les quatre dossiers ; `etudiant_v1` / `etudiantDetails_v1` identiques (Recherche / Sauvegarde Étudiant). **`inscription_v1` n'est plus identique** : la version d'Enregistrer Inscription a `regulier3` et `ajournement1Session` en plus. Le contrat Notifications (catalogue 1.0.8, identique à la production) n'était pas embarqué lors de ce relevé.

| XSD | Rech. Étud. (09) | Sauv. Étud. (10) | Enr. Insc. (11) | Rech. Insc. (12) | Notif. (13) |
|---|---|---|---|---|---|
| cfNum_v1.xsd | ✓ | ✓ | ✓ | ✓ | ✓ |
| external_v1.xsd | ✓ | ✓ | ✓ | ✓ | ✓ |
| requestId_v1.xsd | ✓ | ✓ | ✓ | ✓ | ✓ |
| ResponseStatus_v3.xsd | ✓ | ✓ | ✓ | ✓ | ✓ |
| etudiant_v1.xsd | ✓ | ✓ | - | - | - |
| etudiantDetails_v1.xsd | ✓ | ✓ | - | - | - |
| inscription_v1.xsd | - | - | ✓ (avec regulier3, ajournement1Session) | ✓ (sans) | - |
| notification_v1.xsd | - | - | - | - | ✓ |
| {Service}Messages_external_v1.xsd | ✓ (spécifique) | ✓ | ✓ | ✓ | ✓ |

## 7.10. Ce qui a changé depuis le manuel 2.1.9 et le contrat du catalogue

| Domaine | Changement | Source |
|---|---|---|
| Plateforme | TLS 1.2 et 1.3 ; endpoints `ws(-tq).etnic.be` | manuels 2.3/2.4 §2.1-2.2 |
| Étudiant | `bisCreated` dans `EtudiantType` ; `rue` et `codePays` d'`AdresseType` facultatifs | contrat de production |
| Étudiant | `30402` retiré du tableau d'`enregistrerEtudiant` | manuel 2.3 |
| Étudiant | `doubleFlag` en mode NISS : diagramme et texte contradictoires | manuel 2.3 §3.3.1.1.1 (spec 10) |
| Inscription | `fse` en entrée ; `montant` sur les deux droits ; `audit` en sortie ; `codeSanction` facultatif ; `pourcentageAttribue`, `codeSectionFlag`, `codeSection`, `point` ; `AUCUN` ; `C50` (×2) | manuels 2.4, contrat de production |
| Inscription | `regulier3`, `ajournement1Session` (Enregistrer Inscription seulement) | manuel 2.4 rev 16.0, contrat de production |
| Inscription | `SpecificiteDataInputType` supprimé ; `StatutFinFormation` écrit `C01`-`C06` partout | contrat de production, manuel 2.4 |
| Notifications | contrat inchangé (1.0.8) ; code `08` toujours sans description ; authentification à confirmer | manuel 2.3, catalogue |
