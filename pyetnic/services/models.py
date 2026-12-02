from dataclasses import dataclass, field, fields
from typing import List, Optional
from datetime import date

# Alias for the fields named `date`: inside their class body the name is bound to the
# field's default before the annotation is evaluated.
_Date = date

# ---------------------------------------------------------------------------
# Types communs
# ---------------------------------------------------------------------------

# Every field of the EPROM models carries its meaning in ``metadata`` (``description``,
# and ``deprecated`` / ``personal_data`` where they apply): see "Field metadata" in
# docs/ARCHITECTURE.md. ``dataclasses.field`` is called by its own name so that type
# checkers still see which fields are required.

_NOT_IN_LIRE = (
    "Toujours None sur une Organisation (lire_organisation, creer_organisation, modifier_organisation) "
    ": le service Organisation ne renvoie que le statut de l'organisation elle-même ; lire les statuts "
    "des documents avec lister_formations."
)

@dataclass
class StatutDocument:
    """Statut d'un document (StatutCT)."""
    statut: str = field(metadata={"description": (
        "Statut tel que le serveur l'écrit : « Encodé école », « Encodé PO » ou « Approuvé » (les "
        "valeurs que listent les manuels ; texte libre dans le contrat)."
    )})
    dateStatut: date = field(metadata={"description": (
        "Date de la dernière mise à jour du statut (d'après le manuel), à lire comme la date d'entrée "
        "du document dans ce statut, pas comme celle de sa dernière modification, que donne le tsMaj "
        "du document (observé une fois, 2026-09-18)."
    )})

@dataclass
class OrganisationId:
    """Identifiant d'une organisation (OrganisationReqIdCT en requête, OrganisationResIdCT en réponse)."""
    anneeScolaire: str = field(metadata={"description": (
        "Année scolaire, « AAAA-AAAA » (par exemple « 2025-2026 »)."
    )})
    etabId: int = field(metadata={"description": "Identifiant FASE de l'établissement."})
    numAdmFormation: int = field(metadata={"description": (
        "Numéro administratif de la formation (UE) dans l'établissement."
    )})
    numOrganisation: int = field(metadata={"description": (
        "Numéro de cette organisation de la formation dans l'année scolaire, attribué par le serveur à "
        "la création (le plus élevé existant + 1) ; une formation peut être organisée plusieurs fois."
    )})
    implId: Optional[int] = field(default=None, metadata={"description": (
        "Identifiant FASE de l'implantation : exigé par creer_organisation, jamais envoyé par les "
        "autres opérations sur l'organisation et les documents. Dans les objets renvoyés, c'est la "
        "valeur de la réponse, sinon celle de l'appelant (lister_formations : l'implId de la requête, "
        "qu'ETNIC omet de la réponse quand la requête en porte un ; TQ et production, 2026-11-25) ; "
        "None seulement quand ni la réponse ni l'appelant ne le donnent."
    )})

@dataclass
class OrganisationApercu:
    """Vue légère d'une organisation, disponible depuis lister_formations() (OrganisationApercuCT)."""
    id: OrganisationId = field(metadata={"description": (
        "Identifiant de l'organisation, à passer tel quel à lire_organisation et aux fonctions "
        "lire_document_* ; son implId vient de la réponse, sinon de la requête ou de l'identifiant de "
        "l'appelant."
    )})
    dateDebutOrganisation: date = field(metadata={"description": (
        "Date de début de l'organisation. Les deux fiches annuelles d'une UE à cheval sur deux années "
        "scolaires portent les dates complètes de l'UE : la seconde commence donc avant son année "
        "scolaire (observé en production, 2026-06-11, un établissement)."
    )})
    dateFinOrganisation: date = field(metadata={"description": (
        "Date de fin de l'organisation : au plus tard le 31 août de l'année où finit l'année scolaire "
        "(erreur 20011, testé sur TQ, 2026-11-10). Les deux fiches d'une UE à cheval sur deux années "
        "scolaires portent ses dates complètes : la fiche de la première année peut donc finir plus "
        "tard (une seule fiche, vue en production ; comment elle échappe à 20011 reste inexpliqué)."
    )})
    statutDocumentOrganisation: Optional[StatutDocument] = field(default=None, metadata={"description": (
        "Statut du Doc A, l'organisation elle-même : « Encodé école » dès sa création, « Approuvé » "
        "après son approbation par l'administration (la vérification)."
    )})
    statutDocumentPopulationPeriodes: Optional[StatutDocument] = field(default=None, metadata={"description": (
        "Statut commun des Documents 1 et 2 : None jusqu'à la première écriture du Document 2 (un "
        "Document 1 validé seul le laisse à None), « Encodé école » dès cette écriture, « Approuvé » "
        "une fois les deux approuvés par l'administration (la vérification ; swAppD1 et swAppD2)."
    )})
    statutDocumentDroitsInscription: Optional[StatutDocument] = field(default=None, metadata={"description": (
        "Statut du Document 1D : None jusqu'à la première écriture de son nbEleves5ieme, puis « Encodé "
        "école », qu'il garde après l'approbation par l'école (swAppPopD1D) (testé sur TQ, 2026-11-24) "
        "; lu « Approuvé » en production avec swAppD1D à vrai (2026-11-24)."
    )})
    statutDocumentAttributions: Optional[StatutDocument] = field(default=None, metadata={"description": (
        "Statut du Document 3 : None jusqu'à sa première écriture, puis « Encodé école » (production, "
        "2025-2026) ; le Document 3 n'a pas de champ d'approbation propre."
    )})

@dataclass
class Organisation(OrganisationApercu):
    """Vue complète d'une organisation, disponible depuis lire_organisation() (FormationOrganisationCT).

    ``modifier_organisation`` replaces the whole organisation: a field sent as ``None`` is
    reset to its default (``False`` for a flag) instead of being kept (TQ, 2026-11-24).
    """
    # Redeclared for their description only: an inherited field keeps its position.
    statutDocumentPopulationPeriodes: Optional[StatutDocument] = field(
        default=None, metadata={"description": _NOT_IN_LIRE})
    statutDocumentDroitsInscription: Optional[StatutDocument] = field(
        default=None, metadata={"description": _NOT_IN_LIRE})
    statutDocumentAttributions: Optional[StatutDocument] = field(
        default=None, metadata={"description": _NOT_IN_LIRE})
    nombreSemaineFormation: Optional[int] = field(default=None, metadata={"description": (
        "Nombre de semaines, calculé par le serveur et jamais envoyé. Plafonné à 40 (observé trois "
        "fois, production et TQ, 2026) ; sous le plafond, les quatre valeurs connues concordent avec "
        "(fin - début) en jours / 7 arrondi à l'unité supérieure, règle non documentée, encore à "
        "confirmer."
    )})
    organisationPeriodesSupplOuEPT: Optional[bool] = field(default=None, metadata={"description": (
        "Organisation uniquement pour des périodes supplémentaires et/ou de l'expertise pédagogique et "
        "technique (EPT), selon le libellé de l'écran."
    )})
    valorisationAcquis: Optional[bool] = field(default=None, metadata={"description": (
        "Organisation uniquement pour la valorisation des acquis (« VA »), selon le libellé de l'écran."
    )})
    enPrison: Optional[bool] = field(default=None, metadata={"description": "Organisation donnée en prison."})
    eLearning: Optional[bool] = field(default=None, metadata={
        "description": (
            "E-learning : supprimé depuis l'année scolaire 2022-2023 (remplacé par "
            "enseignementHybride), encore lu, jamais envoyé."
        ),
        "deprecated": True,
    })
    reorientation7TP: Optional[bool] = field(default=None, metadata={"description": (
        "Organisation uniquement pour les réorientations 7TQ / 7P, à partir de l'année scolaire "
        "2025-2026 (30009 avant) ; doit être à vrai sur une implantation qui leur est réservée (20038, "
        "d'après le libellé du manuel)."
    )})
    activiteFormation: Optional[bool] = field(default=None, metadata={"description": (
        "Organisation dans le cadre des activités de formation."
    )})
    conseillerPrevention: Optional[bool] = field(default=None, metadata={"description": (
        "Organisation uniquement pour la mission de conseiller en prévention ou de DPO, selon le "
        "libellé de l'écran."
    )})
    partiellementDistance: Optional[bool] = field(default=None, metadata={
        "description": (
            "Partiellement à distance : supprimé depuis l'année scolaire 2022-2023 (remplacé par "
            "enseignementHybride), encore lu, jamais envoyé."
        ),
        "deprecated": True,
    })
    enseignementHybride: Optional[bool] = field(default=None, metadata={"description": (
        "Enseignement hybride, à partir de l'année scolaire 2022-2023 (30008 avant)."
    )})
    numOrganisation2AnneesScolaires: Optional[int] = field(default=None, metadata={"description": (
        "Pour une UE à cheval sur deux années scolaires, le numOrganisation de la fiche de l'année "
        "précédente ; lu à 0 quand il n'y en a pas (observé une fois, 2026-06-11)."
    )})
    typeInterventionExterieure: Optional[str] = field(default=None, metadata={"description": (
        "Code d'une lettre du type d'intervention extérieure, pris dans la liste du manuel (chaîne "
        "libre dans le contrat) : l'enum TypeInterventionExterieure contient les 14 codes actifs, "
        "tandis que R et S, barrés dans le manuel, n'y ont pas de membre. None quand il n'y en a pas."
    )})
    interventionExterieure50p: Optional[bool] = field(default=None, metadata={"description": (
        "Intervention d'un tiers pour 50 % ou plus (le manuel ne dit pas de quoi)."
    )})
    # Organisation v8. Last, so that positional construction keeps working.
    BESAeSI: Optional[bool] = field(default=None, metadata={"description": (
        "UE dispensée uniquement pour le BES « assistant en soins infirmiers » (Organisation v8), à "
        "partir de l'année scolaire 2026-2027 (30010 avant) ; lu à faux sur une organisation hors de "
        "ce BES (TQ, 2026-11-24)."
    )})

@dataclass
class Formation:
    """Formation (UE) de l'établissement (FormationCT)."""
    numAdmFormation: int = field(metadata={"description": (
        "Numéro administratif de la formation (UE) dans l'établissement."
    )})
    libelleFormation: str = field(metadata={"description": "Intitulé de la formation (UE)."})
    codeFormation: str = field(metadata={"description": (
        "Code officiel de la formation (UE), par exemple « 761001U31C1 »."
    )})
    organisations: List[OrganisationApercu] = field(default_factory=list, metadata={"description": (
        "Ses organisations dans l'année scolaire demandée, avec les statuts de leurs documents "
        "(lister_formations) ; limitées à une implantation quand la requête porte un implId (argument "
        "ou Config.IMPL_ID). Liste toujours vide avec lister_formations_organisables."
    )})

@dataclass
class FormationsListeResult:
    """Résultat de lister_formations() et lister_formations_organisables()."""
    success: bool = field(metadata={"description": (
        "Vrai quand ETNIC a accepté la requête. Un refus ou un échec de transport lève une exception, "
        "sauf dans le mode permissif déprécié, où l'appel renvoie success à faux sans formations."
    )})
    formations: List[Formation] = field(metadata={"description": (
        "Les formations que l'établissement peut organiser, dans l'ordre où ETNIC les renvoie ; avec "
        "lister_formations, une formation non organisée cette année-là est renvoyée avec une liste "
        "organisations vide."
    )})
    messages: List[str] = field(default_factory=list, metadata={"description": (
        "Rempli seulement dans le mode permissif déprécié, quand l'appel échoue : les messages d'ETNIC "
        "sous la forme « code: description », ou le texte de l'erreur de transport. Toujours vide en "
        "cas de succès (les avertissements et les infos ne sont pas gardés)."
    )})

    def __bool__(self):
        return self.success

    def __iter__(self):
        return iter(self.formations)

    def __len__(self):
        return len(self.formations)

# ---------------------------------------------------------------------------
# Modèles Document 1
# ---------------------------------------------------------------------------

@dataclass
class Doc1PopulationLine:
    """Ligne de population par année d'étude (PopDocument1AnneeEtudeLineCT).

    The server computes the two totals; ``Dem``, ``Min`` and ``Exm`` count students among
    those counted once (``nbEleveTot2a5``), the sexes add up to ``nbEleveTot6et8``.
    """
    coAnnEtude: int = field(metadata={"description": (
        "Année d'études, la clé de la ligne ; un int ici (xs:int), un str aux Documents 1D et 2."
    )})
    nbEleveA: int = field(metadata={"description": (
        "Nombre d'élèves de type A, selon la dénomination du manuel."
    )})
    nbEleveEhr: int = field(metadata={"description": "Nombre d'élèves en horaire réduit."})
    nbEleveFse: int = field(metadata={
        "description": (
            "Nombre d'élèves FSE : n'est plus utilisé (manuel §3.1.3.4), lu, jamais écrit. Entre "
            "encore dans la somme nbEleveTot2a5 ; ses valeurs en production n'ont pas été relevées "
            "(non nul dans l'exemple du manuel)."
        ),
        "deprecated": True,
    })
    nbElevePi: int = field(metadata={
        "description": (
            "Nombre d'élèves en parcours d'insertion : n'est plus utilisé, lu, jamais écrit. Entre "
            "encore dans la somme nbEleveTot2a5 ; ses valeurs en production n'ont pas été relevées "
            "(non nul dans l'exemple du manuel)."
        ),
        "deprecated": True,
    })
    nbEleveB: int = field(metadata={"description": (
        "Nombre d'élèves de type B, selon la dénomination du manuel."
    )})
    nbEleveTot2a5: int = field(metadata={"description": (
        "Élèves comptés une fois : somme A + Ehr + Fse + Pi + B, calculée par le serveur."
    )})
    nbEleveDem: int = field(metadata={"description": (
        "Demandeurs d'emploi parmi les élèves comptés une fois (nbEleveTot2a5) ; un nombre supérieur "
        "est refusé avec 4004, d'après le libellé de ce code dans le manuel (borne non testée)."
    )})
    nbEleveMin: int = field(metadata={"description": (
        "Élèves bénéficiaires du revenu d'intégration (minimexés) parmi les élèves comptés une fois "
        "(nbEleveTot2a5) ; un nombre supérieur est refusé avec 4008, d'après le libellé de ce code "
        "dans le manuel (borne non testée)."
    )})
    nbEleveExm: int = field(metadata={"description": (
        "Élèves exemptés, ni minimexés ni demandeurs d'emploi, parmi les élèves comptés une fois "
        "(nbEleveTot2a5) ; un nombre supérieur est refusé avec 4005 ou 4012, d'après les libellés de "
        "ces codes dans le manuel (borne non testée)."
    )})
    nbElevePl: int = field(metadata={"description": "Élèves comptés plusieurs fois."})
    nbEleveTot6et8: int = field(metadata={"description": (
        "nbEleveTot2a5 + nbElevePl, somme calculée par le serveur ; égale à nbEleveTotHom + "
        "nbEleveTotFem (4011)."
    )})
    nbEleveTotFse: int = field(metadata={
        "description": "Total des élèves FSE : n'est plus utilisé, lu, jamais écrit.",
        "deprecated": True,
    })
    nbEleveTotPi: int = field(metadata={
        "description": "Total des élèves en parcours d'insertion : n'est plus utilisé, lu, jamais écrit.",
        "deprecated": True,
    })
    nbEleveTotHom: int = field(metadata={"description": (
        "Élèves de sexe masculin (avec nbEleveTotFem : nbEleveTot6et8, 4011)."
    )})
    nbEleveTotFem: int = field(metadata={"description": (
        "Élèves de sexe féminin (avec nbEleveTotHom : nbEleveTot6et8, 4011)."
    )})
    swAppPopD1: bool = field(metadata={"description": (
        "La validation de la population par l'école (la case « Validé »), posée par "
        "approuver_document_1 ; elle ouvre le Document 2 (20103 avant)."
    )})
    swAppD1: bool = field(metadata={"description": (
        "L'approbation par l'administration (la vérification), posée en même temps que swAppD2 du "
        "Document 2 (observé une fois, 2026-09-19)."
    )})
    tsMaj: Optional[str] = field(default=None, metadata={"description": (
        "Dernière mise à jour, telle que le serveur l'écrit (« 2017-03-06 12:21:06.562526 » dans le "
        "manuel) ; l'approbation par l'administration la laisse inchangée (observé une fois, "
        "2026-09-19)."
    )})
    teUserMaj: Optional[str] = field(default=None, metadata={
        "description": "Identifiant de l'utilisateur qui a mis le document à jour en dernier.",
        "personal_data": True,
    })

@dataclass
class Doc1PopulationList:
    """Liste de populations par année d'étude (PopDocument1AnneeEtudeLstCT)."""
    population: List[Doc1PopulationLine] = field(default_factory=list, metadata={"description": (
        "Une ligne par année d'études. Avant tout encodage, le serveur renvoie déjà une ligne à 0 "
        "(coAnnEtude 1, les deux approbations à faux) : sa présence ne signifie pas que le Document 1 "
        "a été encodé (production, 2026-09-16 ; TQ, 2026-11-10)."
    )})

@dataclass
class Doc1PopulationLineSave:
    """Ligne de population à sauvegarder (PopDocument1AnneeEtudeLineSaveCT).

    The totals, the counters no longer used, the approvals and ``tsMaj`` / ``teUserMaj``
    are not part of a write: the server computes or sets them.
    """
    coAnnEtude: int = field(metadata={"description": (
        "Année d'études de la ligne à écrire (un int) ; une année inconnue est refusée avec 2106, "
        "d'après le libellé de ce code dans le manuel (non testé)."
    )})
    nbEleveA: Optional[int] = field(default=None, metadata={"description": (
        "Élèves de type A à écrire ; None n'est pas envoyé."
    )})
    nbEleveEhr: Optional[int] = field(default=None, metadata={"description": (
        "Élèves en horaire réduit à écrire ; None n'est pas envoyé."
    )})
    nbEleveB: Optional[int] = field(default=None, metadata={"description": (
        "Élèves de type B à écrire ; None n'est pas envoyé."
    )})
    nbEleveDem: Optional[int] = field(default=None, metadata={"description": (
        "Demandeurs d'emploi à écrire ; un nombre supérieur à celui des élèves comptés une fois est "
        "refusé avec 4004, d'après le libellé de ce code dans le manuel (non testé). None n'est pas "
        "envoyé."
    )})
    nbEleveMin: Optional[int] = field(default=None, metadata={"description": (
        "Minimexés à écrire ; un nombre supérieur à celui des élèves comptés une fois est refusé avec "
        "4008, d'après le libellé de ce code dans le manuel (non testé). None n'est pas envoyé."
    )})
    nbEleveExm: Optional[int] = field(default=None, metadata={"description": (
        "Élèves exemptés à écrire ; un nombre supérieur à celui des élèves comptés une fois est refusé "
        "avec 4005 ou 4012, d'après les libellés de ces codes dans le manuel (non testé). None n'est "
        "pas envoyé."
    )})
    nbElevePl: Optional[int] = field(default=None, metadata={"description": (
        "Élèves comptés plusieurs fois à écrire ; None n'est pas envoyé."
    )})
    nbEleveTotHom: Optional[int] = field(default=None, metadata={"description": (
        "Élèves de sexe masculin à écrire ; avec ceux de sexe féminin, ils doivent totaliser "
        "nbEleveTot6et8, les élèves comptés une fois et plusieurs fois (4011). None n'est pas envoyé."
    )})
    nbEleveTotFem: Optional[int] = field(default=None, metadata={"description": (
        "Élèves de sexe féminin à écrire ; avec ceux de sexe masculin, ils doivent totaliser "
        "nbEleveTot6et8, les élèves comptés une fois et plusieurs fois (4011). None n'est pas envoyé."
    )})

@dataclass
class Doc1PopulationListSave:
    """Liste de populations à sauvegarder (PopDocument1AnneeEtudeLstSaveCT)."""
    population: List[Doc1PopulationLineSave] = field(default_factory=list, metadata={"description": (
        "Les lignes à écrire ; une fois le Document 1 approuvé, une écriture est refusée avec 1545 "
        "(manuel) ; quelle approbation déclenche ce refus, celle de l'école ou celle de "
        "l'administration, n'est pas testé. Pour approuver_document_1, renvoyer la population qui "
        "vient d'être lue (from_document) : sans elle, ou avec d'autres valeurs, l'approbation a été "
        "refusée avec 20104 (production, 2026-09-18). Ce que fait le serveur d'une ligne ou d'un champ "
        "omis dans une écriture n'est pas établi."
    )})

    @classmethod
    def from_document(cls, document: "FormationDocument1") -> "Doc1PopulationListSave":
        """The population of a Doc 1 just read, as :func:`approuver_document_1` must send it back."""
        lines = document.populationListe.population if document.populationListe else []
        return cls([
            Doc1PopulationLineSave(
                coAnnEtude=p.coAnnEtude, nbEleveA=p.nbEleveA, nbEleveEhr=p.nbEleveEhr,
                nbEleveB=p.nbEleveB, nbEleveDem=p.nbEleveDem, nbEleveMin=p.nbEleveMin,
                nbEleveExm=p.nbEleveExm, nbElevePl=p.nbElevePl,
                nbEleveTotHom=p.nbEleveTotHom, nbEleveTotFem=p.nbEleveTotFem,
            )
            for p in lines
        ])

@dataclass
class FormationDocument1:
    """Représente un document 1 (populations de formation)."""
    id: OrganisationId = field(metadata={"description": (
        "L'organisation, telle que la réponse l'identifie (implId compris)."
    )})
    populationListe: Optional[Doc1PopulationList] = field(default=None, metadata={"description": (
        "La population par année d'études. Lecture refusée (20101) tant que le Doc A n'est pas "
        "approuvé."
    )})

# ---------------------------------------------------------------------------
# Modèles Document 1D (droits d'inscription)
# ---------------------------------------------------------------------------

@dataclass
class Doc1DDroitInscriptionLine:
    """Ligne par année d'études du document 1D (Doc1DDroitInscriptionLineCT).

    ``nbEleves5ieme`` is the population counted at 5/10 of the unit,
    ``mtDroitsInscription`` the enrolment fee. ``swAppPopD1D`` is the school's
    approval of the population, ``swAppD1D`` the administration's. A line at 0
    with both approvals false may be the skeleton of a document never written, or
    a document written at 0: only ``statutDocumentDroitsInscription`` tells. The
    metadata of each field says more: ``dataclasses.fields(Doc1DDroitInscriptionLine)``.
    """
    coAnnEtude: str = field(metadata={"description": (
        "Année d'études, la clé de la ligne. Un str, comme au Document 2 ; le Document 1 la type en "
        "int (xs:int) : la comparer en str pour rapprocher les deux documents."
    )})
    nbEleves5ieme: int = field(metadata={"description": (
        "Nombre d'élèves comptés au 5/10 du fonctionnement de l'UE (« au 5ème/10ème de fonctionnement "
        "», manuel), distinct des effectifs du Document 1 (au 1/10). Modifiable jusqu'à son "
        "approbation par l'école (swAppPopD1D) ; écriture refusée ensuite (1545)."
    )})
    mtDroitsInscription: float = field(metadata={"description": (
        "Montant des droits d'inscription. Modifiable seulement une fois swAppPopD1D à vrai (20112 "
        "avant). Le manuel ne dit ni son unité ni s'il s'agit d'un montant par élève ou d'un total."
    )})
    mtDroitsInscriptionOccupationnel: float = field(metadata={
        "description": (
            "N'est plus utilisé (manuel §3.1.3.4) : lu, jamais écrit ; 0 dans toutes les lignes lues "
            "en production (2026-11-24)."
        ),
        "deprecated": True,
    })
    swAppPopD1D: bool = field(metadata={"description": (
        "L'approbation de la population par l'école (ou par son pouvoir organisateur), posée par "
        "approuver_document_1d : elle fige nbEleves5ieme et ouvre mtDroitsInscription. À faux, avec "
        "tous les chiffres à 0 et sans statutDocumentDroitsInscription, dans la ligne squelette que le "
        "serveur renvoie avant toute écriture."
    )})
    swAppD1D: bool = field(metadata={"description": (
        "L'approbation par l'administration (la vérification), posée en dehors de ce service. Vu à "
        "vrai alors que swAppPopD1D était à faux (production, observé une fois, 2026-11-24). Après "
        "elle, une écriture devrait être refusée avec 1530, d'après le libellé de ce code dans le "
        "manuel (non observé)."
    )})
    tsMaj: Optional[str] = field(default=None, metadata={"description": (
        "Dernière mise à jour de la ligne, telle que le serveur l'écrit (« 2017-03-07 16:18:19.406491 "
        "» dans le manuel). Une écriture avec une liste vide la fait aussi avancer (TQ, 2026-11-24)."
    )})
    teUserMaj: Optional[str] = field(default=None, metadata={
        "description": "Identifiant de l'utilisateur qui a mis la ligne à jour en dernier ; peut être vide.",
        "personal_data": True,
    })

@dataclass
class Doc1DDroitInscriptionList:
    """Lignes du document 1D (Doc1DDroitInscriptionLstCT)."""
    droitInscription: List[Doc1DDroitInscriptionLine] = field(default_factory=list, metadata={"description": (
        "Une ligne par année d'études ; tous les Documents 1D lus en production jusqu'ici ont une "
        "seule ligne, coAnnEtude « 1 » (2026-11-24)."
    )})

@dataclass
class Doc1DDroitInscriptionLineSave:
    """Ligne à modifier (Doc1DDroitInscriptionSaveLineCT).

    ``nbEleves5ieme`` is writable until the population is approved,
    ``mtDroitsInscription`` only after (error 20112 before, 1546 in the manual).
    """
    coAnnEtude: str = field(metadata={"description": (
        "Année d'études de la ligne à écrire, telle que lue (un str) ; une année inconnue est refusée "
        "(2106)."
    )})
    nbEleves5ieme: Optional[int] = field(default=None, metadata={"description": (
        "Population au 5/10 à écrire, seulement avant l'approbation par l'école (1545 après) ; None "
        "n'est pas envoyé."
    )})
    mtDroitsInscription: Optional[float] = field(default=None, metadata={"description": (
        "Montant des droits d'inscription à écrire, seulement après l'approbation par l'école (20112 "
        "avant) ; None n'est pas envoyé."
    )})

@dataclass
class Doc1DDroitInscriptionListSave:
    """Lignes à modifier (Doc1DDroitInscriptionSaveLstCT)."""
    droitInscription: List[Doc1DDroitInscriptionLineSave] = field(default_factory=list, metadata={"description": (
        "Les lignes à écrire, chacune visant son année par coAnnEtude. Une liste vide est acceptée et "
        "fait avancer tsMaj (TQ, 2026-11-24). Ce que fait le serveur d'une ligne ou d'un champ omis "
        "n'est pas établi."
    )})

@dataclass
class Doc1DDroitInscriptionLineAppr:
    """Ligne à approuver (Doc1DDroitInscriptionApprLineCT): the population as read."""
    coAnnEtude: str = field(metadata={"description": (
        "Année d'études de la ligne à approuver, telle que lue."
    )})
    nbEleves5ieme: int = field(metadata={"description": (
        "La population qui vient d'être lue : le serveur refuse l'approbation (20104) quand elle "
        "diffère de celle qu'il a enregistrée."
    )})

@dataclass
class Doc1DDroitInscriptionListAppr:
    """Lignes à approuver (Doc1DDroitInscriptionApprLstCT)."""
    droitInscription: List[Doc1DDroitInscriptionLineAppr] = field(default_factory=list, metadata={"description": (
        "Toutes les lignes qui viennent d'être lues, telles que from_document les construit. Une "
        "approbation avec une liste vide n'a pas été essayée."
    )})

    @classmethod
    def from_document(cls, document: "FormationDocument1D") -> "Doc1DDroitInscriptionListAppr":
        """The lines of a document just read, as the approval must send them back."""
        lines = document.droitInscriptionListe.droitInscription if document.droitInscriptionListe else []
        return cls([Doc1DDroitInscriptionLineAppr(line.coAnnEtude, line.nbEleves5ieme) for line in lines])

@dataclass
class FormationDocument1D:
    """Document 1D: population at 5/10 and enrolment fees (FormationDocument1DCT)."""
    id: OrganisationId = field(metadata={"description": (
        "L'organisation, telle que la réponse l'identifie (implId compris)."
    )})
    droitInscriptionListe: Optional[Doc1DDroitInscriptionList] = field(default=None, metadata={"description": (
        "Les lignes par année d'études ; la lecture est refusée avec 20101 tant que le Doc A n'est pas "
        "approuvé (production, 2026-11-24). Avant toute écriture, le serveur renvoie déjà une ligne "
        "squelette (coAnnEtude « 1 », tous les chiffres à 0, les deux approbations à faux) : sa "
        "présence ne signifie donc pas que le document a été encodé. Les documents approuvés se lisent "
        "eux aussi à 0 (production, 2026-11-24) : distinguer les états par swAppPopD1D, swAppD1D et "
        "statutDocumentDroitsInscription, pas par les chiffres."
    )})

# ---------------------------------------------------------------------------
# Modèles Document 2
# ---------------------------------------------------------------------------

_AN1 = ("la première année civile de l'année scolaire (l'écran met cette année en en-tête de la "
        "colonne ; les bornes septembre-décembre sont déduites, non vérifiées)")
_AN2 = ("la deuxième année civile de l'année scolaire (l'écran met cette année en en-tête de la "
        "colonne ; les bornes janvier-août sont déduites, non vérifiées)")

@dataclass
class Doc2ActiviteEnseignementLine:
    """Ligne d'activité d'enseignement pour le document 2.

    Ordre et types alignés sur le XSD ``Doc2ActiviteEnseignementLineCT`` (cf.
    ``specs/04_formation_periodes_v1.md``) : les 14 champs sont obligatoires en
    réponse, ``coEtuReg`` (année d'études Rgp, string) vient en dernier après
    les trois numéros de regroupement ``coAdmReg``/``coOrgReg``/``coBraReg`` (int).

    An activity outside any regroupement has its three numbers at 0 and an empty
    ``coEtuReg`` element, which zeep reads as ``None`` (the manual's example, and
    TQ, 2026-11-29): ``coEtuReg`` is ``None`` there, never a string.
    """
    coNumBranche: int = field(metadata={"description": (
        "Numéro de l'activité d'enseignement (branche) dans le dossier ; 91 à 99 sont les lignes "
        "administratives (SEtu, ExPT, PeSu, PSup, CEtu)."
    )})
    coCategorie: str = field(metadata={"description": (
        "Code de catégorie de l'activité, par exemple « CG », « CTPP », « PRET » (table des codes dans "
        "la spec 04 de pyetnic)."
    )})
    teNomBranche: str = field(metadata={"description": "Nom de l'activité d'enseignement."})
    coAnnEtude: str = field(metadata={"description": "Année d'études (un str, un int au Document 1)."})
    nbEleveC1: int = field(metadata={"description": (
        "Nombre d'élèves de l'activité ; 0 dans le squelette : l'effectif du Document 1 n'est pas "
        "reporté (TQ, 2026-11-10)."
    )})
    nbPeriodeBranche: float = field(metadata={"description": (
        "Volume complet de l'activité en périodes, repris du dossier, non modifiable ici ; pour une UE "
        "à cheval sur deux années scolaires, il diffère de An1 + An2 (production, 2026-06-10)."
    )})
    nbPeriodePrevueAn1: float = field(metadata={"description": f"Périodes prévues sur {_AN1}."})
    nbPeriodePrevueAn2: float = field(metadata={"description": f"Périodes prévues sur {_AN2}."})
    nbPeriodeReelleAn1: float = field(metadata={"description": f"Périodes réellement dispensées sur {_AN1}."})
    nbPeriodeReelleAn2: float = field(metadata={"description": f"Périodes réellement dispensées sur {_AN2}."})
    coAdmReg: int = field(metadata={"description": (
        "Regroupement d'activités (Rgp) : numéro administratif ; 0 hors regroupement."
    )})
    coOrgReg: int = field(metadata={"description": (
        "Regroupement d'activités (Rgp) : numéro d'organisation ; 0 hors regroupement."
    )})
    coBraReg: int = field(metadata={"description": (
        "Regroupement d'activités (Rgp) : numéro d'activité ; 0 hors regroupement."
    )})
    # Required in the answer, but empty (None) outside a regroupement: no default, so that
    # positional construction still needs all 14 values.
    coEtuReg: Optional[str] = field(metadata={"description": (
        "Regroupement d'activités (Rgp) : année d'études. None hors regroupement, où l'élément arrive "
        "vide (toutes les activités lues sur TQ et en production, 2026-11-29) ; jamais vu rempli."
    )})

@dataclass
class Doc2ActiviteEnseignementList:
    """Liste d'activités d'enseignement pour le document 2."""
    activiteEnseignement: List[Doc2ActiviteEnseignementLine] = field(default_factory=list, metadata={"description": (
        "Toutes les activités du dossier, lignes 91 à 99 comprises. À la validation de la population, "
        "le document apparaît en squelette : chaque activité avec son volume, tous les autres chiffres "
        "à 0 (production, 2026-09-18 ; TQ, 2026-11-10)."
    )})

@dataclass
class Doc2ActiviteEnseignementDetail:
    """Détail des activités d'enseignement pour le document 2."""
    activiteEnseignementListe: Optional[Doc2ActiviteEnseignementList] = field(default=None, metadata={
        "description": "Les activités d'enseignement."})
    nbTotPeriodePrevueAn1: float = field(default=0.0, metadata={"description": (
        f"Total des périodes prévues sur {_AN1}, lignes 91 à 99 comprises (observé une fois en "
        "production)."
    )})
    nbTotPeriodePrevueAn2: float = field(default=0.0, metadata={"description": (
        f"Total des périodes prévues sur {_AN2}, lignes 91 à 99 comprises (observé une fois en "
        "production)."
    )})
    nbTotPeriodeReelleAn1: float = field(default=0.0, metadata={"description": (
        f"Total des périodes réellement dispensées sur {_AN1}, lignes 91 à 99 comprises (observé une "
        "fois en production)."
    )})
    nbTotPeriodeReelleAn2: float = field(default=0.0, metadata={"description": (
        f"Total des périodes réellement dispensées sur {_AN2}, lignes 91 à 99 comprises (observé une "
        "fois en production)."
    )})

@dataclass
class Doc2PeriodeExtLine:
    """Période pour intervention extérieure."""
    coCodePar: str = field(metadata={"description": (
        "Type de périodes : « CG » (cas généraux), « CP » (cas particuliers), « SU » (suppléments)."
    )})
    teLibPeriode: str = field(metadata={"description": "Libellé du type de périodes."})
    nbPerAn1: float = field(metadata={"description": f"Périodes sur {_AN1}."})
    nbPerAn2: float = field(metadata={"description": f"Périodes sur {_AN2}."})

@dataclass
class Doc2PeriodeExtList:
    """Liste de périodes pour intervention extérieure."""
    periode: List[Doc2PeriodeExtLine] = field(default_factory=list, metadata={"description": (
        "Les périodes de l'intervention, une ligne par type de périodes. Dans l'exemple du manuel, une "
        "écriture qui envoie CG et CP se relit avec les trois lignes, SU à 0 : une ligne à 0 peut "
        "n'avoir jamais été écrite."
    )})

@dataclass
class Doc2InterventionExtLine:
    """Ligne d'intervention extérieure pour le document 2.

    The sub-type (``coObjFse``, ``teSousTypeInterventionExt``), the project
    (``coRefPro``) and the agreement number (``coCriCee``) are required elements
    of the answer, optional in a write, and come back as empty elements, read
    ``None``, in part of the interventions (TQ, 2026-11-29: 24 interventions,
    each of the four empty in 4 to 10 of them). No default, so that positional
    construction still needs every value.
    """
    coNumIex: int = field(metadata={"description": "Numéro de l'intervention dans le document."})
    coCatCol: str = field(metadata={"description": (
        "Code du type d'intervention extérieure (les 14 codes actifs de l'enum "
        "TypeInterventionExterieure ; R et S, barrés dans le manuel, n'y ont pas de membre). Depuis la "
        "rev 1.4 du manuel, le type J va avec le sous-type OA et le type G avec AI."
    )})
    teTypeInterventionExt: str = field(metadata={"description": "Libellé du type d'intervention extérieure."})
    coObjFse: Optional[str] = field(metadata={"description": (
        "Code du sous-type (table des codes dans la spec 04 de pyetnic) ; None quand l'élément arrive "
        "vide, ce qui arrive pour une partie des interventions (TQ et production, 2026-11-29)."
    )})
    teSousTypeInterventionExt: Optional[str] = field(metadata={"description": (
        "Libellé du sous-type ; None quand l'élément arrive vide, aussi souvent que coObjFse "
        "(2026-11-29)."
    )})
    coRefPro: Optional[str] = field(metadata={"description": (
        "Code du projet global, ou référence ; None quand l'élément arrive vide."
    )})
    coCriCee: Optional[str] = field(metadata={"description": (
        "Numéro d'agrément ; None quand l'élément arrive vide."
    )})
    periodeListe: Optional[Doc2PeriodeExtList] = field(default=None, metadata={"description": (
        "Ses périodes par type de périodes ; None quand la réponse n'en a pas."
    )})

@dataclass
class Doc2InterventionExtList:
    """Liste d'interventions extérieures pour le document 2."""
    interventionExterieure: List[Doc2InterventionExtLine] = field(default_factory=list, metadata={"description": (
        "Les interventions extérieures de l'organisation ; quatre au plus si l'on lit ainsi le libellé "
        "de l'erreur 1545, « 5ième intervention extérieure » (non testé)."
    )})

@dataclass
class Doc2ActiviteEnseignementLineSave:
    """Activité d'enseignement à sauvegarder (Doc2ActiviteEnseignementLineSaveCT).

    ``coCategorie``, ``teNomBranche``, ``coAnnEtude`` and ``nbPeriodeBranche`` are not part
    of a write: this service cannot change them.
    """
    coNumBranche: int = field(metadata={"description": (
        "Numéro de l'activité à écrire, tel que lu ; un numéro incorrect est refusé (2118). D'après "
        "les libellés d'erreur du manuel, l'activité 98 (part supplémentaire) ne peut pas être encodée "
        "(30017), et les lignes 92 et 94 sont refusées une fois une date limite dépassée (30016)."
    )})
    nbEleveC1: Optional[int] = field(default=None, metadata={"description": (
        "Nombre d'élèves de l'activité à écrire ; None n'est pas envoyé."
    )})
    nbPeriodePrevueAn1: Optional[float] = field(default=None, metadata={"description": (
        "Périodes prévues sur la première année civile, à écrire ; None n'est pas envoyé."
    )})
    nbPeriodePrevueAn2: Optional[float] = field(default=None, metadata={"description": (
        "Périodes prévues sur la deuxième année civile, à écrire ; None n'est pas envoyé."
    )})
    nbPeriodeReelleAn1: Optional[float] = field(default=None, metadata={"description": (
        "Périodes réellement dispensées sur la première année civile, à écrire ; None n'est pas envoyé."
    )})
    nbPeriodeReelleAn2: Optional[float] = field(default=None, metadata={"description": (
        "Périodes réellement dispensées sur la deuxième année civile, à écrire ; None n'est pas envoyé."
    )})
    coAdmReg: Optional[int] = field(default=None, metadata={"description": (
        "Numéro administratif du regroupement (Rgp) à écrire ; une combinaison invalide est refusée "
        "(1527, 1528). None n'est pas envoyé."
    )})
    coOrgReg: Optional[int] = field(default=None, metadata={"description": (
        "Numéro d'organisation du regroupement (Rgp) à écrire (1527, 1528) ; None n'est pas envoyé."
    )})
    coBraReg: Optional[int] = field(default=None, metadata={"description": (
        "Numéro d'activité du regroupement (Rgp) à écrire (1528) ; None n'est pas envoyé."
    )})
    coEtuReg: Optional[str] = field(default=None, metadata={"description": (
        "Année d'études du regroupement (Rgp) à écrire (1528) ; None n'est pas envoyé."
    )})

@dataclass
class Doc2ActiviteEnseignementListSave:
    """Liste d'activités d'enseignement à sauvegarder."""
    activiteEnseignement: List[Doc2ActiviteEnseignementLineSave] = field(default_factory=list, metadata={"description": (
        "Les activités à écrire, mises à jour ligne par ligne : les lignes omises ne sont pas "
        "modifiées (TQ, 2026-11-10), contrairement au Document 3. La première écriture fait passer "
        "statutDocumentPopulationPeriodes à « Encodé école »."
    )})

@dataclass
class Doc2PeriodeExtLineSave:
    """Période d'intervention extérieure à sauvegarder (Doc2PeriodeExtLineSaveCT)."""
    coCodePar: str = field(metadata={"description": "Type de périodes à écrire : « CG », « CP » ou « SU »."})
    nbPerAn1: Optional[float] = field(default=None, metadata={"description": (
        "Périodes sur la première année civile, à écrire ; None n'est pas envoyé."
    )})
    nbPerAn2: Optional[float] = field(default=None, metadata={"description": (
        "Périodes sur la deuxième année civile, à écrire ; None n'est pas envoyé."
    )})

@dataclass
class Doc2PeriodeExtListSave:
    """Liste de périodes d'intervention extérieure à sauvegarder."""
    periode: List[Doc2PeriodeExtLineSave] = field(default_factory=list, metadata={"description": (
        "Les lignes de périodes à écrire, une par type de périodes."
    )})

@dataclass
class Doc2InterventionExtLineSave:
    """Intervention extérieure à sauvegarder (Doc2InterventionExtLineSaveCT)."""
    coCatCol: str = field(metadata={"description": (
        "Type de l'intervention à écrire (l'enum TypeInterventionExterieure). Le type J exige le "
        "sous-type OA et le type G exige AI (manuel rev 1.4) ; le code de refus est probablement 20041 "
        "(d'après son libellé ; non testé)."
    )})
    coNumIex: Optional[int] = field(default=None, metadata={"description": (
        "Numéro d'une intervention existante ; ce que le serveur en fait n'est pas établi (non testé). "
        "L'exemple du manuel envoie une intervention sans numéro et la relit avec le numéro 1, ce qui "
        "suggère une création."
    )})
    coObjFse: Optional[str] = field(default=None, metadata={"description": (
        "Code du sous-type à écrire ; None n'est pas envoyé."
    )})
    coRefPro: Optional[str] = field(default=None, metadata={"description": (
        "Code du projet global ou référence à écrire ; None n'est pas envoyé."
    )})
    coCriCee: Optional[str] = field(default=None, metadata={"description": (
        "Numéro d'agrément à écrire ; None n'est pas envoyé."
    )})
    periodeListe: Optional[Doc2PeriodeExtListSave] = field(default=None, metadata={"description": (
        "Ses périodes à écrire ; None n'est pas envoyé."
    )})

@dataclass
class Doc2InterventionExtListSave:
    """Liste d'interventions extérieures à sauvegarder."""
    interventionExterieure: List[Doc2InterventionExtLineSave] = field(default_factory=list, metadata={"description": (
        "Les interventions à écrire. Ce que fait le serveur d'une intervention omise n'est pas établi "
        "(non testé) ; le libellé de 1545 (« Vous ne pouvez pas créer une 5ième intervention "
        "extérieure ») se lit comme une limite de quatre par document (non testé)."
    )})

@dataclass
class FormationDocument2:
    """Représente un document 2 (périodes de formation)."""
    id: OrganisationId = field(metadata={"description": (
        "L'organisation, telle que la réponse l'identifie (implId compris)."
    )})
    activiteEnseignementDetail: Optional[Doc2ActiviteEnseignementDetail] = field(default=None, metadata={"description": (
        "Les activités d'enseignement et les totaux de périodes."
    )})
    interventionExterieureListe: Optional[Doc2InterventionExtList] = field(default=None, metadata={"description": (
        "Les interventions extérieures ; None, ou une liste vide, quand il n'y en a pas."
    )})
    swAppD2: bool = field(default=False, metadata={"description": (
        "L'approbation du Document 2 par l'administration (la vérification), sa seule approbation (pas "
        "d'approbation côté école ici), posée en même temps que swAppD1 (observé une fois, "
        "2026-09-19). Les écritures sur un document approuvé sont vraisemblablement refusées avec 1530 "
        "(libellé du manuel) ; le lien de ce code avec swAppD2 n'est pas confirmé."
    )})
    tsMaj: Optional[str] = field(default=None, metadata={"description": (
        "Dernière mise à jour du document, telle que le serveur l'écrit ; l'approbation par "
        "l'administration la laisse inchangée (observé une fois, 2026-09-19)."
    )})
    teUserMaj: Optional[str] = field(default=None, metadata={
        "description": "Identifiant de l'utilisateur qui a mis le document à jour en dernier.",
        "personal_data": True,
    })


# ---------------------------------------------------------------------------
# Modèles Document 3
# ---------------------------------------------------------------------------

@dataclass
class Doc3EnseignantDetail:
    """Attribution d'enseignant pour le document 3 (Doc3EnseignantDetailCT)."""
    coNumAttribution: Optional[int] = field(default=None, metadata={"description": (
        "Numéro de l'attribution, un compteur tenu par le serveur dont les numéros libérés ne sont pas "
        "réutilisés ; 1 sur la ligne squelette d'une branche jamais écrite."
    )})
    noMatEns: Optional[str] = field(default=None, metadata={
        "description": (
            "Le matricule FWB de l'enseignant, celui de la paie, distinct du NISS. None sur la ligne "
            "squelette, ce qui permet de reconnaître cette ligne."
        ),
        "personal_data": True,
    })
    teNomEns: Optional[str] = field(default=None, metadata={
        "description": (
            "Le nom de l'enseignant ; un nom composé a été vu tronqué à son premier élément (observé "
            "une fois, 2026-09)."
        ),
        "personal_data": True,
    })
    tePrenomEns: Optional[str] = field(default=None, metadata={
        "description": "Le prénom de l'enseignant.",
        "personal_data": True,
    })
    teAbrEns: Optional[str] = field(default=None, metadata={
        "description": "L'abréviation de l'enseignant.",
        "personal_data": True,
    })
    teEnseignant: Optional[str] = field(default=None, metadata={
        "description": "Le nom, le prénom et le matricule de l'enseignant, concaténés.",
        "personal_data": True,
    })
    coDispo: Optional[str] = field(default=None, metadata={"description": (
        "Code de disponibilité tel qu'il circule : deux chiffres (« 05 », « 15 » pour des périodes "
        "couvertes par une convention, « 28 ») ou « BE » (table des codes dans la spec 05 de pyetnic). "
        "None quand il n'y a pas de disponibilité particulière, le cas le plus courant (655 lignes sur "
        "765 sur TQ, 2024-2025). Une ligne avec un coDispo ne compte pas dans le total contrôlé par "
        "l'erreur 1574 (production, 2026-09)."
    )})
    teStatut: Optional[str] = field(default=None, metadata={"description": (
        "Statut sur cette ligne : C (ACS), P (ACS discriminations positives), A (définitif "
        "accessoire), D (définitif), E (expert), X (expertise pédagogique et technique), T "
        "(temporaire) ; il appartient à la ligne, pas à la personne. None sur la ligne squelette, mais "
        "aussi sur de nombreuses attributions réelles (441 sur 765 sur TQ, 2024-2025) : un statut vide "
        "ne signale pas une ligne squelette."
    )})
    nbPeriodesAttribuees: Optional[float] = field(default=None, metadata={"description": (
        "Périodes attribuées sur cette ligne ; 0 sur la ligne squelette. Sur l'ensemble de la "
        "formation, les lignes sans coDispo ne peuvent pas totaliser plus que les périodes du Document "
        "2 (1574) ; le plafond par branche du manuel (1538) n'a pas été observé."
    )})
    tsMaj: Optional[str] = field(default=None, metadata={"description": (
        "Dernière mise à jour, telle que le serveur l'écrit (« AAAA-MM-JJ hh:mm:ss.ffffff »)."
    )})
    teUserMaj: Optional[str] = field(default=None, metadata={
        "description": (
            "Identifiant de l'utilisateur qui a fait la dernière mise à jour."
        ),
        "personal_data": True,
    })

@dataclass
class Doc3EnseignantList:
    """Liste des attributions d'enseignants pour le document 3 (Doc3EnseignantLstCT)."""
    enseignant: List[Doc3EnseignantDetail] = field(default_factory=list, metadata={"description": (
        "Les attributions de la branche. Un enseignant peut avoir plusieurs lignes dans une branche "
        "(teStatut ou coDispo différents, voire lignes identiques) : on ne peut pas les apparier sur "
        "le seul noMatEns (production, 2026-09)."
    )})

@dataclass
class Doc3ActiviteDetail:
    """Détail d'une activité d'enseignement pour le document 3 (Doc3ActiviteDetailCT)."""
    coNumBranche: Optional[int] = field(default=None, metadata={"description": (
        "Numéro de l'activité d'enseignement (branche) ; 91 à 99 sont les lignes administratives, 95 "
        "(ExPT) et 96 (SEtu) acceptent des attributions (production, 2026-09)."
    )})
    coCategorie: Optional[str] = field(default=None, metadata={"description": (
        "Code de catégorie de l'activité, la même table qu'au Document 2."
    )})
    teNomBranche: Optional[str] = field(default=None, metadata={"description": (
        "Nom de l'activité d'enseignement."
    )})
    noAnneeEtude: Optional[str] = field(default=None, metadata={"description": "Année d'études (un str)."})
    # xs:int in FormationDocument3_v1.xsd (audit D7): zeep returns integers.
    nbPeriodesDoc8: Optional[int] = field(default=None, metadata={"description": (
        "Périodes de la branche au Document 8bis : donnée de référence venant d'un autre document, en "
        "lecture seule."
    )})
    nbPeriodesPrevuesDoc2: Optional[int] = field(default=None, metadata={"description": (
        "Périodes prévues au Document 2, en lecture seule (xs:int : une valeur décimale lève "
        "EtnicResponseError)."
    )})
    nbPeriodesReellesDoc2: Optional[int] = field(default=None, metadata={"description": (
        "Périodes réellement dispensées au Document 2, en lecture seule. Le plafond de l'erreur 1574 "
        "s'applique au total, sur la formation, des attributions sans coDispo, pas à cette branche ; "
        "une branche a été acceptée une fois au-delà de ses périodes réelles."
    )})
    enseignantListe: Optional[Doc3EnseignantList] = field(default=None, metadata={"description": (
        "Les attributions de la branche. Une branche jamais écrite contient une ligne squelette : "
        "attribution 1, ni matricule ni statut, 0 période."
    )})

@dataclass
class Doc3ActiviteListe:
    """Liste des activités d'enseignement pour le document 3 (Doc3ActiviteListeCT)."""
    activite: List[Doc3ActiviteDetail] = field(default_factory=list, metadata={"description": (
        "Toutes les branches du Document 2, lignes 91 à 99 et branches à 0 période comprises "
        "(production, 2026-09)."
    )})

@dataclass
class Doc3EnseignantDetailSave:
    """Attribution d'enseignant à sauvegarder (Doc3EnseignantDetailSaveCT)."""
    coNumAttribution: Optional[int] = field(default=None, metadata={"description": (
        "Numéro d'une attribution lue, renvoyé pour le conserver (TQ, 2026-11-24) ; s'il est omis, le "
        "serveur numérote la ligne. Il ne cible pas une attribution existante : la liste envoyée "
        "remplace la branche."
    )})
    noMatEns: Optional[str] = field(default=None, metadata={
        "description": (
            "Le matricule FWB de l'enseignant (celui de la paie, pas le NISS). Refusé avec 20108 quand "
            "il est inconnu, y compris pour un matricule valide dont l'enseignant n'est pas encore "
            "dans le référentiel des enseignants d'EPROM, alimenté en dehors de ces services : la même "
            "écriture passe une fois le référentiel à jour (production, 2026-09)."
        ),
        "personal_data": True,
    })
    coDispo: Optional[str] = field(default=None, metadata={"description": (
        "Code de disponibilité, deux chiffres (« 05 », « 15 ») ou « BE » ; selon le manuel, un code "
        "inconnu est refusé avec 20109 (non observé). Le laisser à None s'il n'y a pas de "
        "disponibilité particulière ; une ligne avec un coDispo ne compte pas dans le total contrôlé "
        "par l'erreur 1574."
    )})
    teStatut: Optional[str] = field(default=None, metadata={"description": (
        "Code de statut (C, P, A, D, E, X, T) ; selon le manuel, un code inconnu est refusé avec 20110 "
        "(non observé)."
    )})
    nbPeriodesAttribuees: Optional[float] = field(default=None, metadata={"description": (
        "Périodes à attribuer. Sur l'ensemble de la formation, les lignes sans coDispo ne peuvent pas "
        "totaliser plus que les périodes du Document 2 (1574) ; le plafond par branche (1538) n'a pas "
        "été observé."
    )})

@dataclass
class Doc3EnseignantListSave:
    """Liste des attributions d'enseignants à sauvegarder (Doc3EnseignantLstSaveCT)."""
    enseignant: List[Doc3EnseignantDetailSave] = field(default_factory=list, metadata={"description": (
        "La liste complète de la branche : le serveur remplace les attributions de la branche par "
        "cette liste, donc une ligne omise est supprimée. Au moins une ligne (une liste vide est "
        "refusée avant l'envoi) ; on ne sait pas comment vider une branche."
    )})

@dataclass
class Doc3ActiviteDetailSave:
    """Détail d'une activité à sauvegarder (Doc3ActiviteDetailSaveCT).

    Les trois champs sont requis par le XSD (pas de minOccurs="0").
    """
    coNumBranche: int = field(metadata={"description": (
        "Numéro de la branche à écrire ; avec noAnneeEtude, il désigne la branche. On ne sait pas ce "
        "que le serveur répond pour un couple absent du document."
    )})
    noAnneeEtude: str = field(metadata={"description": "Année d'études de la branche à écrire (un str)."})
    enseignantListe: Doc3EnseignantListSave = field(metadata={"description": (
        "La liste complète des attributions de la branche, qui remplace celle qui est enregistrée ; "
        "ajouter_attributions_document_3 envoie aussi les lignes actuelles."
    )})

@dataclass
class Doc3ActiviteListeSave:
    """Liste des activités à sauvegarder (Doc3ActiviteListeSaveCT)."""
    activite: List[Doc3ActiviteDetailSave] = field(default_factory=list, metadata={"description": (
        "Les branches à écrire ; les branches omises ne sont pas touchées."
    )})

@dataclass
class FormationDocument3:
    """Représente un document 3 (attributions d'enseignants)."""
    id: OrganisationId = field(metadata={"description": (
        "L'organisation, telle que la réponse l'identifie (implId compris)."
    )})
    activiteListe: Optional[Doc3ActiviteListe] = field(default=None, metadata={"description": (
        "Les branches et leurs attributions. Lecture refusée avec 20102 tant que, d'après le libellé "
        "de l'erreur, le Doc A et le Document 2 ne sont pas approuvés (refus observés sur TQ et en "
        "production, 2026-11-29). Pas de champ d'approbation : le statut se lit dans "
        "statutDocumentAttributions (lister_formations), absent jusqu'à la première écriture. "
        "Accessible mais jamais écrit, le document se lit comme un squelette, fait de lignes "
        "squelettes."
    )})


# ---------------------------------------------------------------------------
# Modèles SEPS — RechercheEtudiants v1
# ---------------------------------------------------------------------------

@dataclass
class SepsLocalite:
    """Localité (LocaliteType)."""
    code: Optional[str] = None
    description: Optional[str] = None

@dataclass
class SepsAdresse:
    """Adresse postale (AdresseType)."""
    rue: Optional[str] = None
    codePostal: Optional[str] = None
    codePays: Optional[str] = None
    numero: Optional[str] = None
    boite: Optional[str] = None
    extension: Optional[str] = None
    localite: Optional[SepsLocalite] = None
    localiteExtension: Optional[str] = None

@dataclass
class SepsNaissance:
    """Données de naissance (NaissanceType)."""
    date: Optional[str] = None
    codePays: Optional[str] = None
    localite: Optional[SepsLocalite] = None

@dataclass
class SepsDeces:
    """Données de décès (DecesType)."""
    date: Optional[_Date] = None

@dataclass
class EtudiantDetails:
    """Détails d'un étudiant depuis le registre national ou CFWB (EtudiantDetailsType)."""
    niss: Optional[str] = None
    nom: Optional[str] = None
    prenom: Optional[str] = None
    autrePrenom: Optional[List[str]] = None
    sexe: Optional[str] = None                        # Sexe : M | F | X
    naissance: Optional[SepsNaissance] = None
    deces: Optional[SepsDeces] = None
    adresse: Optional[SepsAdresse] = None
    codeNationalite: Optional[str] = None

@dataclass
class Etudiant:
    """Étudiant SEPS avec ses données RN et/ou CFWB (EtudiantType)."""
    cfNum: Optional[str] = None
    rnDetails: Optional[EtudiantDetails] = None
    cfwbDetails: Optional[EtudiantDetails] = None
    bisCreated: Optional[str] = None                      # "O" | "N" : NISS bis créé (enregistrerEtudiant)

# Types Save pour EnregistrerEtudiant / ModifierEtudiant

@dataclass
class SepsNaissanceSave:
    """Données de naissance à envoyer (NaissanceType — date et codePays requis)."""
    date: str                          # format YYYY ou YYYY-MM-DD
    codePays: str
    localite: Optional[SepsLocalite] = None

@dataclass
class SepsAdresseSave:
    """Adresse postale à envoyer (AdresseType — rue, codePostal, codePays requis)."""
    rue: str
    codePostal: str
    codePays: str
    numero: Optional[str] = None
    boite: Optional[str] = None
    extension: Optional[str] = None
    localite: Optional[SepsLocalite] = None
    localiteExtension: Optional[str] = None

@dataclass
class EtudiantDetailsSave:
    """Détails d'un étudiant à envoyer (EtudiantDetailsType — tous les champs optionnels)."""
    niss: Optional[str] = None
    nom: Optional[str] = None
    prenom: Optional[str] = None
    autrePrenom: Optional[List[str]] = None
    sexe: Optional[str] = None                        # Sexe : M | F | X
    naissance: Optional[SepsNaissanceSave] = None
    deces: Optional[SepsDeces] = None
    adresse: Optional[SepsAdresseSave] = None
    codeNationalite: Optional[str] = None

    @classmethod
    def from_details(cls, details: EtudiantDetails) -> "EtudiantDetailsSave":
        """A student record as read, as ``modifier_etudiant`` must send it back.

        ``modifierEtudiant`` erases every optional field left out: this keeps
        them all. A part the record lacks stays ``None`` and is not sent.
        """
        naissance, adresse = details.naissance, details.adresse
        return cls(
            niss=details.niss,
            nom=details.nom,
            prenom=details.prenom,
            autrePrenom=list(details.autrePrenom) if details.autrePrenom else None,
            sexe=details.sexe,
            naissance=SepsNaissanceSave(
                date=naissance.date, codePays=naissance.codePays, localite=naissance.localite,
            ) if naissance else None,
            deces=details.deces,
            adresse=SepsAdresseSave(
                rue=adresse.rue, codePostal=adresse.codePostal, codePays=adresse.codePays,
                numero=adresse.numero, boite=adresse.boite, extension=adresse.extension,
                localite=adresse.localite, localiteExtension=adresse.localiteExtension,
            ) if adresse else None,
            codeNationalite=details.codeNationalite,
        )

# ---------------------------------------------------------------------------
# Modèles Inscription (lecture)
# ---------------------------------------------------------------------------

@dataclass
class SepsDroitInscription:
    """Droit d'inscription (DroitInscriptionType)."""
    indicateurDroitInscription: str                        # "O" | "N"
    exempte: Optional["SepsExempteDroitInscription"] = None
    montant: Optional[str] = None                         # texte libre, si indicateur à "O"

@dataclass
class SepsExempteDroitInscription:
    """Exemption de droit d'inscription (ExempteDroitInscriptionType)."""
    indicateurExempteDroitInscription: str                 # "O" | "N"
    motifExemption: str                                    # C01-C07

@dataclass
class SepsDroitInscriptionSpecifique:
    """Droit d'inscription spécifique (DroitInscriptionSpecifiqueType)."""
    indicateurDroitInscriptionSpecifique: str              # "O" | "N"
    exempte: Optional["SepsExempteDroitInscriptionSpec"] = None
    montant: Optional[str] = None                         # texte libre, si indicateur à "O"

@dataclass
class SepsExempteDroitInscriptionSpec:
    """Exemption de droit d'inscription spécifique."""
    indicateurExempteDroitInscriptionSpec: str             # "O" | "N"
    motifExemptionSpec: str                                # C01-C13, C50

@dataclass
class SepsAdmission:
    """Données d'admission (AdmissionType)."""
    codeAdmission: str                                     # "REUSSITE"|"TITREBEL"|"TITREETR"|"AUTRE"|"AUCUN"
    typeEnseignement: Optional[str] = None
    titreDelivre: Optional[str] = None
    equivalence: Optional[str] = None                     # C01-C04
    valorisationAcquis: Optional[str] = None              # C01-C04, C10-C40, C50

@dataclass
class SepsSanction:
    """Sanction de formation (SanctionType).

    ``codeSectionFlag``, ``codeSection`` (11 caractères) et ``point`` ne sont
    pris en compte que pour une épreuve intégrée ; ``pourcentageAttribue``
    seulement si ``codeSanction`` vaut ``RE``.
    """
    codeSanction: Optional[str] = None                    # "RE"|"AB"|"EH" (facultatif dans le contrat en direct)
    valorisationAcquisSanction: Optional[str] = None      # C00-C05
    motifAbandon: Optional[str] = None                    # TPS|PRO|FAM|SAN|ATT|MEM|FMJ|NUM|AUT|INC
    statutFinFormation: Optional[str] = None              # C01-C06
    pourcentageAttribue: Optional[str] = None
    codeSectionFlag: Optional[bool] = None
    codeSection: Optional[str] = None
    point: Optional[str] = None
    ajournement1Session: Optional[str] = None             # "O" | "N"

@dataclass
class SepsSpecificite:
    """Spécificités d'inscription (SpecificiteDataType — lecture)."""
    regulier1: Optional[str] = None                       # "O" | "N"
    regulier5: Optional[str] = None                       # "O" | "N"
    droitInscription: Optional[SepsDroitInscription] = None
    droitInscriptionSpecifique: Optional[SepsDroitInscriptionSpecifique] = None
    dureeInoccupation: Optional[str] = None               # C00|C06|C12|C24
    situationMenage: Optional[str] = None                 # ISOL|SSEM|A1EM|X
    enfantACharge: Optional[str] = None                   # "O" | "N"
    difficulteHandicap: Optional[str] = None              # "O" | "N" | "X"
    difficulteAutre: Optional[str] = None                 # "O" | "N" | "X"
    admission: Optional[SepsAdmission] = None
    sanction: Optional[SepsSanction] = None
    regulier3: Optional[str] = None                       # "O" | "N", régulier au 3/10

@dataclass
class SepsUE:
    """Unité d'enseignement (UEType — lecture)."""
    noAdministratif: int
    noOrganisation: int
    label: Optional[str] = None
    code: Optional[str] = None
    codeNiveau: Optional[str] = None                      # "SI"|"SS"|"SC"|"SL"
    nombreSemaine: Optional[int] = None
    dateDebut: Optional[str] = None
    dateFin: Optional[str] = None
    fse: Optional[str] = None                             # "O" | "N"
    noOrganisationPrecedent: Optional[str] = None
    activiteDeFormation: Optional[str] = None             # "O" | "N"

@dataclass
class SepsLieuCours:
    """Lieu de cours (LieuCoursType)."""
    codePostal: Optional[str] = None
    ville: Optional[str] = None

@dataclass
class Inscription:
    """Inscription d'un étudiant à une UE (InscriptionType)."""
    cfNum: str
    anneeScolaire: Optional[int] = None
    idEtab: Optional[int] = None
    idImplantation: Optional[int] = None
    dateInscription: Optional[str] = None
    lieuCours: Optional[SepsLieuCours] = None
    statut: Optional[str] = None                          # "DE" | "AN"
    ue: Optional[SepsUE] = None
    specificite: Optional[SepsSpecificite] = None
    audit: Optional["SepsAudit"] = None


@dataclass
class SepsAudit:
    """Traçabilité d'une inscription tenue par le serveur SEPS (AuditType).

    Les dates viennent telles que le serveur les écrit (chaîne ISO, heure
    locale). Absent du contrat du catalogue, présent dans le contrat en direct.
    """
    dateCreation: Optional[str] = None
    utilisateurCreation: Optional[str] = None
    dateModification: Optional[str] = None
    utilisateurModification: Optional[str] = None

# ---------------------------------------------------------------------------
# Modèles Inscription (envoi)
# ---------------------------------------------------------------------------

@dataclass
class SepsUESave:
    """Unité d'enseignement à envoyer (UEInputType)."""
    noAdministratif: int
    noOrganisation: int

@dataclass
class SepsSpecificiteSave:
    """Spécificités d'inscription à envoyer (SpecificiteDataType).

    L'élément d'entrée ``inscription/specificite`` est typé ``SpecificiteDataType``,
    qui porte ``regulier1`` / ``regulier5`` (IndicateurType, "O"/"N"). Le contrat
    du catalogue déclarait aussi un ``SpecificiteDataInputType`` sans eux, jamais
    référencé ; le contrat en direct ne l'a plus.

    ``regulier3`` (régulier au 3/10) n'est accepté que par ``enregistrerInscription``
    en production : le service de recherche et l'environnement TQ ne le
    connaissent pas encore (observé le 2026-11-24).
    """
    regulier1: Optional[str] = None                       # "O" | "N"
    regulier5: Optional[str] = None                       # "O" | "N"
    droitInscription: Optional[SepsDroitInscription] = None
    droitInscriptionSpecifique: Optional[SepsDroitInscriptionSpecifique] = None
    dureeInoccupation: Optional[str] = None               # C00|C06|C12|C24
    situationMenage: Optional[str] = None                 # ISOL|SSEM|A1EM|X
    enfantACharge: Optional[str] = None                   # "O" | "N"
    difficulteHandicap: Optional[str] = None              # "O" | "N" | "X"
    difficulteAutre: Optional[str] = None                 # "O" | "N" | "X"
    admission: Optional[SepsAdmission] = None
    sanction: Optional[SepsSanction] = None
    regulier3: Optional[str] = None                       # "O" | "N", enregistrerInscription seulement

    @classmethod
    def from_specificite(cls, specificite: SepsSpecificite) -> "SepsSpecificiteSave":
        """The specificities as read, every field kept (both types share their fields).

        ``regulier3`` and ``sanction.ajournement1Session`` come back ``None``:
        ``rechercherInscriptions`` never returns them (production, 2026-11-25).
        """
        return cls(**{f.name: getattr(specificite, f.name) for f in fields(cls)})

@dataclass
class InscriptionInputSave:
    """Données d'inscription à envoyer (InscriptionInputType)."""
    dateInscription: str                                   # requis
    statut: str                                            # requis: "DE" | "AN"
    anneeScolaire: Optional[int] = None
    ue: Optional[SepsUESave] = None
    specificite: Optional[SepsSpecificiteSave] = None
    # Champs FSE exigés si l'UE est FSE et l'inscription régulière au 1/10
    # (défaut serveur : True). False les rend facultatifs.
    fse: Optional[bool] = None

@dataclass
class InscriptionInputDataSave:
    """Données complètes d'inscription à envoyer (InscriptionInputDataType)."""
    cfNum: str                                             # requis
    idEtab: int                                            # requis
    idImplantation: int                                    # requis
    codePostalLieuCours: str                               # requis
    inscription: InscriptionInputSave                      # requis

    @classmethod
    def from_inscription(cls, inscription: Inscription) -> "InscriptionInputDataSave":
        """An inscription as read, as ``modifier_inscription`` must send it back.

        ``modifierInscription`` erases every optional field left out: this
        keeps every field ``rechercher_inscriptions`` returns. It cannot keep
        ``regulier3`` nor ``sanction.ajournement1Session``, which the search
        never returns: set them before writing if the inscription has them.
        """
        ue = inscription.ue
        return cls(
            cfNum=inscription.cfNum,
            idEtab=inscription.idEtab,
            idImplantation=inscription.idImplantation,
            codePostalLieuCours=inscription.lieuCours.codePostal if inscription.lieuCours else None,
            inscription=InscriptionInputSave(
                dateInscription=inscription.dateInscription,
                statut=inscription.statut,
                anneeScolaire=inscription.anneeScolaire,
                ue=SepsUESave(ue.noAdministratif, ue.noOrganisation) if ue else None,
                specificite=SepsSpecificiteSave.from_specificite(inscription.specificite)
                if inscription.specificite else None,
            ),
        )

# ---------------------------------------------------------------------------
# Résultats des écritures SEPS
# ---------------------------------------------------------------------------

# Codes of a successful write: 201 creation, 200 modification (or, for a student
# registered by NISS, merge with an existing establishment record).
_SEPS_SUCCESS_CODES = ("201", "200")


@dataclass
class SepsMessage:
    """Un message du bloc retour SEPS (error, warning ou info).

    Le message de version du service (``2.4.6``, « version ») n'est jamais repris.
    """
    niveau: str                                            # "error" | "warning" | "info"
    code: Optional[str] = None
    description: Optional[str] = None


@dataclass
class SepsEcritureResult:
    """Ce que le serveur répond à une écriture SEPS acceptée.

    Un refus lève une ``SepsEtnicError`` : un résultat est toujours un succès.

    Attributes:
        code: Le code principal : ``201`` (création), ``200`` (modification ou,
            pour un étudiant enregistré par NISS, fusion avec une fiche
            existante), sinon le premier code non bloquant reçu, ou ``None``.
        messages: Tous les messages reçus, version du service exclue.
    """
    code: Optional[str]
    messages: List[SepsMessage] = field(default_factory=list)

    @property
    def avertissements(self) -> List[SepsMessage]:
        """Les messages autres que le code de succès (201 / 200)."""
        return [m for m in self.messages if m.code not in _SEPS_SUCCESS_CODES]

    def a_le_code(self, code: str) -> bool:
        """Vrai si le serveur a renvoyé ce code, quel que soit son niveau."""
        return any(m.code == code for m in self.messages)


@dataclass
class EnregistrerEtudiantResult(SepsEcritureResult):
    """Résultat de ``enregistrer_etudiant``.

    Attributes:
        etudiant: L'étudiant tel que le serveur le renvoie.
        bis_cree: ``True`` si le serveur a créé un NISS bis (``bisCreated`` à
            ``O``), ``False`` s'il dit que non, ``None`` s'il ne dit rien.
    """
    etudiant: Optional[Etudiant] = None
    bis_cree: Optional[bool] = None

    @property
    def cree(self) -> bool:
        """Nouvel étudiant, nouveau numéro CF (code 201)."""
        return self.code == "201"

    @property
    def fusionne(self) -> bool:
        """Rattaché à une fiche établissement existante, qui garde son CF (code 200).

        Le manuel « Enregistrer Etudiants 2.3 » décrit cette fusion en mode NISS
        quand un seul doublon (nom, prénom, sexe, date de naissance) existe.
        """
        return self.code == "200"


@dataclass
class ModifierEtudiantResult(SepsEcritureResult):
    """Résultat de ``modifier_etudiant``."""
    etudiant: Optional[Etudiant] = None


@dataclass
class InscriptionResult(SepsEcritureResult):
    """Résultat de ``enregistrer_inscription`` et ``modifier_inscription``."""
    inscription: Optional[Inscription] = None

    @property
    def plus_de_4_ue(self) -> bool:
        """Créée, mais l'étudiant est inscrit dans plus de 4 UE (code 30051)."""
        return self.a_le_code("30051")


# ---------------------------------------------------------------------------
# Notifications SEPS
# ---------------------------------------------------------------------------

@dataclass
class SepsNotification:
    """Changement de signalétique d'un étudiant (NotificationType).

    ``code`` : 02 sexe, 04 nom / prénom, 05 adresse, 06 nationalité, 07 NISS,
    08 statut (voir :class:`~pyetnic.nomenclatures.CodeNotification`). Le code 08
    arrive sans ``description`` : le contrat n'en prévoit pas pour lui (observé en
    production le 2026-11-24).
    """
    id: Optional[int] = None
    cfNum: Optional[str] = None
    date: Optional[str] = None                            # AAAA-MM-JJ
    code: Optional[str] = None
    description: Optional[str] = None
