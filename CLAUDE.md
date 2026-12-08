# pyetnic - instructions pour Claude Code

## Vue d'ensemble

Client Python des services web SOAP d'ETNIC pour l'enseignement pour adultes belge
(« Enseignement pour adultes », anciennement « promotion sociale »). Accès typé aux services
EPROM (formations, organisations, documents 1/2/3) et SEPS (registre des étudiants).

## Périmètre

pyetnic implémente et documente **les contrats SOAP d'ETNIC, rien d'autre**. Le matériel
réglementaire (circulaires, calculs de dotation et d'encadrement, codes du personnel), les
calculs dérivés et les rapports propres à une école appartiennent aux applications
consommatrices : voir « Périmètre » dans `docs/ARCHITECTURE.md`. Ne pas les réintroduire, ni
dans le code ni dans les docs.

## Pile technique

- Python 3.10+ (matrice de CI 3.10-3.14)
- `zeep` - client SOAP
- `requests` - transport HTTP
- `python-dotenv` - chargement de la configuration
- `cryptography` + `xmlsec` (extra `[seps]`) - signature X509 pour SEPS
- `openpyxl` (extra `[excel]`) - seulement pour les exemples Excel

## Structure du projet

```
pyetnic/
├── eprom/               # Espace de noms public des services EPROM
├── seps/                # Espace de noms public des services SEPS
├── services/            # Implémentation des services (interne)
├── resources/           # WSDL et XSD embarqués, un dossier par service
├── config.py            # Config paresseuse par métaclasse
├── soap_client.py       # SoapClientManager (zeep + WSSE)
└── cli.py               # Commande `pyetnic init-config`
```

## Commandes de développement

- Installation de développement : `pip install -e ".[seps]"`
- Tests (mocks seulement) : `pytest tests/regression/ tests/unit/`
- Tests d'intégration (`.env` requis) : `pytest tests/integration/`
- Construction et contrôle : `python -m build` puis `python -m twine check dist/*`
- Veille des contrats : `python tools/refresh_contracts.py --check` (sans `--check` : rafraîchit `pyetnic/resources`)

## Documentation de référence

Commencer par `docs/SOURCES.md`, la carte de ce qui répond à quelle question.

- **`docs/SPEC.md`** - règles métier et contrats ETNIC tels qu'implémentés (workflow, règle d'`implId`, codes d'erreur)
- **`docs/ARCHITECTURE.md`** - couches, périmètre, décisions clés, limites connues
- **`docs/PUBLIC_API_SURFACE.md`** - symboles stables et en construction
- **`docs/BACKWARDS_COMPAT.md`** - politique de compatibilité
- **`specs/`** - référence exhaustive par service, construite à partir des WSDL/XSD et des manuels ETNIC de `documentation/`
- **Issues GitHub** - le backlog

Les identifiants d'audit (`D2`, `Q4`, `H9`...) et les numéros de sprint cités dans les
commentaires se résolvent dans l'étiquette `refactoring-records` : voir « Historique » dans
`docs/SOURCES.md`.

## Production

`ENV=prod` atteint les données réelles d'une école. Les essais exploratoires se font d'abord
sur TQ (`ENV=dev`) : y créer, lire puis supprimer une organisation pour trancher une valeur
du protocole. Demander avant toute écriture en production, et consigner ce qu'un essai en
production apprend dans le fichier `specs/` correspondant.

## Publication

1. Monter `__version__` dans `pyetnic/__init__.py` : `pyproject.toml` la lit (`dynamic`), et le
   workflow de publication vérifie que l'étiquette lui correspond.
2. Déplacer les entrées `[Unreleased]` de `CHANGELOG.md` sous la nouvelle version.
3. Construire et lancer `twine check`, puis pousser une étiquette annotée `vX.Y.Z` (ou `vX.Y.ZbN`).
4. `.github/workflows/publish-pypi.yml` publie par PyPI Trusted Publishing (OIDC) : aucun jeton
   d'API n'intervient. Les préversions demandent `pip install --pre`.
5. Vérifier sur `https://pypi.org/pypi/pyetnic/X.Y.Z/json` : le JSON du projet
   (`/pypi/pyetnic/json`) reste quelques minutes en cache après la publication.

Pousser l'étiquette publie, définitivement : jamais sans le feu vert de l'utilisateur pour
cette version. Un numéro publié ne se republie pas, même après suppression de la version.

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
  (`docs/BACKWARDS_COMPAT.md`, « Textes des messages ») : un appelant teste le type et les
  attributs.
- Docstrings, commentaires, messages de log et d'avertissement, `docs/` et ce fichier suivent
  la même règle : en français, sauf les identifiants (première puce). Les entrées déjà publiées
  du CHANGELOG restent telles quelles : c'est un historique.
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
