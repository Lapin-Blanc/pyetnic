# pyetnic - Architecture

Ce document consigne les décisions d'architecture de la bibliothèque. Pour les règles métier
et les contrats ETNIC, voir `docs/SPEC.md`. Les identifiants d'audit (`D1`, `D6`...) et les
numéros de sprint cités plus bas se résolvent dans l'étiquette `refactoring-records` : voir
« Historique » dans `docs/SOURCES.md`.

## Couches

```
config → soap_client → services → espaces de noms publics (eprom, seps)
```

- `config.py` - `Config` paresseuse (identifiants de connexion, points d'accès, environnement).
- `soap_client.py` - `SoapClientManager` (un client zeep par service, authentification WSSE/X509).
- `services/` - classes de service internes et dataclasses (`models.py`). Jamais importés directement.
- `eprom/`, `seps/` - espaces de noms publics qui réexportent l'API stable.

## Périmètre

pyetnic est une **couche fidèle au contrat**, pas une couche métier. Sa documentation
(`specs/`, `docs/SPEC.md`) accumule la *connaissance* métier, mais son code ne doit pas
implémenter de *logique* métier. Décision consignée le 2026-06-11, après les premiers essais
en production à grande échelle.

**Critère :** le code de pyetnic ne change que lorsque le *contrat* ETNIC change (WSDL, XSD,
codes d'erreur, nomenclatures). Si une *circulaire* change et que pyetnic doit changer, la
logique métier a atterri au mauvais endroit.

Dans le périmètre (fidélité au contrat) :

- Des modèles typés qui reflètent les contrats XSD (séparation lecture/écriture comprise).
- La hiérarchie d'exceptions typées qui traduit les codes d'erreur ETNIC (par exemple `20030`,
  `20028`) : les codes d'erreur font partie du protocole, pas d'une politique.
- Les énumérations des nomenclatures (les ensembles de valeurs du protocole).
- Les transformations qui sécurisent l'envoi (retrait des `None`, D2) et les pièges de forme
  des requêtes (`implId`, D5).
- La documentation des règles métier appliquées par le serveur, dans les docstrings et
  `specs/` (par exemple la limite d'anticipation de 4 mois, la sémantique de liaison des
  organisations sur deux années scolaires).

Hors périmètre (relève des applications construites au-dessus, par exemple une application
Django de gestion d'école) :

- **La pré-validation côté client qui double les règles du serveur** (par exemple refuser une
  date de début à plus de 4 mois avant l'appel). Les règles changent au gré des circulaires ;
  le serveur fait autorité. pyetnic remonte le verdict du serveur sous forme d'exception typée
  au lieu de le prédire.
- **L'orchestration du workflow** (par exemple décider quelles organisations ouvrir à partir
  d'un horaire de l'inspection, retrouver la tête d'une UE sur deux années scolaires et en
  recopier les dates).
- **Les calculs dérivés** que les services n'exposent pas (dixièmes, dotation/encadrement : le
  matériel réglementaire de référence vit avec les projets consommateurs, pas dans ce dépôt).
- **Les aides de confort qui décident** : une aide peut composer des lectures et remplir des
  exigences du protocole, jamais encoder des seuils réglementaires ni fabriquer des décisions.

## Décisions clés

### Config paresseuse par métaclasse (Sprint 0)
`Config` utilise une métaclasse `_ConfigMeta` : ses attributs se résolvent à l'*accès*, pas à
l'import. `__getattr__` consulte d'abord les valeurs fixées par programme, puis charge `.env` à
la demande, puis lit `os.environ`. Un intégrateur (Django par exemple) peut ainsi écrire
`Config.USERNAME = ...` avant le premier appel SOAP sans toucher à `os.environ`. `import
pyetnic` n'a aucun effet de bord. Le chargeur de `.env` réessaie en cp1252 quand le décodage
UTF-8 échoue : les fichiers `.env` édités sous Windows arrivent souvent dans cet encodage.

### Gestionnaire de clients SOAP et clé du cache (Sprint 1)
`SoapClientManager` garde en cache un client zeep par tuple `(service_name, ENV, USERNAME,
SEPS_PFX_PATH, empreinte des secrets, POOL_MAXSIZE)` : un changement d'environnement,
d'identifiants ou de taille de pool en cours d'exécution donne un nouveau client plutôt qu'un
client périmé (audit D1 ; `POOL_MAXSIZE` depuis #64 ; les mots de passe depuis #53). Les mots
de passe eux-mêmes restent hors de la clé : elle porte une empreinte HMAC-SHA256 de `PASSWORD`
et de `SEPS_PFX_PASSWORD` sous une clé tirée au hasard pour chaque processus, de sorte qu'une
empreinte divulguée ne peut pas être confrontée à une liste de mots de passe.
`pyetnic.reset_clients()` (la face publique de `reset_cache()`) oublie tous les clients, pour
les tests ou un certificat SEPS renouvelé au même chemin. `call_service()` rend
`serialize_object(result, dict)` sous une forme fixe : `{header: {requestId}, body: {success,
messages: {error/warning/info}, response}}`.

### Modèles de lecture et d'écriture séparés
Chaque document a des dataclasses distinctes selon le sens du XSD : les types de lecture
(reçus, tous les champs) et les types `*Save` (envoyés, le seul sous-ensemble modifiable). Ils
ne sont volontairement pas fusionnés : ils correspondent à des contrats XSD distincts (par
exemple `Doc1PopulationLine` et `Doc1PopulationLineSave`).

### Deux espaces de noms : eprom et seps
Deux espaces de noms publics, d'authentification et de maturité différentes : `eprom` (WSSE
UsernameToken, dev et prod) et `seps` (X509 PFX, prod seulement). Ils ont évolué séparément ;
SEPS a inauguré les exceptions typées.

### Un seul mode d'erreur : lever (Sprint 1, par défaut en 0.3.0, seul mode depuis 1.0)
Les services EPROM lèvent la hiérarchie typée (`EtnicError` ...) sur un refus du serveur,
comme SEPS : c'est le comportement par défaut depuis 0.3.0 (#35), le seul depuis 1.0. Le mode
permissif de 0.3 (`permissive_errors()`, `Config.RAISE_ON_ERROR = False`, une `ContextVar`),
qui rendait `None` ou un résultat à `success=False`, a disparu ; `strict_errors()` reste, sans
effet. Une fonction rend son modèle ou lève : son type de retour n'a pas d'`Optional`.
`signal_business_error()` centralise la levée, pour que chaque `_parse_*_response` reste court
et uniforme, et oriente chaque code vers sa classe en tenant compte du service (`1545` ne veut
pas dire la même chose pour les Documents 1 et 2).

### Appels concurrents (#64)
Toute fonction de `pyetnic.eprom`, en lecture comme en écriture, peut être appelée par
plusieurs threads à la fois (pyetnic-mcp lit les documents d'une année scolaire huit à la
fois). Ce qu'un appel garde pour lui, et ce que les threads partagent :

- **Par appel** : l'identifiant de requête, la requête et sa réponse, et les échecs de
  conversion que zeep signale en analysant cette réponse (`_conversion_failures`, une
  `ContextVar` posée pour la durée de l'appel ; le filtre de log qui les recueille s'exécute
  dans le thread qui journalise).
- **Partagé** : les singletons de service, qui ne contiennent que leur gestionnaire de
  clients, et, par service et par clé de cache, un client zeep avec sa `requests.Session` et le
  pool de connexions d'urllib3. zeep 4.3 construit une nouvelle enveloppe à chaque appel, garde
  ses réglages propres à l'appel dans un `threading.local` et ne met en cache que des calculs
  purs sur ses types XSD (`functools.cached_property` : calculés deux fois au pire) ;
  `UsernameToken` sans condensé (digest) ne garde aucun état ; le pool d'urllib3 est sûr entre
  threads. Toutes les connexions HTTPS partagent un seul `SSLContext` (section suivante) :
  OpenSSL permet à plusieurs threads d'ouvrir en même temps des connexions sur un même
  contexte, et urllib3 n'y écrit que des réglages qu'il contient déjà (`verify_mode`, ALPN).
- **Construit une fois** : `_initialize_client` consulte le cache, prend `_cache_lock` si le
  client manque et vérifie à nouveau, de sorte que des premiers appels concurrents d'un service
  construisent un seul client (jusqu'à 0.3.0b5, chacun construisait le sien et tous sauf un
  étaient jetés). Le verrou n'est pris que si le client manque : un appel sur un client déjà
  construit n'attend jamais. C'est un seul verrou pour tous les services, car une construction
  sollicite le processeur (analyse du WSDL) et, sous le GIL, deux constructions côte à côte
  n'iraient pas plus vite. `reset_cache()` prend le même verrou : un client encore en
  construction au moment de l'appel n'y survit pas ; un appel qui tient déjà un client va au
  bout avec lui.

Non couvert :

- Modifier `Config` pendant que des appels sont en cours. `Config` vaut pour tout le
  processus, est lue à chaque appel (la clé du cache) et à la construction d'un client :
  configurer avant de lancer les threads.
- Des écritures concurrentes sur une même organisation : rien ne les sérialise, et
  `ajouter_attributions_document_3` lit avant d'écrire, si bien que deux appels concurrents sur
  une même organisation peuvent perdre les attributions de l'un d'eux.
- SEPS : le même chemin, plus la signature X509 (xmlsec), qu'aucun test n'exécute depuis
  plusieurs threads.

`tests/regression/test_thread_safety.py` garantit ce comportement : 8 threads lisent le
Document 3 par la fonction publique, le vrai `SoapClientManager` et le vrai client zeep, avec
un faux transport qui retient chaque appel d'un tour jusqu'à ce que tous soient arrivés ;
chaque appel reçoit sa propre réponse, son propre identifiant de requête et ses propres échecs
de conversion. Avec un chargement du WSDL ralenti, 8 premiers appels simultanés construisent
un seul client, avant et après `reset_cache()`, et une construction en cours ne survit pas à
une réinitialisation.

### Un contexte TLS par processus, un pool de connexions par client (#64)
requests (de 2.32 à 2.34 au moins) laisse urllib3 construire un `SSLContext` pour chaque
nouvelle connexion et y charger le paquet de certificats d'autorité de requests (celui de
certifi) : 0,3 s de CPU par connexion avec OpenSSL 3.0 (290 ms mesurées sous Windows,
Python 3.13), alors qu'une poignée de main TLS 1.3 avec `ws-tq.etnic.be` sur un contexte prêt
prend 30 à 60 ms et presque pas de CPU. Le coût, c'était le contexte.

`_SharedTLSContextAdapter`, monté sur `https://` dans la session de chaque client, remet à
urllib3 un seul contexte, construit avec le premier client par `_new_tls_context()` (réglages
par défaut d'urllib3, certificat et nom d'hôte exigés, paquet de requests), par le point
d'extension que requests documente à cet effet (`build_connection_pool_key_attributes`). Il
tient aussi le paquet hors du pool (`cert_verify`) : urllib3 charge les `ca_certs` d'un pool
dans le contexte qu'on lui donne, quel qu'il soit, à chaque connexion ; `ssl_context=` dans
`init_poolmanager` ne suffirait donc pas. Il ne le fait que lorsque requests vérifierait avec
son paquet par défaut (`verify` vrai, pas de certificat client) ; un paquet venu de
`REQUESTS_CA_BUNDLE`, `verify=False` ou un certificat client passent par le chemin propre à
requests. La vérification est la même : même paquet, mêmes réglages d'urllib3. Le contexte vit
aussi longtemps que le processus : il ne dépend d'aucun attribut de `Config`, et
`reset_cache()` le laisse en place.

L'autre option de #64, une seule `Session` par hôte partagée par tous les services, réduirait
le nombre de connexions (avec une session par service, jusqu'à une par thread et par service)
mais pas leur coût, qui était celui du contexte. Elle partagerait aussi les cookies et l'état
de session entre services, et le `Transport` de zeep modifie la session qu'on lui donne (il
monte `file://`, fixe le User-Agent) à chaque construction de client, peut-être pendant que
d'autres threads envoient par elle. Chaque client garde sa propre session, donc son propre
pool.

`Config.POOL_MAXSIZE` (variable d'environnement `PYETNIC_POOL_MAXSIZE` ; non définie, les 10
de requests) est le nombre de connexions que garde le pool de chaque client. Plus de threads
que cela sur un même service fonctionnent encore, mais urllib3 jette les connexions en trop
après usage (« Connection pool is full ») et en ouvre de nouvelles : le relever au-dessus du
nombre de threads qui appellent un même service à la fois. Il fait partie de la clé du cache.

Mesuré sur TQ le 2026-12-01 (zeep 4.3.2, requests 2.32.5, urllib3 2.6.3, Python 3.13, OpenSSL
3.0, Windows), en lisant les Documents 2 et 3 des 84 organisations de 2025-2026 depuis 8
threads, clients construits au préalable : CPU de 6,5-7,5 s à 0,55-0,73 s, temps écoulé de
2,4-3,6 s à 1,6-1,9 s, 10 à 12 connexions dans les deux cas. Chaque lecture donnait la même
empreinte que la lecture séquentielle.

### Module d'aides privé (Sprint 2)
`services/_helpers.py` contient `to_soap_dict()` (récursif, `exclude_none=True` : retire les
`None` pour qu'une mise à jour partielle n'envoie pas de balises XML vides, audit D2) et
`organisation_request_id()` (construit l'identifiant de requête à 4 champs, sans `implId`,
audit D5). Des fonctions libres plutôt que des méthodes, privées (préfixe `_`) plutôt que
publiques, pour rester libres de changer. `response_organisation_id()` (#51) lit
l'identifiant que rend une réponse, `implId` compris.

### Un seul `OrganisationId`, sans séparation clé/identifiant (D6, tranché pour 1.0)
L'audit (D6) proposait une clé de requête sans `implId` (`OrganisationReqIdCT`) à côté de
l'identifiant de réponse (`OrganisationResIdCT`), pour que les types imposent « ne jamais
envoyer `implId` ». Depuis #51, chaque fonction de lecture rend l'identifiant de la réponse,
`implId` compris, et l'appel habituel le repasse tel quel
(`lire_document_3(lire_organisation(org_id).id)`) : un type de requête qui refuserait `implId`
casserait cet usage, et un type qui l'accepterait n'imposerait rien. La règle vit là où elle
est bon marché et sûre : `organisation_request_id()` construit chaque identifiant de requête
sans `implId`, et la suite de régression le vérifie pour chaque fonction de lecture et
d'écriture. Un seul `OrganisationId` (`implId` facultatif) reste à la fois la clé que construit
l'appelant et l'identifiant que rend pyetnic ; seule `creer_organisation` envoie `implId`, son
contrat l'exigeant.

### Singletons de service construits à l'import, inactifs jusqu'au premier appel (H7, tranché pour 1.0)
`pyetnic.services` instancie un service par service ETNIC à l'import, et les espaces de noms
réexportent leurs méthodes liées. L'audit (H7) avait relevé que cela chargeait le certificat
SEPS à l'import ; ce n'est plus le cas : un service ne retient que son nom, et
`SoapClientManager` construit le client zeep, le jeton WS-Security et la signature X509 au
premier appel. Des attributs de module paresseux (PEP 562) n'apporteraient rien à l'exécution
et cacheraient la signature des fonctions aux vérificateurs de types (pyetnic livre
`py.typed`). `tests/regression/test_import_side_effects.py` fige le fait que `import pyetnic`
ne lit ni `.env`, ni certificat, ni WSDL, et ne construit aucun client.

### Noms dépréciés retirés en 1.0
`SoapError` et `TYPES_INTERVENTION_EXTERIEURE` avertissaient par un `__getattr__` de module
(PEP 562) depuis 0.3.0b3 ; ils ont disparu depuis 1.0, avec le mode permissif : les échecs de
transport lèvent `EtnicTransportError` lui-même, et l'énumération `TypeInterventionExterieure`
remplace la liste. Un nom déprécié en 1.x suivra le même chemin : un avertissement qui désigne
la ligne de l'appelant, puis son retrait en 2.0.

### Dataclasses plutôt que Pydantic (décision du Sprint 0, gardée pour 1.0)
Les modèles sont des dataclasses de la bibliothèque standard, et pyetnic ne dépend pas de
Pydantic à l'exécution. Les métadonnées de champ donnent aux outils qui construisent des
schémas (pydantic, un serveur MCP) ce qu'il leur faut sans lui : pydantic lit une dataclass
standard telle quelle. Passer à des modèles Pydantic changerait la construction et l'égalité
de chaque modèle : un changement de 2.0 au moins.

### Métadonnées de champ (2026-11-29 pour EPROM, 2026-12-08 pour SEPS, #63)
Le sens d'un champ vit à côté de lui, pour les outils qui lisent les modèles (un serveur MCP
d'abord) : chaque champ des 41 modèles de `pyetnic.eprom` et des 30 de `pyetnic.seps` porte
`dataclasses.field(metadata=...)` avec

- `description` : une à trois phrases en français (en anglais jusqu'à 0.3.0b6, #66) : le sens,
  la phase du workflow qui rend le champ modifiable, les observations datées dont a besoin un
  lecteur des valeurs ; les valeurs ETNIC citées telles quelles, les détails laissés à la
  spec ; les mots de l'école (Doc A, Documents 1 à 3, approbation par l'administration, « la
  vérification ») ;
- `deprecated: True` pour un champ que le manuel dit inutilisé ;
- `personal_data: True` pour un champ qui identifie une personne, directement ou non (les
  enseignants du Document 3, chaque `teUserMaj` ; dans SEPS, le NISS, le numéro CFWB, les noms,
  le sexe, la naissance, le décès, l'adresse, la nationalité, les utilisateurs de l'audit). Un
  champ qui contient un modèle imbriqué n'est marqué que si tous les champs de ce modèle le
  sont (`EtudiantDetails.adresse`, pas `InscriptionResult.inscription`) ;
- `sensitive_data: True` (depuis 1.1.0) pour une donnée sensible qui n'identifie personne à
  elle seule : santé ou situation sociale, à savoir les données FSE de la spécificité
  (`dureeInoccupation`, `situationMenage`, `enfantACharge`, `difficulteHandicap`, une donnée
  de santé au sens du RGPD, `difficulteAutre`), `SepsSanction.statutFinFormation` (FSE) et
  les deux motifs d'exemption (handicap, revenu d'intégration, réfugié, CPAS). Jamais avec
  `personal_data` ; un résultat (sanction, admission) n'est marqué ni l'un ni l'autre. La
  règle des conteneurs vaut aussi pour elle.

`description` et `deprecated` sont des noms de JSON Schema : pydantic les recopie dans les
schémas qu'il construit à partir d'une dataclass standard, si bien que le SDK MCP (2.3) les
publie pour une dataclass imbriquée dans un résultat d'outil, sans catalogue propre (vérifié le
2026-11-29 ; le SDK les perd pour une dataclass rendue au premier niveau). pydantic ignore les
autres clés : un consommateur prend `personal_data` et `sensitive_data` en charge lui-même. `dataclasses.field` est
appelé sous son propre nom, jamais par une fonction d'aide : les vérificateurs de types ne le
reconnaissent que là, et montreraient sinon des champs requis comme facultatifs. Les
métadonnées ne changent ni la construction, ni l'égalité, ni `to_soap_dict`, et ni `help()` ni
un éditeur ne les montrent : les docstrings restent. Une sous-classe redéclare un champ hérité
pour lui donner une autre description (les trois statuts de document d'`Organisation`,
toujours `None`) : le champ garde sa position. `tests/unit/test_field_metadata.py` tient
chaque dataclass exportée par `pyetnic.eprom` et `pyetnic.seps` à la convention et fige les
champs marqués `deprecated`, `personal_data` et `sensitive_data`. Les descriptions SEPS ont été rédigées, puis
relues contre les specs 09 à 13 et 15 par un lecteur par famille (étudiant, lecture des
inscriptions, écritures et résultats).

## Limites connues

- L'usage concurrent n'est garanti que pour `pyetnic.eprom`, dans les limites d'« Appels
  concurrents » ci-dessus ; SEPS n'est pas couvert.
- Chaque client a son propre pool de connexions : `n` threads qui lisent `k` services peuvent
  ouvrir jusqu'à `n × k` connexions, chacune avec sa poignée de main TLS (peu coûteuse depuis
  #64, le contexte étant partagé).
- Les champs `Organisation.statutDocument*` valent toujours `None` quand l'objet vient de
  `lire_organisation()` : ils ne sont remplis que dans l'aperçu de `lister_formations()`.
- `ENV=dev` mène à TQ, l'environnement de test d'ETNIC : ne jamais déployer avec.
- Une valeur de réponse qui ne correspond pas à son type simple (un décimal dans un `xs:int`)
  lève `EtnicResponseError` (#52) : zeep journalise l'erreur de conversion et transmettrait
  `None` ; `call_service` recueille donc ces enregistrements de log pendant l'appel (un filtre
  sur les deux loggers de conversion de zeep) et lève après l'analyse, avec les valeurs en
  échec et toute la réponse. La détection dépend du log de zeep : un logger de zeep désactivé
  ou réglé au-dessus d'`ERROR` la coupe, et pyetnic journalise alors un avertissement, une
  fois. Une requête qui enfreint le contrat est refusée avant l'envoi, en
  `EtnicValidationError`.
- Un élément vide n'est pas un tel échec : zeep le lit `None` quel que soit son type, et
  pyetnic ne vérifie aucun type à l'exécution ; un `None` atterrit donc sans bruit dans un
  champ que le modèle déclare `str` (les champs du Document 2 corrigés en 0.3.0b4). Les modèles
  suivent le XSD (`tests/unit/test_models_contract.py`) et admettent `None` là où ETNIC envoie
  vide un élément requis. `tests/integration/eprom/test_declared_types_integration.py` confronte
  chaque lecture EPROM de TQ aux types déclarés (`tests/declared_types.py`). Le 2026-11-29,
  toutes les lectures EPROM de la production, de 2024-2025 à 2026-2027 (1 140 documents), leur
  correspondaient.

## Questions ouvertes

Rien d'ouvert à la 1.0 : le backlog vit dans les issues GitHub.
