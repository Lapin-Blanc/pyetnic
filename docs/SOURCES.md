# Sources d'information : comment s'articulent les docs de pyetnic

pyetnic est un client des contrats SOAP d'ETNIC (EPROM et SEPS). Sa documentation couvre ces
contrats et la bibliothèque construite dessus, rien d'autre : le matériel réglementaire
(circulaires, calculs de dotation et d'encadrement, codes du personnel) et les rapports propres
à une école appartiennent aux applications qui consomment pyetnic.

## Carte des sources

| Fichier / dossier | Rôle | Autorité |
|---|---|---|
| `README.md` | Guide de l'utilisateur (en français) : installation, configuration, utilisation, dépannage | À jour |
| `CHANGELOG.md` | Notes de version pour les utilisateurs (Keep a Changelog) | À jour |
| `docs/PUBLIC_API_SURFACE.md` | Contrat de l'API : stable ou en construction | Référence |
| `docs/BACKWARDS_COMPAT.md` | Politique de compatibilité | Référence |
| `docs/SPEC.md` | Règles métier et contrats ETNIC tels que le code actuel les implémente | Référence |
| `docs/ARCHITECTURE.md` | Décisions d'architecture, périmètre, limites connues | Référence |
| `specs/` | Référence exhaustive par service (en français), construite à partir des WSDL/XSD et des manuels ETNIC ; `00_REGISTRE.md` contient les types partagés et la table des codes d'erreur | Référence métier la plus riche |
| `documentation/` | Les manuels d'utilisation officiels d'ETNIC dont sont tirées les specs. Le manuel SEPS est tenu hors du dépôt (un de ses exemples montre un NISS non masqué) : le demander à ETNIC | Source primaire |
| `pyetnic/resources/` | Les WSDL et XSD embarqués, un dossier par service. Là où la passerelle en ligne sert les schémas (SEPS, Formation Organisation), ils viennent du service de production, en avance sur le catalogue SOA ; ailleurs, le WSDL est comparé en direct et les schémas viennent de l'archive du catalogue. `tools/refresh_contracts.py` les rafraîchit (`--check` pour comparer) ; une exécution hebdomadaire de GitHub Actions les compare à la passerelle et ouvre une issue `contract-watch` en cas d'écart (la partie catalogue s'exécute depuis un poste de travail : le catalogue refuse les runners de GitHub) | Contrat |
| Issues GitHub | Backlog : défauts ouverts, décisions reportées, services manquants | À jour |
| `CLAUDE.md` | Conventions des sessions Claude Code | À jour |

## Quel document répond à quelle question

- **« Qu'est-ce qui a changé dans la dernière version ? »** -> `CHANGELOG.md`.
- **« Puis-je renommer / modifier ce symbole public ? »** -> `docs/PUBLIC_API_SURFACE.md` + `docs/BACKWARDS_COMPAT.md`.
- **« Que veut dire le code d'erreur ETNIC 30007 / quels champs a ce XSD ? »** -> `specs/` (le plus riche), puis `docs/SPEC.md`.
- **« Que veut dire ce champ d'un modèle EPROM ? »** -> ses métadonnées, `dataclasses.fields(Model)[i].metadata["description"]` : un résumé de la spec, écrit pour les outils (un serveur MCP le montre) ; la spec a les détails et les preuves.
- **« Cette opération existe-t-elle ? »** -> le WSDL de `pyetnic/resources/` tranche.
- **« Le contrat embarqué, ou une spec, est-il en retard sur ETNIC ? »** -> `python tools/refresh_contracts.py --check` : il compare les services en ligne, les versions, points d'accès et archives de contrat du catalogue, et les révisions des manuels que citent les specs.
- **« Que reste-t-il à faire ? »** -> les issues GitHub.

## Historique

La refonte de 0.1.0b1 a été menée à partir d'un audit d'architecture et consignée dans un plan
par phases ; les specs ont été construites au fil de sessions d'analyse numérotées. Ces
documents ont été retirés une fois exploités. Les commentaires du code et les tests citent
encore leurs identifiants : identifiants de défauts d'audit (`D2`, `Q4`, `H9`...), numéros de
sprint et de phase, « session N ». Ils se résolvent dans l'arbre de l'étiquette
`refactoring-records` :

```
git show refactoring-records:docs/AUDIT.md              # identifiants de défauts D/Q/H
git show refactoring-records:plan.md                    # sprints et phases
git show refactoring-records:specs/00_SUIVI_SESSIONS.md # sessions d'analyse
```
