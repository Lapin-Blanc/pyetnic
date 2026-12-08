# Politique de compatibilité

> **Statut** : politique en vigueur depuis 1.0.0 (appliquée à l'API stable depuis 0.1.0)
> **Portée** : l'API stable est gelée jusqu'à 2.0.0

Ce document définit quelles parties de pyetnic sont stables, et ne peuvent pas être cassées sans changement de version majeure, et quelles parties sont « en construction » et peuvent évoluer librement.

---

## Principe

Depuis 1.0.0, chaque symbole listé dans `PUBLIC_API_SURFACE.md` est stable. Avant 1.0, on distinguait :

- **l'API stable** : utilisée en production (par l'auteur ou par des dépendants connus), préservée d'une version mineure à l'autre ;
- **l'API en construction** : exportée mais pas utilisée en production, libre de changer.

1.0.0 a promu toutes les API en construction et retiré les noms dépréciés. La catégorie « en
construction » reste pour ce qu'ajoute une version 1.x : un tel symbole est marqué comme tel
dans `PUBLIC_API_SURFACE.md` et change librement jusqu'à ce qu'une version mineure ultérieure
le promeuve.

La liste qui fait foi se trouve dans [`PUBLIC_API_SURFACE.md`](./PUBLIC_API_SURFACE.md). Ce document décrit les règles qui s'appliquent à chaque catégorie.

---

## Règles de l'API stable

Pour tout symbole listé comme **stable** dans `PUBLIC_API_SURFACE.md` :

### Fonctions

- Les **noms** sont gelés. Un renommage exige un alias de dépréciation et un changement de version majeure.
- Les **noms de paramètres** sont gelés. Renommer un paramètre est un changement cassant.
- L'**ordre des paramètres** positionnels est gelé.
- L'**ajout de paramètres** n'est permis que s'ils ont une valeur par défaut.
- Les **types de retour** sont gelés. La dataclass concrète rendue peut gagner de nouveaux champs facultatifs, mais ne peut ni retirer ni renommer ceux qui existent.
- Les **types d'exception levés** peuvent être affinés (une fonction peut se mettre à lever une sous-classe plus précise), mais le type de base qu'attendent les appelants doit rester compatible.

### Dataclasses

- Les **champs existants** ne peuvent être ni retirés ni renommés.
- Les **nouveaux champs** doivent avoir une valeur par défaut (pour que les appels existants au constructeur fonctionnent encore).
- Les **types de champ** peuvent être élargis (par exemple `int` → `int | None`), pas restreints.

### Configuration

- Les noms d'attributs de `Config` sont gelés.
- Les noms des variables d'environnement (`DEV_USERNAME`, `PROD_PASSWORD`, `DEFAULT_ETABID`, etc.) sont gelés.
- Le format du fichier `.env` est gelé.

### Contrat de gestion des erreurs

Quand une fonction stable change sa gestion des erreurs (par exemple se met à lever au lieu de rendre `None`), le nouveau comportement doit être :

1. **Sur option**, par un paramètre dont la valeur par défaut garde l'ancien comportement, OU
2. **Rétrocompatible**, au sens où les chemins d'erreur des anciens appelants fonctionnent encore (par exemple l'exception levée hérite d'un type qu'ils traitaient déjà)

### Textes des messages

Le texte qu'écrit pyetnic ne fait pas partie de l'API, stable ou non : les messages d'exception
(`str(exc)`, `exc.message`), les messages d'avertissement et les descriptions de champ des
métadonnées des modèles peuvent changer à toute version (ils sont passés de l'anglais au
français dans #66). Un appelant teste le type de l'exception et ses attributs (`code`,
`description`, `request_id`, et ceux d'une sous-classe comme `values`, `cf_num`, `niss`),
jamais le message. Sur un refus d'ETNIC, `description` est le texte d'ETNIC lui-même, transmis
tel quel.

## Règles de l'API en construction

Pour tout symbole listé comme **en construction** dans `PUBLIC_API_SURFACE.md` :

- Aucune garantie de rétrocompatibilité.
- Il peut être renommé, remanié, réécrit ou retiré à toute version mineure.
- Il doit quand même être testé (tests unitaires au minimum), mais pas par les tests de régression de l'API publique.
- La documentation doit dire clairement que l'API est instable (docstrings, avertissements du README).

---

## Procédure de dépréciation

Pour changer un symbole stable, la procédure est la suivante :

1. **Introduire le nouveau comportement** à côté de l'ancien, en général par un nouveau paramètre ou une nouvelle fonction.
2. **Marquer l'ancien comportement comme déprécié** avec `warnings.warn(DeprecationWarning, ...)` et un message clair qui donne la version du retrait prévu.
3. **Mettre à jour la documentation** (README, docstrings, CHANGELOG) pour renvoyer à la nouvelle façon de faire.
4. **Attendre au moins une version mineure** avant de retirer l'ancien comportement.
5. **Retirer à la version majeure suivante** (par exemple déprécié en 0.2.0, retiré en 1.0.0).

Exemple : les erreurs typées. Jusqu'à 0.2, les fonctions de lecture et d'écriture rendaient
`None` quand le serveur refusait un appel, et les appelants optaient pour les exceptions typées
avec `strict_errors()`. En 0.3.0, le comportement par défaut est passé à la levée (#35), un
changement cassant annoncé dans le CHANGELOG avec sa voie de migration ; l'ancien comportement
restait disponible, déprécié et avec avertissement, par `permissive_errors()` ou
`Config.RAISE_ON_ERROR = False`. 1.0.0 l'a retiré, une fois que tous les consommateurs connus
tournaient sur 0.3 sans avertissement de dépréciation. `strict_errors()` reste, sans effet.

---

## Numérotation des versions

Ce projet suit le [Semantic Versioning](https://semver.org/) :

| Version | Sens |
|---|---|
| `0.x.y` | Avant 1.0. Une version mineure pouvait contenir des changements cassants pour les API en construction, pas pour les API stables. |
| `1.0.0` | Première version stable (2026-12). API stable gelée ; toutes les API en construction promues. |
| `1.x.y` | Les versions mineures ajoutent des fonctionnalités (nouveaux symboles, paramètres facultatifs, nouveaux champs facultatifs) et peuvent déprécier ; les versions correctives corrigent des défauts. Aucune ne casse l'API stable. |
| `2.0.0` | Le prochain changement cassant : il retire ce que 1.x a déprécié. |

Une nouvelle version d'un contrat ETNIC qui change un modèle ou une fonction stable suit les
mêmes règles : un champ facultatif ajouté est un changement mineur, un champ retiré ou renommé
attend 2.0, derrière une dépréciation.

Trajectoire :
- **0.0.12** -> **0.1.0b1** : fin du Sprint 4, bêta stable.
- **0.2.0b1** : SEPS suit les contrats de production (API en construction modifiées).
- **0.3.0b1** : EPROM rattrape son retard (Organisation v8, Document 1D) ; deux changements
  cassants annoncés pour des fonctions stables, chacun avec sa voie de migration dans le
  CHANGELOG : les refus lèvent par défaut (l'ancien mode reste, déprécié, jusqu'à 1.0) et
  `approuver_document_1` exige la population (un appel sans elle n'a jamais abouti).
- **Avant 1.0.0** : chaque nom déprécié avertit (`SoapError` et
  `TYPES_INTERVENTION_EXTERIEURE` par le `__getattr__` de leur espace de noms, le mode
  permissif depuis 0.3.0) ; D6 (un seul `OrganisationId`) et H7 (aucune E/S à l'import) sont
  tranchés sans changement cassant (`docs/ARCHITECTURE.md`, « Décisions clés »).
- **1.0.0** (#53) : les comportements dépréciés s'en vont (mode permissif, `SoapError`,
  `TYPES_INTERVENTION_EXTERIEURE`), toutes les API en construction sont promues et l'API
  stable se fige. Avant elle, tous les consommateurs connus tournaient sur 0.3.0b7 sans
  avertissement de dépréciation (l'application horaires en production, 2026-12-07). 1.0
  déprécie trois noms trompeurs de membres d'énumération (`CodeSanction.EN_HORAIRE`,
  `MotifAbandon.MEMOIRE`, `MotifAbandon.FORMATION_JEUNES`), alias de leurs nouveaux noms
  jusqu'à 2.0.

---

## Tests de rétrocompatibilité

Les symboles de l'API stable sont couverts par des tests de régression dans `tests/regression/` :

- `test_public_api_eprom.py` - tous les symboles stables d'EPROM
- `test_public_api_seps_read.py` - les symboles stables de lecture SEPS
- `test_public_api_seps_inscriptions_read.py` - la lecture des inscriptions SEPS

Ces tests reposent sur des mocks (pas de réseau), tournent en CI à chaque push et sont le mécanisme automatique qui fait respecter cette politique. Si un remaniement casse un test de régression, soit le remaniement est faux, soit le test de régression capture un comportement périmé et demande une relecture explicite avant d'être mis à jour.

Un symbole en construction ajouté en 1.x est couvert par des tests unitaires ; sa promotion l'ajoute aux tests de régression.

---

## Pour changer un symbole stable

1. **Vérifier** qu'il figure bien sur la liste stable. Sinon, la voie est libre.
2. S'il y figure, documenter le changement proposé (motivation + voie de migration) dans une issue GitHub ou une note de conception.
3. Introduire le changement par la procédure de dépréciation ci-dessus.
4. Mettre à jour `PUBLIC_API_SURFACE.md` si la classification du symbole change.
5. Ajouter une entrée au CHANGELOG.
