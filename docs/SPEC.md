# pyetnic - Spécification

## Vue d'ensemble

**pyetnic** est un client Python des services web SOAP exploités par ETNIC (l'organisme informatique de la Fédération Wallonie-Bruxelles, Belgique). Il vise le secteur de l'enseignement : les services EPROM (Enseignement pour adultes, anciennement Enseignement de promotion sociale ; les identifiants EPROM gardent l'ancien nom), qui couvrent les formations, les organisations et les documents administratifs, et les services SEPS (registre des étudiants, inscriptions).

Il sert aux écoles et aux logiciels de gestion scolaire pour dialoguer par programme avec le back-office officiel d'ETNIC : lister les formations offertes, créer ou mettre à jour l'« organisation » d'une formation pour une année scolaire donnée, remplir les trois documents administratifs (Document 1 : population ; Document 2 : périodes d'activités et interventions extérieures ; Document 3 : attributions des enseignants) et, par SEPS, rechercher et enregistrer des étudiants et leurs inscriptions.

- Dépôt : https://github.com/Lapin-Blanc/pyetnic
- Auteur : Fabien Toune (https://github.com/Lapin-Blanc)
- Python ≥ 3.10 (matrice de CI 3.10-3.14 ; développement sur 3.12+)

## Services ETNIC couverts

| Clé de configuration | Service ETNIC | Version du WSDL | Authentification |
|---|---|---|---|
| `LISTE_FORMATIONS` | EPROMFormationsListe | v2 | UsernameToken |
| `ORGANISATION` | EPROMFormationOrganisation | v8 | UsernameToken |
| `DOCUMENT1` | EPROMFormationDocument1 | v1 | UsernameToken |
| `DOCUMENT1D` | EPROMFormationDocument1D (droits d'inscription) | v1 | UsernameToken |
| `DOCUMENT2` | EPROMFormationDocument2 | v1 | UsernameToken |
| `DOCUMENT3` | EPROMFormationDocument3 | v1 | UsernameToken |
| `SEPS_RECHERCHE_ETUDIANTS` | SEPSRechercheEtudiants | v1 | X509 PFX |
| `SEPS_ENREGISTRER_ETUDIANT` | SEPSEnregistrerEtudiant | v1 | X509 PFX |
| `SEPS_ENREGISTRER_INSCRIPTION` | SEPSEnregistrerInscription | v1 | X509 PFX |
| `SEPS_RECHERCHE_INSCRIPTIONS` | SEPSRechercheInscriptions | v1 | X509 PFX |
| `SEPS_NOTIFICATIONS` | SEPSNotifications | v1 (catalogue 1.0.8) | X509 PFX |

### Opérations EPROM

**FormationsListe (v2)**
- `ListerFormationsOrganisables` → `lister_formations_organisables()`
- `ListerFormations` → `lister_formations()`

**Organisation (v8)**
- `LireOrganisation` → `lire_organisation(org_id)`
- `CreerOrganisation` → `creer_organisation(...)`
- `ModifierOrganisation` → `modifier_organisation(org)`
- `SupprimerOrganisation` → `supprimer_organisation(org_id)`

> Pas d'opération `ApprouverOrganisation` dans ce WSDL : l'approbation revient à l'inspection.
> La v7 a ajouté `reorientation7TP` (booléen facultatif) à Creer/Modifier/Lire ; la v8 ajoute `BESAeSI`.

**Document1 (v1)**
- `LireDocument1` → `lire_document_1(org_id)`
- `ModifierDocument1` → `modifier_document_1(org_id, population_liste?)`
- `ApprouverDocument1` → `approuver_document_1(org_id, population_liste)` (obligatoire depuis 0.3.0 : erreur 20104 sans elle ; `Doc1PopulationListSave.from_document(doc)`)

**Document1D (v1), droits d'inscription**
- `LireDocument1D` → `lire_document_1d(org_id)`
- `ModifierDocument1D` → `modifier_document_1d(org_id, droit_inscription_liste)`
- `ApprouverDocument1D` → `approuver_document_1d(org_id, droit_inscription_liste)`

**Document2 (v1)**
- `LireDocument2` → `lire_document_2(org_id)`
- `ModifierDocument2` → `modifier_document_2(org_id, activite_enseignement_liste?, intervention_exterieure_liste?)`

> Il n'y a pas d'`ApprouverDocument2` : l'administration approuve le Doc 2 (indicateur `swAppD2`).
> Le travail de l'école sur le Doc 2 s'arrête à `modifier_document_2`.

**Document3 (v1)**
- `LireDocument3` → `lire_document_3(org_id)`
- `ModifierDocument3` → `modifier_document_3(org_id, activite_liste)` (remplace la liste des enseignants de chaque branche envoyée)
- `ajouter_attributions_document_3(org_id, activite_liste)` : lit, puis écrit chaque branche envoyée avec ses lignes actuelles suivies des nouvelles

### Opérations SEPS

**RechercheEtudiants (v1)**
- `lireEtudiant` → `lire_etudiant(cf_num, from_date?)`
- `rechercherEtudiants` → `rechercher_etudiants(niss? | nom, prenom?, date_naissance?, sexe?, force_rn_flag?)`

> La mutation de NISS (code d'erreur 30401) lève `NissMutationError(ancien_niss, nouveau_niss)` depuis `rechercher_etudiants`.

> **Refus (toute opération SEPS).** `success=false` est un refus, que son code arrive en
> `error` ou en `warning` : la production a répondu à `enregistrerInscription` par le seul
> avertissement 30101 (2026-11-10). SEPS lève toujours une sous-classe de `SepsEtnicError`
> choisie d'après le code (voir la table des erreurs) ; les lectures rendent `None` / `[]` sur
> leurs codes « rien trouvé » (`lireEtudiant`, `rechercherEtudiants` : 30110, 30115 ;
> `rechercherInscriptions` : 30102, 30103). Un `success=false` qui ne porte que l'info 200 ou
> 201 est un succès (l'exemple `modifierEtudiant` du manuel).

**EnregistrerEtudiant (v1)**
- `enregistrerEtudiant` → `enregistrer_etudiant(mode_enregistrement, etudiant_details, double_flag?, create_bis_flag?)`
- `modifierEtudiant` → `modifier_etudiant(cf_num, etudiant_details)` (la fiche complète : un champ facultatif omis est effacé)
- `mettre_a_jour_etudiant(cf_num, changements)` : lit `cfwbDetails`, applique les champs donnés, envoie la fiche complète (#47)

> `mode_enregistrement` : `"NISS"` ou `"DETAILS"` (`ModeEnregistrement`) ; `sexe` : `M`, `F` ou `X` (`Sexe`).
> Types d'écriture : `EtudiantDetailsSave`, `SepsNaissanceSave`, `SepsAdresseSave`.
> Rendent `EnregistrerEtudiantResult` / `ModifierEtudiantResult` : l'étudiant tel que le serveur
> le renvoie, `code` et `messages` (version du service exclue). `cree` est le code 201, un
> nouveau numéro CF (production, mode NISS, 2026-11-24 : info 201 « L'étudiant est sauvé ») ;
> `fusionne` est le code 200, rattachement à une fiche existante de l'établissement, qui garde
> son CF (manuel 2.3). `bis_cree` lit `bisCreated` (`O` / `N`), un champ du contrat de
> production.

**RechercheInscriptions (v1)**
- `rechercherInscriptions` → `rechercher_inscriptions(annee_scolaire?, etab_id?, date_requete?, cf_num?, no_administratif?, no_organisation?)`

**Notifications (v1)**
- `lireNotifications` -> `lire_notifications(etab_id, date_debut)` -> `List[SepsNotification]`

> Les changements d'identité des étudiants de l'établissement depuis `date_debut` (inclus) :
> code 02 sexe, 04 nom, 05 adresse, 06 nationalité, 07 NISS, 08 statut (`CodeNotification`).
> 30105 (aucune trouvée) donne `[]`. L'authentification est X509, comme pour les autres
> services SEPS : le catalogue annonce un profil UsernameToken, mais la production refuse les
> identifiants EPROM (SECU-1101) et accepte le certificat (2026-11-24). Le code 08, ajouté par
> le manuel 2.3, arrive sans `description` : le contrat n'en a pas pour lui (2026-11-24). Une
> `date_debut` dans le futur répond `success=true` avec 30050 et 30105 : `[]`, les deux codes
> journalisés (2026-11-24).

**EnregistrerInscription (v1)**
- `enregistrerInscription` → `enregistrer_inscription(inscription_input_data)`
- `modifierInscription` → `modifier_inscription(inscription_input_data)` (l'inscription complète : un champ facultatif omis est effacé, vérifié en production le 2026-11-25)
- `mettre_a_jour_inscription(cf_num, annee_scolaire, etab_id, no_administratif, no_organisation, ...)` : retrouve l'inscription, applique les changements donnés, l'envoie complète (#47) ; elle ne peut garder ni `regulier3` ni `ajournement1Session`, qu'aucune lecture ne rend

> Les deux rendent `InscriptionResult` : l'inscription telle que le serveur la renvoie, `code` et `messages`.
> `plus_de_4_ue` signale 30051 (« Ok création mais inscrit dans plus de 4 UEs », un succès).
> L'exemple réussi d'`enregistrerInscription` du manuel ne porte aucun message : `code` vaut
> alors `None`.

> Types d'écriture : `InscriptionInputDataSave`, `InscriptionInputSave`, `SepsUESave`, `SepsSpecificiteSave`.
> Champs requis d'`InscriptionInputDataSave` : `cfNum`, `idEtab`, `idImplantation`, `codePostalLieuCours`, `inscription`.
> Champs requis d'`InscriptionInputSave` : `dateInscription`, `statut`.
> L'élément d'entrée de l'inscription est typé `SpecificiteDataType`, qui porte `regulier1` /
> `regulier5` ; le XSD du catalogue définissait aussi un `SpecificiteDataInputType` sans eux,
> utilisé par aucun élément, que le contrat de production n'a plus. `SepsSpecificiteSave` suit
> `SpecificiteDataType`.
> Champs du contrat de production (#22) : `regulier3` (accepté seulement par
> l'`enregistrerInscription` de la production : `rechercherInscriptions` et TQ ne le connaissent
> pas encore, 2026-11-24), `montant` sur les deux droits, `InscriptionInputSave.fse` (vrai par
> défaut côté serveur : champs FSE requis quand l'UE est FSE et l'étudiant régulier au 1/10 ;
> faux les assouplit), `pourcentageAttribue` de la sanction, `codeSectionFlag`, `codeSection`,
> `point` (épreuves intégrées) et `ajournement1Session` ; `codeSanction` est facultatif. Côté
> lecture : `Inscription.audit` (`SepsAudit`), `Etudiant.bisCreated`.

## Authentification

Deux schémas d'authentification coexistent :

- **EPROM - WSSE UsernameToken.** Identifiants tirés de `.env` (`DEV_USERNAME` / `DEV_PASSWORD` ou `PROD_USERNAME` / `PROD_PASSWORD` selon `ENV`), lus par `Config.USERNAME` et `Config.PASSWORD`. Disponible en dev (`ws-tq.etnic.be`) comme en prod (`ws.etnic.be`).
- **SEPS - X509 BinarySignature.** Un fichier PFX (chemin dans `Config.SEPS_PFX_PATH`) est chargé par `cryptography` (extra `[seps]`), extrait en mémoire (aucune écriture sur disque) et sert à signer les enveloppes SOAP sortantes par un plugin `_EtnicBinarySignature` (sous-classe de `MemorySignature` de zeep). La signature des réponses n'est volontairement pas vérifiée, car l'autorité de certification d'ETNIC n'est pas distribuée publiquement. SEPS fonctionne **en production seulement** (`ws.etnic.be`) : les points d'accès de dev le refusent (`SECU-0102` le 2026-11-24, `SECU-0104` plus tôt), car le certificat de production n'est pas enregistré sur TQ. Dépendances : `cryptography` (obligatoire) + `xmlsec` (facultatif, extra `pip install pyetnic[seps]`).

### Points d'accès

Chaque service est appelé sur la passerelle d'ETNIC, à l'adresse qu'annonce le catalogue SOA
(`tools/refresh_contracts.py` signale toute différence) :

- EPROM : `https://ws{-tq}.etnic.be/eprom/...` (Organisation v8 : `.../eprom/formation/organisation/v8`)
- SEPS (prod seulement) : `https://ws.etnic.be/seps/...`

Les certificats TLS sont vérifiés dans les deux environnements (`Config.get_verify_ssl()` vaut
toujours vrai depuis 0.3.0). Les anciens hôtes EPROM `services-web(.tq).etnic.be:11443`,
utilisés jusqu'à 0.2, demandaient de couper la vérification sur TQ.

## Workflow métier

```
Doc A  creer_organisation                     -> "Encodé école"
       l'administration l'approuve            -> "Approuvé" (aucune opération côté école)

Doc 1  modifier_document_1 (population), puis approuver_document_1 -> swAppPopD1 = True
       l'approbation doit renvoyer la population telle que lue (erreur 20104 sinon)

Doc 1D lisible une fois le Doc A approuvé (erreur 20101 avant, production 2026-11-24)
       modifier_document_1d (nbEleves5ieme), puis approuver_document_1d avec la
       population telle que lue -> swAppPopD1D = True (erreur 20104 si elle diffère) ;
       ensuite les droits (mtDroitsInscription, erreur 20112 avant l'approbation) ;
       l'administration approuve (swAppD1D), les écritures suivantes sont refusées (1530)

Doc 2  existe une fois la population du Doc 1 validée (erreur 20103 avant)
       modifier_document_2 : le travail de l'école s'arrête là ; sa première écriture
       passe le statut à "Encodé école" (testé sur TQ, 2026-11-10)
       l'administration approuve le Doc 1 et le Doc 2 ensemble (swAppD1 + swAppD2) ;
       les écritures suivantes sont refusées (erreur 1530)

Doc 3  accessible une fois le Doc A et le Doc 2 approuvés (erreur 20102 sinon)
       modifier_document_3 : pas d'indicateur d'approbation, l'école ne fait qu'encoder
```

Notes :

- Il n'y a pas d'opération `ApprouverOrganisation` côté école : l'approbation relève de l'inspection.
- Dans l'environnement de test (TQ), les organisations créées restent « Encodé école » jusqu'à une action manuelle de l'inspection : leurs documents sont donc inaccessibles. On peut utiliser à la place des organisations d'années scolaires passées dont le Doc A est déjà approuvé dans les données de test : sur elles, l'encodage et la validation du Doc 1 et les écritures du Doc 2 fonctionnent (testé sur TQ, 2026-11-10).

### SEPS : inscrire un étudiant

Une inscription demande le `cfNum` de l'étudiant. Ne jamais appeler `enregistrer_inscription`
sans lui : résoudre d'abord l'identité, dans cet ordre.

```
A) cfNum connu ?                      -> inscrire (D)
B) NISS connu ? rechercher_etudiants(niss=...)
     trouvé dans SEPS                 -> inscrire (D)
     trouvé à la BCED seulement       -> enregistrer_etudiant(mode "NISS") -> inscrire (D)
     pas trouvé                       -> C
C) rechercher_etudiants(nom, prenom, date_naissance, sexe)
     trouvé dans SEPS                 -> inscrire (D)
     trouvé à la BCED seulement       -> enregistrer_etudiant(mode "NISS") -> inscrire (D)
     pas trouvé                       -> enregistrer_etudiant(mode "DETAILS") -> inscrire (D)
D) enregistrer_inscription(cfNum + données de l'UE)
```

## Règles métier critiques

### `implId` ne doit JAMAIS figurer dans les requêtes Lire/Modifier/Supprimer

`OrganisationReqIdCT` (requête) n'a que 4 champs : `anneeScolaire`, `etabId`, `numAdmFormation`, `numOrganisation`.
`OrganisationResIdCT` (réponse du serveur) contient en plus `implId`.
Seule `CreerOrganisation` accepte `implId` dans son `id`.

Tous les services construisent l'identifiant de requête avec `organisation_request_id()` (`services/_helpers.py`), qui laisse `implId` de côté. **Ne jamais** utiliser directement `dataclasses.asdict(organisation_id)` : cela inclurait `implId=None`, que le serveur refuserait.

### L'accès aux documents suit le workflow

- Docs 1/2/3 inaccessibles tant que l'organisation est « Encodé école » (Doc 1 : erreur 20101).
- Doc 2 inaccessible (erreur 20103) tant que la population du Doc 1 n'est pas validée (`swAppPopD1`).
- Doc 3 inaccessible (erreur 20102) tant que le Doc A (l'organisation) et le Doc 2 ne sont pas approuvés.
- Les méthodes `_parse_*_response` doivent se prémunir contre `response=None` dans le corps SOAP sérialisé et lever l'exception typée (`signal_business_error`) quand le document ne peut pas être lu : depuis 1.0, aucune ne rend `None`.

### Types d'écriture et de lecture

Pour chaque document, il existe des dataclasses « Save » (envoyées au serveur, avec le seul sous-ensemble modifiable des champs) et des dataclasses « de lecture » (reçues du serveur). Ne pas les mélanger. Exemple : `Doc1PopulationLine` et `Doc1PopulationLineSave`.

### Champs requis de `Doc3ActiviteDetailSave`

```python
@dataclass
class Doc3ActiviteDetailSave:
    coNumBranche: int              # requis (le XSD n'a pas minOccurs="0")
    noAnneeEtude: str              # requis
    enseignantListe: Doc3EnseignantListSave  # requis
```

## Modèle de données

Carte générale des entités ; les définitions qui font foi sont dans `pyetnic/services/models.py`.

**Types communs.** `StatutDocument`, `OrganisationId`, `OrganisationApercu`, `Organisation`, `Formation`, `FormationsListeResult`.

**Hiérarchie des organisations.**

```
OrganisationApercu     ← rendu par lister_formations() (OrganisationApercuCT)
    id, dateDebut, dateFin
    statutDocumentOrganisation        (StatutDocument | None)
    statutDocumentPopulationPeriodes  (StatutDocument | None) - Doc 1 et Doc 2 ensemble
    statutDocumentDroitsInscription   (StatutDocument | None)
    statutDocumentAttributions        (StatutDocument | None) - Doc 3

Organisation(OrganisationApercu) ← rendu par lire_organisation() (FormationOrganisationCT)
    + nombreSemaineFormation, organisationPeriodesSupplOuEPT, ...
    (statutDocumentPopulationPeriodes etc. valent toujours None ici : ils ne font pas partie de FormationOrganisationCT)
```

**Document 1.** `Doc1PopulationLine`, `Doc1PopulationList`, `Doc1PopulationLineSave`, `Doc1PopulationListSave`, `FormationDocument1`.

**Document 2.** `Doc2Activite*`, `Doc2PeriodeExt*`, `Doc2InterventionExt*` (variantes de lecture et d'écriture), `FormationDocument2`.

**Document 3.** `Doc3EnseignantDetail`, `Doc3EnseignantList`, `Doc3ActiviteDetail`, `Doc3ActiviteListe` (lecture) et leurs pendants `Doc3*Save`, `FormationDocument3`.

**Étudiants SEPS.** `SepsLocalite`, `SepsAdresse`, `SepsNaissance`, `SepsDeces`, `EtudiantDetails`, `Etudiant` ; variantes d'écriture `SepsNaissanceSave`, `SepsAdresseSave`, `EtudiantDetailsSave`.

**Inscriptions SEPS (lecture).** `SepsUE`, `SepsLieuCours`, `SepsDroitInscription`, `SepsExempteDroitInscription`, `SepsDroitInscriptionSpecifique`, `SepsExempteDroitInscriptionSpec`, `SepsAdmission`, `SepsSanction`, `SepsSpecificite`, `Inscription`.

**Inscriptions SEPS (écriture).** `SepsUESave`, `SepsSpecificiteSave`, `InscriptionInputSave`, `InscriptionInputDataSave`. (Il n'existe pas de variante `*Save` pour `SepsDroitInscription` / `SepsAdmission` / `SepsSanction` : ce sont des modèles en lecture seule.)

## Codes d'erreur

| Code | Sens |
|---|---|
| 1574 | Doc 3 : le total des périodes attribuées dépasse les périodes organisées. Le plafond est celui des périodes **réelles** du Doc 2 une fois remplies, pas des périodes prévues. Les lignes qui portent un `coDispo` ne comptent pas dans le total (observé en production, 2026-09). Le `$1` du message annonçait 72,00 pour 80 périodes envoyées sans `coDispo` (observé une fois, 2026-09-22, inexpliqué). `EtnicValidationError`, comme 1538, 1575 et 1576. |
| 20101 | `LireDocument1` et `LireDocument1D` avant l'approbation du Doc A. Texte du serveur : « Le "Doc A" doit être approuvé pour pouvoir accéder au document suivant » (testé sur TQ, 2026-11-10 ; Doc 1D observé en production, 2026-11-24). `EtnicDocumentNotAccessibleError`. |
| 20102 | Document 3 inaccessible tant que le Doc A (l'organisation) et le Doc 2 ne sont pas approuvés. Texte du serveur : « Les "Doc A" et "Doc 2" doivent être approuvés pour pouvoir accéder au "Doc 3" » (observé sur TQ et en production, 2026-11-29). `EtnicDocumentNotAccessibleError`. |
| 20103 | `LireDocument2` avant la validation de la population du Doc 1. Texte du serveur : « Le "Doc 1" doit être approuvé pour pouvoir accéder au document suivant » ; la validation de l'école (`swAppPopD1`) suffit, `swAppD1` peut encore être faux (testé sur TQ, 2026-11-10). `EtnicDocumentNotAccessibleError`. |
| 20104 | Approbation du Doc 1 ou du Doc 1D refusée : les valeurs envoyées diffèrent de celles enregistrées, ou aucune n'a été envoyée. Renvoyer les lignes qui viennent d'être lues. `EtnicConcurrencyError`. |
| 20112 | Doc 1D : droit (`mtDroitsInscription`) écrit avant l'approbation de la population (testé sur TQ, 2026-11-24 ; le manuel le numérote 1546). `EtnicDocumentNotAccessibleError`. |
| 1545 | « Document déjà approuvé » pour les Documents 1 et 1D (`EtnicAlreadyApprovedError`), mais « Vous ne pouvez pas créer une 5ième intervention extérieure » pour le Document 2 (`EtnicValidationError`) : l'aiguillage tient compte du service. |
| 20108 | Doc 3 : « Le numéro de matricule d'enseignement n°$1 est incorrect ». Rendu aussi pour un matricule bien formé quand l'enseignant n'est pas (encore) dans le référentiel des enseignants d'EPROM, alimenté hors de ces services ; la même requête passe une fois le référentiel à jour (observé en production : refusée le 2026-09-21, acceptée le 2026-09-22). Une écriture refusée en 20108 ne laisse rien derrière elle (observé deux fois sur des documents vierges). `EtnicValidationError`, comme 20109 (code de disponibilité) et 20110 (statut). |
| 30100, 30101 | SEPS : UE inconnue (`SepsUEInconnueError`). 30101 est arrivé en avertissement 18 minutes après la déclaration de l'organisation dans EPROM (production, 2026-11-10) : SEPS reçoit les organisations avec un délai. Des inscriptions sur des organisations dont le Doc A n'était pas encore approuvé ont été acceptées (production, 2026-09-30, approbation le 2026-10-23). |
| 30011, 30120 | SEPS : aucun étudiant pour ce CF / aucune personne pour ce NISS au registre national (`SepsEtudiantInconnuError`). |
| 30200 | SEPS : l'étudiant est déjà inscrit à cette UE (`SepsInscriptionExisteError`). |
| 30201 | SEPS : l'étudiant existe déjà (`SepsEtudiantExisteError`, le numéro CF tiré de la description dans `cf_num`). |
| 30202, 30203, 30204 | SEPS : doublons possibles (`SepsDoublonsError`, les numéros CF dans `cf_nums`, le NISS dans `niss`). |
| 30401 | Mutation de NISS : un ancien NISS a été remplacé par un nouveau. Levée en `NissMutationError(ancien_niss, nouveau_niss)` par `rechercher_etudiants` de SEPS. |
| 30443 | SEPS : rien à modifier (`SepsAucuneModificationError`), en erreur ou en info. |
| 30501, 30503 | SEPS : trop de résultats (`TropDeResultatsError`). |
| 30502 | SEPS : erreur à l'appel de la BCED (registre national). `rechercherEtudiants` par nom la rend, en erreur, pour une personne introuvable partout : « Une erreur s'est produite dans le processus, veuillez réessayer plus tard » (production, 2026-11-24, trois requêtes). Levée en `SepsEtnicError` de base, pas changée en résultat vide : le code couvre aussi les vraies pannes de la BCED. |
| 30550 | SEPS : authentification (`SepsAuthError`). |
| autres 300xx SEPS | `SepsValidationError` pour les codes BAD_REQUEST du manuel, `SepsNotFoundError` pour NOT_FOUND, la `SepsEtnicError` de base sinon. |
| SECU-0102 / SECU-0104 | Appel SEPS sur TQ avec le certificat de production : refusé. TQ a répondu `SECU-0102` (aucune information de sécurité reçue) le 2026-11-24 ; `SECU-0104` (X509 rejeté par le LDAP) avait été consigné plus tôt pour le même appel. SEPS n'est utilisable qu'en production. |

TODO : compléter cette section à mesure que de nouveaux codes d'erreur sont rencontrés et traités.

## Configuration de l'environnement

Le fichier `.env` est chargé à la demande, au premier accès à un attribut de `Config`. `import pyetnic` n'a aucun effet de bord.

Clés courantes :

- `ENV` - `dev` (TQ) ou `prod` ; détermine les points d'accès.
- `DEV_USERNAME`, `DEV_PASSWORD`, `PROD_USERNAME`, `PROD_PASSWORD` - identifiants WSSE d'EPROM, choisis selon `ENV` (`Config.USERNAME`, `Config.PASSWORD`).
- `DEFAULT_ETABID`, `DEFAULT_IMPLID`, `DEFAULT_SCHOOLYEAR` - valeurs par défaut de `Config.ETAB_ID`, `Config.IMPL_ID` et `Config.ANNEE_SCOLAIRE` ; sans `DEFAULT_ETABID`, les tests d'intégration font `pytest.skip()`.
- `SEPS_PFX_PATH` - chemin du fichier PFX X509 (relatif au répertoire courant, résolu par `os.path.abspath`).
- `SEPS_PFX_PASSWORD` - phrase de passe du PFX.
- `PYETNIC_POOL_MAXSIZE` (`Config.POOL_MAXSIZE`) - connexions que garde le pool HTTP de chaque
  service (non défini : les 10 de requests) ; le relever au-dessus du nombre de threads qui
  appellent un même service à la fois (voir « Appels concurrents » dans `docs/ARCHITECTURE.md`).

Surcharge par programme (par exemple depuis un module de réglages Django) :

```python
from pyetnic.config import Config
Config.ENV = "prod"
Config.USERNAME = "my_user"
Config.PASSWORD = "my_pass"
# → pris en compte au prochain appel SOAP
```

`Config._reset()` réinitialise les surcharges et l'état du chargement de `.env` (utilisé par les tests).

## Environnement de test

- Serveur EPROM : `ws-tq.etnic.be` (`ENV=dev`). SEPS n'a pas d'environnement de test
  utilisable : il ne tourne qu'en production (TQ refuse le certificat de production, `SECU-0102` / `SECU-0104`).
- Les organisations créées là-bas restent « Encodé école » : les documents 1, 2 et 3 sont
  inaccessibles sur une organisation neuve. Les années scolaires passées, aux organisations
  approuvées, sont le seul moyen d'exercer les documents : sur les organisations 2025-2026
  dont le Doc A est approuvé, l'encodage et la validation du Doc 1 et les écritures du Doc 2
  fonctionnent (testé le 2026-11-10). Une validation du Doc 1 ne peut pas être annulée.
- Pour trancher une valeur non documentée du protocole, sonder empiriquement : créer une
  organisation sur TQ, la relire, puis la supprimer. L'erreur `30004` et les codes-lettres des
  types d'intervention extérieure ont été établis ainsi.
- Les tests d'intégration lisent l'établissement dans `DEFAULT_ETABID` et sont ignorés sans lui.

## Vérification contre les XSD

Avant d'implémenter ou de modifier un service, toujours consulter les WSDL/XSD de
`pyetnic/resources/` (chaque service a son propre dossier, par exemple
`pyetnic/resources/EPROM_Document_3_1.0/xsd/`). Vérifier :

1. **Champs requis** : les éléments sans `minOccurs="0"` ne doivent PAS être `Optional` dans
   la dataclass (pas de valeur par défaut).
2. **Champs facultatifs** : les éléments avec `minOccurs="0"` sont `Optional[T] = None`.
3. **`OrganisationReqIdCT` et `OrganisationResIdCT`** : l'identifiant de requête a 4 champs
   (pas d'`implId`) ; l'identifiant de réponse ajoute `implId`. Ne jamais envoyer `implId`
   dans Lire/Modifier/Supprimer.
4. **Noms exacts des éléments** : les noms d'attributs Python gardent tel quel le camelCase
   du XSD (par exemple `activiteListe`, pas `activiteList`).

Les noms de classes Python reprennent exactement les noms de types du XSD (par exemple
`Doc2ActiviteEnseignementLine` ← `Doc2ActiviteEnseignementLineCT`). Les paramètres des
méthodes sont en `snake_case`, même si les champs SOAP sont en `camelCase`.

```bash
# Lire le WSDL d'un service et le XSD correspondant :
cat "pyetnic/resources/EPROM_Document_3_1.0/EpromFormationDocument3Service_external_v1.wsdl"
cat "pyetnic/resources/EPROM_Document_3_1.0/xsd/EpromFormationDocument3Messages_external_v1.xsd"
```
