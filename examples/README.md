# Exemples

Scripts opérationnels qui montrent un usage réel de pyetnic avec les services ETNIC en ligne.
Ils n'importent que les espaces de noms publics (`pyetnic.eprom`, `pyetnic.seps`, `pyetnic.config`).

## Contenu

- **`extrait_profs.py`** - extrait la liste des enseignants du Document 3 pour une année scolaire donnée.
- **`print_doc2.py`** - écrit une vue Excel mise en forme du Document 2 (périodes d'activité d'enseignement). Demande l'extra `excel`.
- **`print_doc3.py`** - écrit une vue Excel mise en forme du Document 3 (attributions des enseignants). Demande l'extra `excel`.
- **`audit_coherence_doc1_seps.py`** - confronte la population du Doc 1 de chaque organisation
  aux inscriptions SEPS et ne signale que les incohérences. Demande l'extra `seps` et un `.env`
  de production (SEPS ne fonctionne qu'en production).

Ces scripts demandent un `.env` valide avec les identifiants ETNIC (`pyetnic init-config` en
génère le modèle). Adaptez `etab_id`, `num_adm_formation`, etc. à votre établissement.

Les calculs dérivés des documents (périodes-élèves, encadrement, dotation en périodes) sont
volontairement hors périmètre : voir « Périmètre » dans `docs/ARCHITECTURE.md`.
