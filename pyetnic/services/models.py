from dataclasses import dataclass, field, fields
from typing import List, Optional
from datetime import date

# Alias pour les champs nommés `date` : dans le corps de leur classe, le nom désigne déjà la
# valeur par défaut du champ quand l'annotation est évaluée.
_Date = date

# ---------------------------------------------------------------------------
# Types communs
# ---------------------------------------------------------------------------

# Chaque champ des modèles EPROM et SEPS porte son sens dans ``metadata`` (``description``,
# plus ``deprecated`` / ``personal_data`` quand ils s'appliquent) : voir « Métadonnées de
# champ » dans docs/ARCHITECTURE.md. ``dataclasses.field`` est appelé sous son propre nom
# pour que les vérificateurs de types voient encore quels champs sont requis.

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

    ``modifier_organisation`` remplace l'organisation entière : un champ envoyé à ``None``
    revient à sa valeur par défaut (``False`` pour un indicateur) au lieu d'être conservé
    (TQ, 2026-11-24).
    """
    # Redéclarés pour leur seule description : un champ hérité garde sa position.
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
    # Organisation v8. En dernier, pour que la construction positionnelle fonctionne toujours.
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
        "Toujours vrai dans un résultat rendu : depuis 1.0, un refus ou un échec de transport lève une "
        "exception. Gardé pour le code qui le teste."
    )})
    formations: List[Formation] = field(metadata={"description": (
        "Les formations que l'établissement peut organiser, dans l'ordre où ETNIC les renvoie ; avec "
        "lister_formations, une formation non organisée cette année-là est renvoyée avec une liste "
        "organisations vide."
    )})
    messages: List[str] = field(default_factory=list, metadata={"description": (
        "Toujours vide depuis 1.0 : il ne servait qu'au mode permissif retiré (messages d'un appel "
        "refusé), et les avertissements et les infos d'un succès ne sont pas gardés. Gardé pour le code "
        "qui le lit."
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

    Le serveur calcule les deux totaux ; ``Dem``, ``Min`` et ``Exm`` comptent des élèves
    parmi ceux comptés une fois (``nbEleveTot2a5``), et les deux sexes totalisent
    ``nbEleveTot6et8``.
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

    Les totaux, les compteurs qui ne servent plus, les approbations et ``tsMaj`` /
    ``teUserMaj`` ne font pas partie d'une écriture : le serveur les calcule ou les pose.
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
        """La population d'un Document 1 juste lu, telle que :func:`approuver_document_1` doit la renvoyer."""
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

    ``nbEleves5ieme`` est la population comptée au 5/10 de l'UE, ``mtDroitsInscription``
    le montant des droits d'inscription. ``swAppPopD1D`` est l'approbation de la
    population par l'école, ``swAppD1D`` celle de l'administration. Une ligne à 0 avec
    les deux approbations à faux peut être le squelette d'un document jamais écrit, ou un
    document écrit à 0 : seul ``statutDocumentDroitsInscription`` permet de trancher. Les
    métadonnées de chaque champ en disent plus :
    ``dataclasses.fields(Doc1DDroitInscriptionLine)``.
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

    ``nbEleves5ieme`` s'écrit jusqu'à l'approbation de la population,
    ``mtDroitsInscription`` seulement après (erreur 20112 avant, 1546 dans le manuel).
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
    """Ligne à approuver (Doc1DDroitInscriptionApprLineCT) : la population telle que lue."""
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
        """Les lignes d'un document juste lu, telles que l'approbation doit les renvoyer."""
        lines = document.droitInscriptionListe.droitInscription if document.droitInscriptionListe else []
        return cls([Doc1DDroitInscriptionLineAppr(line.coAnnEtude, line.nbEleves5ieme) for line in lines])

@dataclass
class FormationDocument1D:
    """Document 1D : population au 5/10 et droits d'inscription (FormationDocument1DCT)."""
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

    Une activité hors de tout regroupement a ses trois numéros à 0 et un élément
    ``coEtuReg`` vide, que zeep lit ``None`` (exemple du manuel, et TQ, 2026-11-29) :
    ``coEtuReg`` y vaut ``None``, jamais une chaîne.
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
    # Requis dans la réponse, mais vide (None) hors regroupement : pas de valeur par défaut,
    # pour que la construction positionnelle exige toujours les 14 valeurs.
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

    Le sous-type (``coObjFse``, ``teSousTypeInterventionExt``), le projet
    (``coRefPro``) et le numéro d'agrément (``coCriCee``) sont des éléments requis
    dans la réponse, facultatifs à l'écriture, et arrivent vides, lus ``None``, dans
    une partie des interventions (TQ, 2026-11-29 : 24 interventions, chacun des quatre
    vide dans 4 à 10 d'entre elles). Pas de valeur par défaut, pour que la construction
    positionnelle exige toujours chaque valeur.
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

    ``coCategorie``, ``teNomBranche``, ``coAnnEtude`` et ``nbPeriodeBranche`` ne font pas
    partie d'une écriture : ce service ne peut pas les modifier.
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
    # xs:int dans FormationDocument3_v1.xsd (audit D7) : zeep renvoie des entiers.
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
# Modèles SEPS - RechercheEtudiants v1
# ---------------------------------------------------------------------------

@dataclass
class SepsLocalite:
    """Localité (LocaliteType)."""
    code: Optional[str] = field(default=None, metadata={
        "description": (
            "Code INS de la commune ou du district, cinq chiffres, obligatoire pour une localité "
            "belge (manuel 2.3, §3.1.2 ; refus 30076 à l'écriture s'il manque ou est invalide). "
            "Une localité étrangère n'en a pas : il arrive vide, lu None (exemples des manuels). "
            "Référentiel : spec 15 de pyetnic."
        ),
        "personal_data": True,
    })
    description: Optional[str] = field(default=None, metadata={
        "description": (
            "Libellé de la commune ou du lieu (manuel 2.3, §3.1.2), seule donnée d'une localité "
            "étrangère : le RN ne renvoie que le nom d'une ville de naissance hors de Belgique, et "
            "l'écriture l'exige hors de Belgique (30076). La casse varie : un exemple du manuel "
            "2.1.9 (§3.4.1.4.1) écrit la même commune en capitales dans une seule des deux "
            "versions."
        ),
        "personal_data": True,
    })

@dataclass
class SepsAdresse:
    """Adresse postale (AdresseType)."""
    rue: Optional[str] = field(default=None, metadata={
        "description": (
            "Type et nom de la voie (« type et nom de voirie », manuel 2.3, §3.1.8.4) ; numéro et "
            "boîte ont leurs champs. Exigée par le manuel, facultative au contrat de production "
            "(relevé du 2026-11-24) : une réponse peut l'omettre."
        ),
        "personal_data": True,
    })
    codePostal: Optional[str] = field(default=None, metadata={
        "description": (
            "Code postal de la commune, seul élément de l'adresse que le contrat rend obligatoire "
            "; chaîne libre, sans format au contrat."
        ),
        "personal_data": True,
    })
    codePays: Optional[str] = field(default=None, metadata={
        "description": (
            "Code INS (ONSS) du pays, cinq chiffres (« 00150 » pour la Belgique), pas un code ISO "
            "; référentiel dans la spec 15 de pyetnic. Exigé par le manuel, facultatif au contrat "
            "de production (relevé du 2026-11-24) : une réponse peut l'omettre."
        ),
        "personal_data": True,
    })
    numero: Optional[str] = field(default=None, metadata={
        "description": (
            "Numéro de maison, au plus 4 caractères selon le manuel (le contrat ne le borne pas). "
            "Une chaîne : un exemple du manuel 2.3 (§3.3.1.4.1) porte « 01 » dans la version RN et "
            "« 1 » dans la version établissement du même étudiant."
        ),
        "personal_data": True,
    })
    boite: Optional[str] = field(default=None, metadata={
        "description": (
            "Boîte (« boîte postale du numéro », manuel 2.3, §3.1.8.4), au plus 4 caractères selon "
            "le manuel ; facultative."
        ),
        "personal_data": True,
    })
    extension: Optional[str] = field(default=None, metadata={
        "description": (
            "Complément d'adresse, par exemple le nom d'une résidence (« Building Acacias colonne "
            "H » dans le manuel 2.3, §3.1.8.4) ; facultatif."
        ),
        "personal_data": True,
    })
    localite: Optional[SepsLocalite] = field(default=None, metadata={
        "description": (
            "Commune de l'adresse (SepsLocalite) : code INS et libellé pour une commune belge, le "
            "libellé seul ailleurs. Le manuel 2.3 la dit « obligatoire (backEnd) » (§3.1.8.4), le "
            "contrat facultative."
        ),
        "personal_data": True,
    })
    localiteExtension: Optional[str] = field(default=None, metadata={
        "description": (
            "Précision sur la localité, par exemple un lieu-dit (manuel 2.3, §3.1.8.4) ; "
            "facultative. Dans les exemples de réponse des manuels 2.1.9 et 2.3, elle répète le "
            "nom de la commune."
        ),
        "personal_data": True,
    })

@dataclass
class SepsNaissance:
    """Données de naissance (NaissanceType)."""
    date: Optional[str] = field(default=None, metadata={
        "description": (
            "Date de naissance, « AAAA-MM-JJ » ou l'année seule, « AAAA », quand les "
            "administrations ne connaissent que l'année (IncompleteDateType, manuel 2.3, §3.1.7) : "
            "un str, pas un datetime.date. Obligatoire au contrat."
        ),
        "personal_data": True,
    })
    codePays: Optional[str] = field(default=None, metadata={
        "description": (
            "Code INS (ONSS) du pays de naissance, cinq chiffres (« 00150 » pour la Belgique ; "
            "spec 15 de pyetnic). Obligatoire au contrat, il arrive pourtant vide, lu None, dans "
            "un exemple de réponse de rechercherEtudiants (version RN, manuel 2.1.9, §3.4.2.4.1)."
        ),
        "personal_data": True,
    })
    localite: Optional[SepsLocalite] = field(default=None, metadata={
        "description": (
            "Lieu de naissance (SepsLocalite) ; pour une naissance à l'étranger, le RN ne renvoie "
            "que le nom de la ville, sans code (manuel 2.3, §3.1.8.2). Le manuel le dit « "
            "obligatoire (backEnd) », le contrat facultatif, et il manque dans un exemple de "
            "réponse de rechercherEtudiants (manuel 2.1.9, §3.4.2.4.1)."
        ),
        "personal_data": True,
    })

@dataclass
class SepsDeces:
    """Données de décès (DecesType)."""
    date: Optional[_Date] = field(default=None, metadata={
        "description": (
            "Date de décès, complète (xs:date, un datetime.date), à la différence de la date de "
            "naissance ; DecesType n'a pas d'autre champ. Les manuels n'en montrent aucun exemple "
            "; à l'écriture, le manuel 2.3 prévoit le refus 30068 (« validation deceasedDate ») "
            "sans en donner la règle."
        ),
        "personal_data": True,
    })

@dataclass
class EtudiantDetails:
    """Détails d'un étudiant depuis le registre national ou CFWB (EtudiantDetailsType)."""
    niss: Optional[str] = field(default=None, metadata={
        "description": (
            "NISS : numéro de registre national ou du registre des étrangers (manuel 2.3, §3.1.3), "
            "ou NISS bis créé lors d'un enregistrement en mode DETAILS (appel BCED PUBLISHPERSON, "
            "Etudiant.bisCreated). Onze chiffres, tirets facultatifs au contrat ; les exemples de "
            "réponse des manuels l'écrivent sans tirets. Un NISS remplacé est signalé par 30401 "
            "(NissMutationError)."
        ),
        "personal_data": True,
    })
    nom: Optional[str] = field(default=None, metadata={
        "description": (
            "Nom de la personne, 1 à 80 caractères au contrat (NomType). Avec le prénom, le sexe "
            "et la date de naissance, il sert à la recherche par nom et à la détection des "
            "doublons."
        ),
        "personal_data": True,
    })
    prenom: Optional[str] = field(default=None, metadata={
        "description": (
            "Prénom, au plus 50 caractères ; il peut être vide (PrenomType, manuel 2.3, §3.1.5) et "
            "se lit alors None. Les prénoms suivants sont dans autrePrenom."
        ),
        "personal_data": True,
    })
    autrePrenom: Optional[List[str]] = field(default=None, metadata={
        "description": (
            "Les autres prénoms, trois au plus au contrat, dans l'ordre de la réponse ; un seul se "
            "lit aussi en liste. None quand il n'y en a aucun, jamais une liste vide."
        ),
        "personal_data": True,
    })
    sexe: Optional[str] = field(default=None, metadata={
        "description": (
            "Sexe : « M » (masculin), « F » (féminin) ou « X » (autre), énumération SexeType du "
            "contrat, sens selon le manuel 2.3, §3.1.6 ; lu en str, pas en enum Sexe "
            "(pyetnic.nomenclatures), qui porte les mêmes valeurs."
        ),
        "personal_data": True,
    })
    naissance: Optional[SepsNaissance] = field(default=None, metadata={
        "description": (
            "Date, pays et lieu de naissance (SepsNaissance) ; None quand la réponse n'en porte "
            "pas."
        ),
        "personal_data": True,
    })
    deces: Optional[SepsDeces] = field(default=None, metadata={
        "description": (
            "Décès (SepsDeces), absent de tous les exemples des manuels ; None quand la réponse "
            "n'en porte pas."
        ),
        "personal_data": True,
    })
    adresse: Optional[SepsAdresse] = field(default=None, metadata={
        "description": "Adresse de résidence (SepsAdresse) ; None quand la réponse n'en porte pas.",
        "personal_data": True,
    })
    codeNationalite: Optional[str] = field(default=None, metadata={
        "description": (
            "Code INS de la nationalité, cinq chiffres (« 00150 » pour la nationalité belge), "
            "colonne CO_NATIO_ID du référentiel (spec 15 de pyetnic) : il diffère du code pays "
            "pour 43 entrées, surtout des territoires rattachés à la nationalité d'un autre pays ; "
            "ne pas le déduire du pays. Vide, lu None, dans un exemple de réponse du manuel 2.1.9 "
            "(version RN, §3.4.2.4.1)."
        ),
        "personal_data": True,
    })

@dataclass
class Etudiant:
    """Étudiant SEPS avec ses données RN et/ou CFWB (EtudiantType)."""
    cfNum: Optional[str] = field(default=None, metadata={
        "description": (
            "Numéro Communauté française de l'étudiant, son identifiant SEPS (lire_etudiant, "
            "inscriptions) : 1 à 10 chiffres, un tiret et deux chiffres de contrôle. None pour une "
            "personne connue du seul RN, à enregistrer avant toute inscription "
            "(rechercher_etudiants par NISS, production, 2026-11-24, 20 cas)."
        ),
        "personal_data": True,
    })
    rnDetails: Optional[EtudiantDetails] = field(default=None, metadata={
        "description": (
            "Version Registre national / BCSS de la signalétique ; modifier_etudiant ne la touche "
            "pas. None quand l'étudiant n'en a pas (« parfois », manuel 2.3, §3.1.8), par exemple "
            "enregistré en mode DETAILS sans être trouvé à la BCED avec createBisFlag à faux, ou "
            "enregistré comme doublon (doubleFlag vrai). Après la création d'un NISS bis, elle "
            "porte la version bis (manuel 2.3, §3.3.1.1.2)."
        ),
        "personal_data": True,
    })
    cfwbDetails: Optional[EtudiantDetails] = field(default=None, metadata={
        "description": (
            "Version établissement de la signalétique, la seule que modifier_etudiant change ; "
            "elle peut être identique à rnDetails, et complétée par les données de la BCSS (manuel "
            "2.3, §3.1.8). None pour une personne connue du seul RN, sans cfNum (production, "
            "2026-11-24)."
        ),
        "personal_data": True,
    })
    bisCreated: Optional[str] = field(default=None, metadata={"description": (
        "« O » quand l'enregistrement en mode DETAILS a créé un NISS bis (personne introuvable à "
        "la BCED, createBisFlag vrai par défaut), d'après l'exemple de réponse du manuel 2.3 "
        "(§3.3.1.4.1). « N » est supposé, non observé ; on ne sait pas si les lectures le "
        "renvoient. Lu en booléen par EnregistrerEtudiantResult.bis_cree."
    )})

# Types Save pour EnregistrerEtudiant / ModifierEtudiant

@dataclass
class SepsNaissanceSave:
    """Données de naissance à envoyer (NaissanceType : date et codePays requis)."""
    date: str = field(metadata={
        "description": (
            "Date de naissance, « AAAA-MM-JJ » ou l'année seule, « AAAA » (IncompleteDateType), un "
            "str ; requise dès que la naissance est envoyée. Refus : 30065 (« validation birthDate "
            "»)."
        ),
        "personal_data": True,
    })
    codePays: str = field(metadata={
        "description": (
            "Code INS du pays de naissance, cinq chiffres (« 00150 » pour la Belgique ; spec 15 de "
            "pyetnic), requis dès que la naissance est envoyée. Sans niss, il fixe ce que la "
            "localité doit porter : le code INS pour la Belgique, sinon la description (manuel "
            "2.3, §3.3.1.2.1). Refus : 30066 (« validation birthCountry »)."
        ),
        "personal_data": True,
    })
    localite: Optional[SepsLocalite] = field(default=None, metadata={
        "description": (
            "Localité de naissance (SepsLocalite) : sans niss, son code INS si le pays est la "
            "Belgique, sinon sa description (manuel 2.3, §3.3.1.2.1). Refus : 30067 si elle "
            "manque, 30076 si le code est absent ou invalide en Belgique ou la description vide "
            "ailleurs. None : non envoyée ; 30067 laisse attendre un refus plutôt que l'effacement "
            "de la règle générale (§3.3.2.1), non observé."
        ),
        "personal_data": True,
    })

@dataclass
class SepsAdresseSave:
    """Adresse postale à envoyer (AdresseType : rue, codePostal, codePays requis)."""
    rue: str = field(metadata={
        "description": (
            "Type et nom de la voie. Requise par ce modèle, comme par le manuel 2.3 à "
            "l'enregistrement sans NISS, alors que le contrat de production la rend facultative "
            "(relevé du 2026-11-24). Refus : 30071 (« validation addressStreet »)."
        ),
        "personal_data": True,
    })
    codePostal: str = field(metadata={
        "description": (
            "Code postal de la commune, obligatoire au contrat. Refus : 30075 (« validation "
            "addressPostal »)."
        ),
        "personal_data": True,
    })
    codePays: str = field(metadata={
        "description": (
            "Code INS du pays, cinq chiffres (« 00150 » pour la Belgique ; spec 15 de pyetnic) ; "
            "hors de Belgique, la description de la localité devient obligatoire. Requis par ce "
            "modèle et par le manuel, facultatif au contrat de production (2026-11-24). Refus : "
            "30078 (« validation addressCountry »)."
        ),
        "personal_data": True,
    })
    numero: Optional[str] = field(default=None, metadata={
        "description": (
            "Numéro de maison, au plus 4 caractères selon le manuel. None : non envoyé, donc "
            "effacé par modifier_etudiant."
        ),
        "personal_data": True,
    })
    boite: Optional[str] = field(default=None, metadata={
        "description": (
            "Boîte, au plus 4 caractères selon le manuel. Refus : 30073 (« validation addressBox "
            "»). None : non envoyée, donc effacée par modifier_etudiant."
        ),
        "personal_data": True,
    })
    extension: Optional[str] = field(default=None, metadata={
        "description": (
            "Complément d'adresse (nom de résidence, par exemple). Refus : 30074 (« validation "
            "addressStreetAdditional »). None : non envoyé, donc effacé par modifier_etudiant."
        ),
        "personal_data": True,
    })
    localite: Optional[SepsLocalite] = field(default=None, metadata={
        "description": (
            "Commune de l'adresse (SepsLocalite) : code INS pour une commune belge, description "
            "exigée hors de Belgique (manuel 2.3, §3.3.1.2.1). Refus : 30067 si elle manque, 30076 "
            "si le code est absent ou invalide en Belgique ou la description vide ailleurs. None : "
            "non envoyée ; 30067 laisse attendre un refus plutôt que l'effacement de la règle "
            "générale (§3.3.2.1), non observé."
        ),
        "personal_data": True,
    })
    localiteExtension: Optional[str] = field(default=None, metadata={
        "description": (
            "Précision sur la localité, un lieu-dit par exemple. Refus : 30077 (« validation "
            "addressCityAdditional »). None : non envoyée, donc effacée par modifier_etudiant."
        ),
        "personal_data": True,
    })

@dataclass
class EtudiantDetailsSave:
    """Détails d'un étudiant à envoyer (EtudiantDetailsType : tous les champs optionnels)."""
    niss: Optional[str] = field(default=None, metadata={
        "description": (
            "NISS, onze chiffres, tirets facultatifs, contrôlé modulo 97 (30040) ; en mode NISS il "
            "suffit, ETNIC lisant le reste au RN. Sans lui, nom, sexe, date et pays de naissance "
            "deviennent obligatoires, plus, à l'enregistrement, la localité de naissance, "
            "l'adresse et codeNationalite (manuel 2.3, §3.3.1.2.1 et §3.3.2.2.1). None : non "
            "envoyé, donc effacé par modifier_etudiant d'après la règle générale du manuel "
            "(§3.3.2.1), non observé pour le NISS."
        ),
        "personal_data": True,
    })
    nom: Optional[str] = field(default=None, metadata={
        "description": (
            "Nom, 1 à 80 caractères ; obligatoire quand niss n'est pas fourni, à l'enregistrement "
            "comme à la modification (manuel 2.3), et critère de la détection des doublons. Refus "
            ": 30060 (« validation lastName »). None : non envoyé ; sans niss, c'est un champ "
            "obligatoire manquant, avec niss modifier_etudiant l'efface (manuel 2.3, §3.3.2.1)."
        ),
        "personal_data": True,
    })
    prenom: Optional[str] = field(default=None, metadata={
        "description": (
            "Prénom, au plus 50 caractères, peut être vide ; critère de la détection des doublons "
            "selon le texte du manuel 2.3 (§3.3.1.1.1), mais pas de la recherche du mode DETAILS "
            "(nom de recherche, date de naissance, sexe). Refus : 30061 (« validation firstName "
            "»). None : non envoyé, donc effacé par modifier_etudiant."
        ),
        "personal_data": True,
    })
    autrePrenom: Optional[List[str]] = field(default=None, metadata={
        "description": (
            "Autres prénoms, trois au plus (50 caractères chacun). Refus : 30062 (« validation "
            "otherFirstName »). None : non envoyés, donc effacés par modifier_etudiant."
        ),
        "personal_data": True,
    })
    sexe: Optional[str] = field(default=None, metadata={
        "description": (
            "Sexe : « M », « F » ou « X » (autre), voir l'enum Sexe de pyetnic.nomenclatures ; "
            "obligatoire quand niss n'est pas fourni, à l'enregistrement comme à la modification "
            "(manuel 2.3). Refus : 30063 (« validation genderCode »). None : non envoyé ; sans "
            "niss, c'est un champ obligatoire manquant, avec niss modifier_etudiant l'efface "
            "(manuel 2.3, §3.3.2.1)."
        ),
        "personal_data": True,
    })
    naissance: Optional[SepsNaissanceSave] = field(default=None, metadata={
        "description": (
            "Naissance (SepsNaissanceSave), obligatoire quand niss n'est pas fourni, à "
            "l'enregistrement comme à la modification (manuel 2.3) ; refus : 30064 à 30067. "
            "mettre_a_jour_etudiant remplace en entier la naissance lue par celle donnée. None : "
            "non envoyée ; sans niss, c'est un champ obligatoire manquant, avec niss "
            "modifier_etudiant l'efface (manuel 2.3, §3.3.2.1)."
        ),
        "personal_data": True,
    })
    deces: Optional[SepsDeces] = field(default=None, metadata={
        "description": (
            "Décès (SepsDeces) ; le manuel ne dit pas quand l'envoyer. Refus : 30068 (« validation "
            "deceasedDate »). None : non envoyé, donc effacé par modifier_etudiant."
        ),
        "personal_data": True,
    })
    adresse: Optional[SepsAdresseSave] = field(default=None, metadata={
        "description": (
            "Adresse de résidence (SepsAdresseSave), obligatoire à l'enregistrement quand niss "
            "n'est pas fourni (manuel 2.3, §3.3.1.2.1). mettre_a_jour_etudiant remplace en entier "
            "l'adresse lue par celle donnée. None : non envoyée, donc effacée par "
            "modifier_etudiant (§3.3.2.1), sauf sans niss : obligatoire en création, elle le reste "
            "en modification selon la même règle."
        ),
        "personal_data": True,
    })
    codeNationalite: Optional[str] = field(default=None, metadata={
        "description": (
            "Code INS de la nationalité, cinq chiffres : « 00150 » pour la nationalité belge, pas "
            "« BE » comme l'exemple du manuel 2.3, §3.3.1.2.2.2 (spec 15 de pyetnic). Obligatoire "
            "à l'enregistrement quand niss n'est pas fourni (manuel 2.3) ; pyetnic ne le valide "
            "pas. None : non envoyé, donc effacé par modifier_etudiant (§3.3.2.1), sauf sans niss "
            ": obligatoire en création, il le reste en modification selon la même règle."
        ),
        "personal_data": True,
    })

    @classmethod
    def from_details(cls, details: EtudiantDetails) -> "EtudiantDetailsSave":
        """Une signalétique lue, telle que ``modifier_etudiant`` doit la renvoyer.

        ``modifierEtudiant`` efface tout champ facultatif omis : cette méthode les garde
        tous. Une partie absente de la signalétique reste ``None`` et n'est pas envoyée.

        Un champ requis par ``SepsNaissanceSave`` ou ``SepsAdresseSave`` que la
        lecture rend vide (``naissance.codePays``, ``adresse.rue``, ``adresse.codePays``,
        facultatifs au contrat de lecture) reste ``None`` : zeep refuse alors l'envoi
        avant tout appel (``EtnicValidationError``). Un exemple du manuel 2.1.9 montre
        un ``codePays`` de naissance vide ; non observé en production.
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
    indicateurDroitInscription: str = field(metadata={"description": (
        "« O » si le droit d'inscription doit être perçu (manuel), « N » sinon ; obligatoire dans "
        "le bloc. Ne peut pas être à « O » en même temps que l'indicateur d'exemption (30033)."
    )})
    exempte: Optional["SepsExempteDroitInscription"] = field(default=None, metadata={"description": (
        "L'exemption du droit d'inscription (« si l'étudiant est exempté », manuel) : son "
        "indicateur et son motif. Facultative ; None quand l'inscription n'en porte pas."
    )})
    montant: Optional[str] = field(default=None, metadata={"description": (
        "Montant du droit d'inscription : « champs texte facultatif si indicateurDroitInscription "
        "est O » (manuel), sans format ni unité documentés. Omis dans une modification, il est "
        "effacé (vérifié en production, 2026-11-25)."
    )})

@dataclass
class SepsExempteDroitInscription:
    """Exemption de droit d'inscription (ExempteDroitInscriptionType)."""
    indicateurExempteDroitInscription: str = field(metadata={"description": (
        "« O » si l'étudiant est exempté du droit d'inscription, « N » sinon. Exclusif de "
        "indicateurDroitInscription : les deux à « O » sont refusés (30033)."
    )})
    motifExemption: str = field(metadata={
        "description": (
            "Motif de l'exemption : C01 (mineur soumis à l'obligation scolaire), C02 (chômeur "
            "complet indemnisé), C03 (étudiant avec handicap reconnu), C04 (bénéficiaire du revenu "
            "d'intégration), C05 (personnel enseignant en formation continuée ou recyclage), C06 "
            "(obligation d'une autorité publique), C07 (autre) ; enum MotifExemption. Obligatoire "
            "dans le bloc, mais interprété seulement si indicateurExempteDroitInscription est à « "
            "O » (manuel)."
        ),
        "sensitive_data": True,
    })

@dataclass
class SepsDroitInscriptionSpecifique:
    """Droit d'inscription spécifique (DroitInscriptionSpecifiqueType)."""
    indicateurDroitInscriptionSpecifique: str = field(metadata={"description": (
        "« O » si le droit d'inscription spécifique (DIS) doit être perçu (manuel), « N » sinon. "
        "Un bloc DIS omis à l'écriture s'est relu à « N » (observé une fois, 2026-11-25, "
        "ressortissant belge) : un « O » est une déclaration positive, pas une valeur neutre."
    )})
    exempte: Optional["SepsExempteDroitInscriptionSpec"] = field(default=None, metadata={"description": (
        "L'exemption du droit d'inscription spécifique : son indicateur et son motif. Facultative "
        "; None quand l'inscription n'en porte pas."
    )})
    montant: Optional[str] = field(default=None, metadata={"description": (
        "Montant du droit d'inscription spécifique : « champs texte facultatif si "
        "indicateurDroitInscriptionSpecifique est O » (manuel), sans format ni unité documentés."
    )})

@dataclass
class SepsExempteDroitInscriptionSpec:
    """Exemption de droit d'inscription spécifique."""
    indicateurExempteDroitInscriptionSpec: str = field(metadata={"description": (
        "« O » si l'étudiant est exempté du droit d'inscription spécifique, « N » sinon. Exclusif "
        "de indicateurDroitInscriptionSpecifique : les deux à « O » sont refusés (30033, d'après "
        "le manuel)."
    )})
    motifExemptionSpec: str = field(metadata={
        "description": (
            "Motif de l'exemption du DIS : C01 à C13, ou C50 « Séjour limité aux études » (contrat "
            "de production, manuel 2.4) ; enum MotifExemptionSpec, libellés dans la spec 11 de "
            "pyetnic. Une autre table que celle de motifExemption malgré les mêmes codes C01 à C07 "
            "; obligatoire dans le bloc, interprété seulement si l'exemption est à « O » (manuel)."
        ),
        "sensitive_data": True,
    })

@dataclass
class SepsAdmission:
    """Données d'admission (AdmissionType)."""
    codeAdmission: str = field(metadata={"description": (
        "Type d'admission : REUSSITE (certificat de réussite d'UE), TITREBEL / TITREETR (titre "
        "d'études en Belgique / hors Belgique), AUTRE, ou AUCUN (« aucun titre requis », manuel "
        "2.4 ; champs admis non documentés, non observé). Chaque code n'admet que ses champs "
        "complémentaires (30026 à 30029) ; enum CodeAdmission."
    )})
    typeEnseignement: Optional[str] = field(default=None, metadata={"description": (
        "Type d'enseignement du titre, obligatoire avec TITREBEL : PRI (primaire) ; secondaire "
        "inférieur ou supérieur, SIPE / SSPE (plein exercice) et SIPS / SSPS (promotion sociale) ; "
        "supérieur court ou long, SCPE / SLPE (plein exercice) et SCPS / SLPS (promotion sociale). "
        "Enum TypeEnseignement."
    )})
    titreDelivre: Optional[str] = field(default=None, metadata={"description": (
        "Titre délivré, obligatoire avec TITREBEL : un des 23 codes de l'enum TitreDelivre (CEB, "
        "CE1D, CESS, BES, BACH, MAST...), admis selon typeEnseignement d'après une table du manuel "
        "; une paire qui ne concorde pas est refusée (30035)."
    )})
    equivalence: Optional[str] = field(default=None, metadata={"description": (
        "Équivalence du titre obtenu hors Belgique, obligatoire avec TITREETR : C01 (secondaire "
        "inférieur), C02 (secondaire supérieur), C03 (supérieur), C04 (CEB). Enum Equivalence."
    )})
    valorisationAcquis: Optional[str] = field(default=None, metadata={"description": (
        "Valorisation des acquis, obligatoire avec AUTRE : C01 à C04 (admission ou dispense V1 à "
        "V4, formelle), C10 (VANFI, test ou épreuve), C20 (VANFI, dossier), C30 (autres), C40 "
        "(aucun titre requis), C50 (« inconnu », seulement pour les années scolaires antérieures à "
        "2023). Enum ValorisationAcquis."
    )})

@dataclass
class SepsSanction:
    """Sanction de formation (SanctionType).

    ``codeSectionFlag``, ``codeSection`` (11 caractères) et ``point`` ne sont
    pris en compte que pour une épreuve intégrée ; ``pourcentageAttribue``
    seulement si ``codeSanction`` vaut ``RE``.
    """
    codeSanction: Optional[str] = field(default=None, metadata={"description": (
        "Sanction de l'UE : RE (réussite), AB (abandon), EH (échec) ; enum CodeSanction. "
        "Facultatif depuis le manuel 2.4 (obligatoire au manuel 2.1.9)."
    )})
    valorisationAcquisSanction: Optional[str] = field(default=None, metadata={"description": (
        "Valorisation des acquis de la sanction, obligatoire quand codeSanction vaut RE : C00 "
        "(réussite), C01 à C04 (valorisation des acquis formels V1 à V4), C05 (VANFI, test ou "
        "épreuves). Enum ValorisationAcquisSanction, distincte de ValorisationAcquis."
    )})
    motifAbandon: Optional[str] = field(default=None, metadata={"description": (
        "Motif d'abandon, obligatoire quand codeSanction vaut AB : TPS (manque de temps), PRO "
        "(raisons professionnelles), FAM (familiales), SAN (santé), ATT (formation ne "
        "correspondant pas aux attentes), MEM (mise à l'emploi), FMJ (force majeure), NUM "
        "(fracture numérique), AUT (autres), INC (inconnu) ; enum MotifAbandon."
    )})
    statutFinFormation: Optional[str] = field(default=None, metadata={
        "description": (
            "Statut de fin de formation, pour une UE FSE seulement : C01 (mise à l'emploi), C02 / "
            "C03 (poursuite d'une formation dans / hors du cadre du PI), C04 (aide à la recherche "
            "d'emploi), C05 (réorientation vers un autre type d'action), C06 (fin de formation "
            "sans suite connue). Enum StatutFinFormation."
        ),
        "sensitive_data": True,
    })
    pourcentageAttribue: Optional[str] = field(default=None, metadata={"description": (
        "Pourcentage attribué, texte libre (xs:string) au format non documenté ; « ne peut être "
        "présent que si CodeSanction est RE » (manuel, ajout du 23/09/2024)."
    )})
    codeSectionFlag: Optional[bool] = field(default=None, metadata={"description": (
        "Booléen (xs:boolean, pas « O » / « N ») : à vrai, codeSection doit être rempli ; faux par "
        "défaut selon le manuel. Pris en compte seulement pour une épreuve intégrée."
    )})
    codeSection: Optional[str] = field(default=None, metadata={"description": (
        "Code de section, une chaîne d'exactement 11 caractères (CodeSectionType). Pris en compte "
        "seulement pour une épreuve intégrée, exigé quand codeSectionFlag est vrai ; le manuel ne "
        "dit pas de quel code il s'agit."
    )})
    point: Optional[str] = field(default=None, metadata={"description": (
        "Texte libre facultatif (xs:string), pris en compte seulement pour une épreuve intégrée ; "
        "le manuel n'en dit pas plus (ni sens précis, ni échelle, ni format)."
    )})
    ajournement1Session: Optional[str] = field(default=None, metadata={"description": (
        "« O » / « N », au seul contrat de production d'enregistrerInscription (ni TQ ni "
        "rechercherInscriptions) ; le manuel 2.4 rev 16.0 n'en donne que le type : sens supposé "
        "(ajournement en première session), non documenté, non observé. Absent des réponses de "
        "rechercherInscriptions (production, 2026-11-25) : None à la lecture, et une modification "
        "qui ne le redonne pas l'efface."
    )})

@dataclass
class SepsSpecificite:
    """Spécificités d'inscription (SpecificiteDataType, lecture)."""
    regulier1: Optional[str] = field(default=None, metadata={"description": (
        "« O » si l'étudiant est régulier au 1er dixième de l'UE, « N » sinon. À l'écriture, « N » "
        "par défaut s'il est absent, « O » si l'inscription est enregistrée après la validation au "
        "1/10 ; figé une fois l'UE validée au 1/10 (30079), d'après le manuel."
    )})
    regulier5: Optional[str] = field(default=None, metadata={"description": (
        "« O » si l'étudiant est régulier au 5e dixième de l'UE, « N » sinon ; « N » par défaut "
        "s'il est absent à l'écriture. Figé une fois l'UE validée au 5/10 (30080), d'après le "
        "manuel."
    )})
    droitInscription: Optional[SepsDroitInscription] = field(default=None, metadata={"description": (
        "Le droit d'inscription (DI) : s'il doit être perçu, son montant, ou l'exemption et son "
        "motif. Facultatif ; None quand l'inscription n'en porte pas."
    )})
    droitInscriptionSpecifique: Optional[SepsDroitInscriptionSpecifique] = field(default=None, metadata={"description": (
        "Le droit d'inscription spécifique (DIS), réservé selon le manuel aux étudiants de "
        "nationalité hors CEE (30023). Contrôle non appliqué en production : indicateur « O » "
        "accepté pour des ressortissants de l'UE (2026, fréquence non relevée)."
    )})
    dureeInoccupation: Optional[str] = field(default=None, metadata={
        "description": (
            "Durée d'inoccupation, donnée FSE : C00 (< 6 mois), C06 (> 6 et < 12 mois), C12 (> 12 "
            "et < 24 mois), C24 (> 24 mois) ; enum DureeInoccupation. Exigée pour une UE FSE "
            "(30021), sauf envoi avec fse à faux ou inscription non régulière au 1/10 ; refusée "
            "pour une UE non FSE (30022)."
        ),
        "sensitive_data": True,
    })
    situationMenage: Optional[str] = field(default=None, metadata={
        "description": (
            "Situation du ménage, donnée FSE : ISOL (isolé), SSEM (ménage sans emploi), A1EM "
            "(ménage dont au moins une personne occupe un emploi), X (n'accepte pas de préciser) ; "
            "enum SituationMenage. Exigée pour une UE FSE (30021), sauf envoi avec fse à faux ou "
            "inscription non régulière au 1/10 ; refusée pour une UE non FSE (30022)."
        ),
        "sensitive_data": True,
    })
    enfantACharge: Optional[str] = field(default=None, metadata={
        "description": (
            "Enfant à charge, « O » ou « N » (le manuel n'en dit pas plus) ; donnée FSE. Exigée "
            "pour une UE FSE (30021), sauf envoi avec fse à faux ou inscription non régulière au "
            "1/10 ; refusée pour une UE non FSE (30022)."
        ),
        "sensitive_data": True,
    })
    difficulteHandicap: Optional[str] = field(default=None, metadata={
        "description": (
            "Difficulté liée à un handicap, d'après le nom du champ (le manuel n'en dit pas plus) "
            ": « O », « N » ou « X » (« N'accepte pas de préciser ») ; donnée FSE. Exigée pour une "
            "UE FSE (30021), sauf envoi avec fse à faux ou inscription non régulière au 1/10 ; "
            "refusée pour une UE non FSE (30022)."
        ),
        "sensitive_data": True,
    })
    difficulteAutre: Optional[str] = field(default=None, metadata={
        "description": (
            "Autre difficulté, d'après le nom du champ (le manuel n'en dit pas plus) : « O », « N "
            "» ou « X » (« N'accepte pas de préciser ») ; donnée FSE. Exigée pour une UE FSE "
            "(30021), sauf envoi avec fse à faux ou inscription non régulière au 1/10 ; refusée "
            "pour une UE non FSE (30022)."
        ),
        "sensitive_data": True,
    })
    admission: Optional[SepsAdmission] = field(default=None, metadata={"description": (
        "Les données d'admission : codeAdmission et les champs complémentaires qu'il exige. "
        "Obligatoire à l'écriture (30025 si absent, d'après le manuel)."
    )})
    sanction: Optional[SepsSanction] = field(default=None, metadata={"description": (
        "La sanction de l'UE pour l'étudiant (réussite, abandon ou échec) et ses compléments ; "
        "facultative. Son ajournement1Session n'est jamais lu (rechercherInscriptions, production, "
        "2026-11-25)."
    )})
    regulier3: Optional[str] = field(default=None, metadata={"description": (
        "Régularité au 3e dixième (« O » / « N »), au seul contrat de production "
        "d'enregistrerInscription (manuel 2.4 rev 16.0 ; ni TQ ni rechercherInscriptions) ; ni "
        "verrou ni code d'erreur documentés, défaut incertain. Absent des réponses de "
        "rechercherInscriptions et lu vide dans une réponse de modifierInscription (production, "
        "2026-11-25) : None à la lecture, et une modification qui ne le redonne pas l'efface."
    )})

@dataclass
class SepsUE:
    """Unité d'enseignement (UEType, lecture)."""
    noAdministratif: int = field(metadata={"description": (
        "Numéro administratif de l'UE, le numAdmFormation de la formation dans EPROM (entier, "
        "32767 au plus)."
    )})
    noOrganisation: int = field(metadata={"description": (
        "Numéro d'organisation de l'UE, le numOrganisation de l'organisation EPROM (entier, 32767 "
        "au plus) ; avec noAdministratif, il identifie l'UE de l'inscription."
    )})
    label: Optional[str] = field(default=None, metadata={"description": (
        "Libellé de l'UE (250 caractères au plus)."
    )})
    code: Optional[str] = field(default=None, metadata={"description": (
        "« Le code du cours » (manuel) : 24 chiffres dans les exemples des manuels, à ne pas "
        "confondre avec le codeFormation d'EPROM. Composition déduite de ces exemples, non "
        "documentée : année (4 chiffres), idEtab (10), noAdministratif (5), noOrganisation (5)."
    )})
    codeNiveau: Optional[str] = field(default=None, metadata={"description": (
        "Niveau de l'UE : SI (secondaire inférieur), SS (secondaire supérieur), SC (supérieur "
        "court), SL (supérieur long). Enum CodeNiveau."
    )})
    nombreSemaine: Optional[int] = field(default=None, metadata={"description": (
        "Nombre de semaines de l'UE (manuel), un entier ; le manuel ne dit pas comment il est "
        "établi."
    )})
    dateDebut: Optional[str] = field(default=None, metadata={"description": (
        "Date de début de l'UE, une chaîne « AAAA-MM-JJ » (DateType, 10 caractères au plus, pas "
        "xs:date) que pyetnic ne convertit pas."
    )})
    dateFin: Optional[str] = field(default=None, metadata={"description": (
        "Date de fin de l'UE, une chaîne « AAAA-MM-JJ » (DateType, pas xs:date) que pyetnic ne "
        "convertit pas. Une inscription a été acceptée cinq jours après la fin de l'UE (observé "
        "une fois, 2026-11-25)."
    )})
    fse: Optional[str] = field(default=None, metadata={"description": (
        "« O » si l'UE est FSE, « N » sinon. Une UE FSE rend obligatoires les données FSE de "
        "specificite (30021), sauf envoi avec fse à faux ou inscription non régulière au 1/10 ; "
        "une UE non FSE les refuse (30022)."
    )})
    noOrganisationPrecedent: Optional[str] = field(default=None, metadata={"description": (
        "« Numéro de l'organisation précédente » (manuel), une chaîne au contrat (TextType). Le "
        "manuel n'en dit pas plus ; son lien avec numOrganisation2AnneesScolaires d'EPROM n'est "
        "pas établi."
    )})
    activiteDeFormation: Optional[str] = field(default=None, metadata={"description": (
        "« O » / « N », « pour préciser si l'UE est une activité de formation ou pas » (manuel). "
        "Le manuel n'en dit pas plus ; son lien avec activiteFormation de l'organisation EPROM "
        "n'est pas établi."
    )})

@dataclass
class SepsLieuCours:
    """Lieu de cours (LieuCoursType)."""
    codePostal: Optional[str] = field(default=None, metadata={"description": (
        "« Code postal de la commune du cours » (manuel), 7 caractères au plus. Il redevient "
        "codePostalLieuCours, obligatoire, quand l'inscription est réécrite "
        "(InscriptionInputDataSave.from_inscription) ; le manuel montre aussi l'élément vide, lu "
        "None."
    )})
    ville: Optional[str] = field(default=None, metadata={"description": (
        "Lieu où est dispensée l'UE (manuel), texte libre ; l'écriture n'envoie que le code "
        "postal. Le manuel montre aussi l'élément vide, lu None."
    )})

@dataclass
class Inscription:
    """Inscription d'un étudiant à une UE (InscriptionType)."""
    cfNum: str = field(metadata={
        "description": (
            "Numéro Communauté française de l'étudiant, son identifiant unique dans SEPS : un "
            "entier puis un code de contrôle de deux chiffres (« [0-9]{1,10}-[0-9]{2} »)."
        ),
        "personal_data": True,
    })
    anneeScolaire: Optional[int] = field(default=None, metadata={"description": (
        "Année scolaire de l'inscription, un entier (par exemple 2026) et non « AAAA-AAAA » comme "
        "dans EPROM ; d'après l'exemple du manuel, l'année où elle commence."
    )})
    idEtab: Optional[int] = field(default=None, metadata={"description": (
        "Identifiant FASE de l'établissement « dans lequel on inscrit » (manuel), l'etabId d'EPROM "
        "et le critère etab_id de rechercher_inscriptions."
    )})
    idImplantation: Optional[int] = field(default=None, metadata={"description": (
        "Identifiant FASE de l'implantation « dans laquelle on inscrit » (manuel), l'implId "
        "d'EPROM."
    )})
    dateInscription: Optional[str] = field(default=None, metadata={"description": (
        "Date d'inscription, une chaîne « AAAA-MM-JJ » (DateType, pas xs:date). Celle que "
        "l'établissement envoie, pas celle de l'enregistrement dans SEPS (audit.dateCreation) : "
        "une date de septembre a été acceptée en novembre (observé une fois, 2026-11-25)."
    )})
    lieuCours: Optional[SepsLieuCours] = field(default=None, metadata={"description": (
        "Le lieu du cours : code postal et ville. À l'écriture, seul son code postal est envoyé "
        "(codePostalLieuCours, obligatoire, 30012 s'il est inconnu)."
    )})
    statut: Optional[str] = field(default=None, metadata={"description": (
        "Statut de l'inscription : DE (définitive) ou AN (annulée) ; enum CodeStatut. Pas de "
        "création au statut AN (30017), pas de modification d'une inscription annulée (30016), "
        "annulation refusée par 30070, que le manuel rattache au « flag 1/10ième » (UE validée au "
        "1/10)."
    )})
    ue: Optional[SepsUE] = field(default=None, metadata={"description": (
        "L'UE de l'inscription : noAdministratif et noOrganisation (la formation et l'organisation "
        "EPROM), avec les données que SEPS en renvoie (libellé, dates, niveau, FSE...)."
    )})
    specificite: Optional[SepsSpecificite] = field(default=None, metadata={"description": (
        "Les spécificités de l'inscription : régularité, droits d'inscription, données FSE, "
        "admission et sanction. Sans regulier3 ni sanction.ajournement1Session en lecture "
        "(production, 2026-11-25)."
    )})
    audit: Optional["SepsAudit"] = field(default=None, metadata={"description": (
        "La traçabilité tenue par SEPS : création et dernière modification, date et utilisateur. "
        "Absent des manuels et du contrat du catalogue ; observé sur chacune des 17 inscriptions "
        "d'une organisation lues en production (2026-11-24)."
    )})


@dataclass
class SepsAudit:
    """Traçabilité d'une inscription tenue par le serveur SEPS (AuditType).

    Les dates viennent telles que le serveur les écrit (chaîne ISO, sans
    fuseau). Absent du contrat du catalogue, présent dans le contrat en direct.
    """
    dateCreation: Optional[str] = field(default=None, metadata={"description": (
        "Date et heure de l'enregistrement de l'inscription dans SEPS, chaîne « "
        "AAAA-MM-JJTHH:MM:SS » sans fuseau (production, 2026-11-24). Une recherche dont la "
        "dateRequete précède ce jour ne rend pas l'inscription (règle du manuel, observée en "
        "production pour des inscriptions du 2026-09-30)."
    )})
    utilisateurCreation: Optional[str] = field(default=None, metadata={
        "description": (
            "Identifiant de l'utilisateur qui a enregistré l'inscription, le même pour toutes les "
            "inscriptions d'un même envoi (production, 2026-11-24) ; sa nature n'est pas "
            "documentée."
        ),
        "personal_data": True,
    })
    dateModification: Optional[str] = field(default=None, metadata={"description": (
        "Date et heure de la dernière modification, au format de dateCreation. Elle avance aussi "
        "quand une modification renvoie l'inscription inchangée (production, trois fois, "
        "2026-11-25)."
    )})
    utilisateurModification: Optional[str] = field(default=None, metadata={
        "description": (
            "Identifiant de l'utilisateur qui a modifié l'inscription en dernier ; comme "
            "utilisateurCreation, le même pour un même envoi (production, 2026-11-24), de nature "
            "non documentée."
        ),
        "personal_data": True,
    })

# ---------------------------------------------------------------------------
# Modèles Inscription (envoi)
# ---------------------------------------------------------------------------

@dataclass
class SepsUESave:
    """Unité d'enseignement à envoyer (UEInputType)."""
    noAdministratif: int = field(metadata={"description": (
        "Numéro administratif de l'UE, le numAdmFormation d'EPROM : un entier de 32767 au plus "
        "(ShortType). Avec noOrganisation, il désigne l'UE ; une UE que SEPS ne connaît pas est "
        "refusée (30101), des données d'UE absentes ou incomplètes aussi (30100) : "
        "SepsUEInconnueError dans les deux cas."
    )})
    noOrganisation: int = field(metadata={"description": (
        "Numéro d'organisation de l'UE, le numOrganisation d'EPROM. SEPS apprend les organisations "
        "d'EPROM avec un délai inconnu : 30101 reçu dix-huit minutes après la déclaration, "
        "inscription acceptée quinze jours plus tard (production, 2026-11-10 et 2026-11-25)."
    )})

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
    regulier1: Optional[str] = field(default=None, metadata={"description": (
        "Régulier au 1er dixième : « O » ou « N ». Absent à la création, il vaut « N », mais « O » "
        "si l'inscription suit la validation de l'UE au 1/10 (manuel). Figé après cette validation "
        ": un changement est refusé (30079)."
    )})
    regulier5: Optional[str] = field(default=None, metadata={"description": (
        "Régulier au 5e dixième : « O » ou « N », « N » par défaut à la création (manuel). Figé "
        "une fois l'UE validée au 5/10 : un changement est refusé (30080)."
    )})
    droitInscription: Optional[SepsDroitInscription] = field(default=None, metadata={"description": (
        "Le droit d'inscription (DI) : indicateurDroitInscription, requis, à « O » s'il doit être "
        "perçu, avec un montant facultatif ; une exemption passe par exempte "
        "(indicateurExempteDroitInscription à « O » et motifExemption, C01 à C07), incompatible "
        "avec un indicateur à « O » (30033, 30034). En modification, un montant omis a été effacé "
        "(production, vérifié une fois, 2026-11-25)."
    )})
    droitInscriptionSpecifique: Optional[SepsDroitInscriptionSpecifique] = field(default=None, metadata={"description": (
        "Le droit d'inscription spécifique (DIS), réservé selon le manuel aux étudiants hors CEE "
        "(30023), accepté pourtant à « O » pour des ressortissants de l'UE (production, 2026). "
        "Omis à la création, il se relit à « N » (observé une fois, 2026-11-25) : l'omettre pour "
        "un ressortissant de l'UE."
    )})
    dureeInoccupation: Optional[str] = field(default=None, metadata={
        "description": (
            "Durée d'inoccupation, donnée FSE : « C00 » (moins de 6 mois), « C06 » (6 à 12 mois), "
            "« C12 » (12 à 24 mois) ou « C24 » (plus de 24 mois). Exigée pour une UE FSE (30021), "
            "sauf fse à False ou inscription non régulière au 1/10 ; refusée pour une UE non FSE "
            "(30022)."
        ),
        "sensitive_data": True,
    })
    situationMenage: Optional[str] = field(default=None, metadata={
        "description": (
            "Situation du ménage, donnée FSE : « ISOL » (isolé), « SSEM » (ménage sans emploi), « "
            "A1EM » (au moins une personne du ménage a un emploi) ou « X » (n'accepte pas de "
            "préciser). Même règle FSE que dureeInoccupation (30021, 30022)."
        ),
        "sensitive_data": True,
    })
    enfantACharge: Optional[str] = field(default=None, metadata={
        "description": (
            "Enfant à charge, donnée FSE : « O » ou « N ». Même règle FSE que dureeInoccupation "
            "(30021, 30022)."
        ),
        "sensitive_data": True,
    })
    difficulteHandicap: Optional[str] = field(default=None, metadata={
        "description": (
            "Difficulté liée à un handicap, donnée FSE : « O », « N » ou « X » (n'accepte pas de "
            "préciser). Même règle FSE que dureeInoccupation (30021, 30022)."
        ),
        "sensitive_data": True,
    })
    difficulteAutre: Optional[str] = field(default=None, metadata={
        "description": (
            "Autre difficulté, donnée FSE, dont la nature n'est pas précisée : « O », « N » ou « X "
            "» (n'accepte pas de préciser). Même règle FSE que dureeInoccupation (30021, 30022)."
        ),
        "sensitive_data": True,
    })
    admission: Optional[SepsAdmission] = field(default=None, metadata={"description": (
        "Le critère d'admission, obligatoire selon le manuel (30025) : codeAdmission « REUSSITE » "
        "(sans complément), « TITREBEL » (typeEnseignement et titreDelivre), « TITREETR » "
        "(equivalence), « AUTRE » (valorisationAcquis) ou « AUCUN » (compléments admis non "
        "documentés). Un complément manquant est refusé (30018), un complément d'un autre code "
        "aussi (30026 à 30029)."
    )})
    sanction: Optional[SepsSanction] = field(default=None, metadata={"description": (
        "La sanction de l'étudiant dans l'UE, facultative : codeSanction « RE » (réussite, avec "
        "valorisationAcquisSanction), « AB » (abandon, avec motifAbandon) ou « EH » (échec). "
        "ajournement1Session, de sens non documenté, n'est jamais rendu par rechercherInscriptions "
        "(production, 2026-11-25) : le redonner en modification, sinon il est effacé (manuel)."
    )})
    regulier3: Optional[str] = field(default=None, metadata={"description": (
        "Régulier au 3e dixième : « O » ou « N ». Au seul contrat de production d'Enregistrer "
        "Inscription, absent de TQ ; ni défaut ni verrou documentés, effet non observé. "
        "rechercherInscriptions ne le rend jamais (production, 2026-11-25) : le redonner en "
        "modification si l'inscription le porte, sinon il est effacé (manuel)."
    )})

    @classmethod
    def from_specificite(cls, specificite: SepsSpecificite) -> "SepsSpecificiteSave":
        """Les spécificités lues, tous champs gardés (les deux types ont les mêmes champs).

        ``regulier3`` et ``sanction.ajournement1Session`` reviennent à ``None`` :
        ``rechercherInscriptions`` ne les rend jamais (production, 2026-11-25).
        """
        return cls(**{f.name: getattr(specificite, f.name) for f in fields(cls)})

@dataclass
class InscriptionInputSave:
    """Données d'inscription à envoyer (InscriptionInputType)."""
    dateInscription: str = field(metadata={"description": (
        "Date d'inscription, requise (30014) : une chaîne « AAAA-MM-JJ » (DateType, pas xs:date). "
        "Une inscription a été créée avec sa date réelle de septembre pour une UE terminée cinq "
        "jours plus tôt (production, observé une fois, 2026-11-25)."
    )})
    statut: str = field(metadata={"description": (
        "Statut de l'inscription, requis (30015) : « DE » (définitive) ou « AN » (annulée). Pas de "
        "création à « AN » (30017) ni de modification d'une inscription annulée (30016) ; "
        "l'annulation est refusée une fois l'UE validée au 1/10 (30070, selon le manuel)."
    )})
    anneeScolaire: Optional[int] = field(default=None, metadata={"description": (
        "Année scolaire, un entier (2026 par exemple), et non la chaîne « AAAA-AAAA » d'EPROM. "
        "Facultative au contrat mais obligatoire selon le manuel (30101 si absente) : la donner "
        "toujours."
    )})
    ue: Optional[SepsUESave] = field(default=None, metadata={"description": (
        "L'UE de l'inscription ; facultative au contrat mais obligatoire selon le manuel (30100 si "
        "absente). Une seule inscription par étudiant et par UE (30200, "
        "SepsInscriptionExisteError)."
    )})
    specificite: Optional[SepsSpecificiteSave] = field(default=None, metadata={"description": (
        "Le bloc des spécificités : régularité, droits d'inscription, données FSE, admission et "
        "sanction. Facultatif au contrat, obligatoire selon le manuel (30025 sans admission). En "
        "modification, tout champ facultatif omis est effacé (manuel ; vérifié en production sur "
        "un montant, 2026-11-25)."
    )})
    # Champs FSE exigés si l'UE est FSE et l'inscription régulière au 1/10
    # (défaut serveur : True). False les rend facultatifs.
    fse: Optional[bool] = field(default=None, metadata={"description": (
        "À True, défaut du serveur (manuel 2.4), les données FSE de specificite sont exigées pour "
        "une UE FSE ; False les rend facultatives. Un booléen, alors que l'UE lue dit « O » ou « N "
        "» (ue.fse) ; None n'est pas envoyé."
    )})

@dataclass
class InscriptionInputDataSave:
    """Données complètes d'inscription à envoyer (InscriptionInputDataType)."""
    cfNum: str = field(metadata={
        "description": (
            "Numéro Communauté française de l'étudiant, « [0-9]{1,10}-[0-9]{2} », requis : celui "
            "que SEPS lui a attribué, rendu par enregistrer_etudiant ou lu par "
            "rechercher_etudiants. Inconnu : 30011 (SepsEtudiantInconnuError) ; mal formé : 30041."
        ),
        "personal_data": True,
    })
    idEtab: int = field(metadata={"description": (
        "Identifiant FASE de l'établissement, requis. Hors du périmètre du certificat (profil "
        "établissement ou PO) : 30013 « You don't have the right to register in this establishment "
        "»."
    )})
    idImplantation: int = field(metadata={"description": (
        "Identifiant FASE de l'implantation, requis. mettre_a_jour_inscription garde celui de "
        "l'inscription lue, sauf id_implantation donné."
    )})
    codePostalLieuCours: str = field(metadata={"description": (
        "Code postal du lieu des cours, requis : une chaîne de 7 caractères au plus ; un code "
        "inconnu est refusé (30012). L'inscription lue le rend dans lieuCours.codePostal, que "
        "from_inscription reprend."
    )})
    inscription: InscriptionInputSave = field(metadata={"description": (
        "Les données de l'inscription, requises. modifierInscription efface tout champ facultatif "
        "omis (manuel 2.4 ; vérifié en production sur un montant, 2026-11-25) : renvoyer "
        "l'inscription complète, telle que lue (from_inscription), avec les changements, en "
        "redonnant regulier3 et sanction.ajournement1Session, que la lecture ne rend pas."
    )})

    @classmethod
    def from_inscription(cls, inscription: Inscription) -> "InscriptionInputDataSave":
        """Une inscription lue, telle que ``modifier_inscription`` doit la renvoyer.

        ``modifierInscription`` efface tout champ facultatif omis : cette méthode
        garde chaque champ que rend ``rechercher_inscriptions``. Elle ne peut garder ni
        ``regulier3`` ni ``sanction.ajournement1Session``, que la recherche ne rend
        jamais : les renseigner avant d'écrire si l'inscription les porte.

        Un champ requis à l'envoi que la lecture rend vide (``codePostalLieuCours``
        d'un ``lieuCours`` vide, ``idImplantation``, ``dateInscription``...) reste
        ``None`` : ``to_soap_dict`` l'omet et zeep refuse l'envoi avant tout appel
        (``EtnicValidationError``). Le renseigner avant d'écrire ; vu dans un exemple
        du manuel, non observé en production.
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

# Codes d'une écriture réussie : 201 création, 200 modification (ou, pour un étudiant
# enregistré par NISS, fusion avec une fiche établissement existante).
_SEPS_SUCCESS_CODES = ("201", "200")


@dataclass
class SepsMessage:
    """Un message du bloc retour SEPS (error, warning ou info).

    Le message de version du service (``2.4.6``, « version ») n'est jamais repris.
    """
    niveau: str = field(metadata={"description": (
        "Le niveau du message : « error », « warning » ou « info ». Il ne dit pas si l'écriture "
        "est acceptée : un refus peut n'arriver qu'en warning (30101, production, 2026-11-10) et "
        "pyetnic lève alors une SepsEtnicError, si bien qu'un résultat ne porte que les messages "
        "d'une écriture acceptée."
    )})
    code: Optional[str] = field(default=None, metadata={"description": (
        "Le code du message (10 caractères au plus) : « 201 » ou « 200 » pour un succès, sinon un "
        "code métier comme « 30051 ». Les tableaux de codes sont dans les specs 10 et 11 de "
        "pyetnic."
    )})
    description: Optional[str] = field(default=None, metadata={"description": (
        "Le libellé du message, tel que le serveur l'écrit : pour le même 201, « The student is "
        "registered. » dans le manuel, « L'étudiant est sauvé » en production (2026-11-24). Se "
        "fier au code."
    )})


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
    code: Optional[str] = field(metadata={"description": (
        "Le code qui résume l'écriture : « 201 » (création), « 200 » (modification, ou fusion d'un "
        "étudiant enregistré par NISS selon le diagramme du manuel, non observée), sinon le "
        "premier code d'info, sinon le premier code. None sans aucun message, vu pour une création "
        "et une modification d'inscription (production, 2026-11-25)."
    )})
    messages: List[SepsMessage] = field(default_factory=list, metadata={"description": (
        "Tous les messages reçus, error puis warning puis info, sans celui de la version du "
        "service (code « 2.4.6 », « version ») ; le champ zone du contrat n'est pas repris. "
        "avertissements les rend sans les messages 201 et 200 (30051 y reste)."
    )})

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
    etudiant: Optional[Etudiant] = field(default=None, metadata={"description": (
        "L'étudiant tel que le serveur le renvoie, None si la réponse n'en porte pas : cfNum "
        "(nouveau à la création ; à la fusion que décrit le manuel, celui de la fiche existante), "
        "rnDetails (version RN ou bis) et cfwbDetails (version établissement). Selon le manuel, "
        "rnDetails manque pour un doublon tracé (doubleFlag vrai) et sans bis (createBisFlag "
        "faux)."
    )})
    bis_cree: Optional[bool] = field(default=None, metadata={"description": (
        "True si le serveur a créé un NISS bis (bisCreated « O »), False s'il répond « N », None "
        "s'il ne dit rien. Le bis se crée en mode DETAILS quand la BCED ne trouve personne et que "
        "createBisFlag est vrai (défaut) ; « N » est supposé, jamais observé."
    )})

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
    etudiant: Optional[Etudiant] = field(default=None, metadata={"description": (
        "L'étudiant après la modification, que la réponse nomme etudiantDetails (type "
        "EtudiantType) : la version établissement modifiée, avec la version RN si elle existe "
        "(manuel) ; None si la réponse n'en porte pas."
    )})


@dataclass
class InscriptionResult(SepsEcritureResult):
    """Résultat de ``enregistrer_inscription`` et ``modifier_inscription``."""
    inscription: Optional[Inscription] = field(default=None, metadata={"description": (
        "L'inscription telle que le serveur la renvoie (le type de la lecture, audit compris) ; "
        "None si la réponse n'en porte pas. Une réponse de modifierInscription portait regulier3, "
        "vide, que la recherche ne rend jamais (production, 2026-11-25)."
    )})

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
    id: Optional[int] = field(default=None, metadata={"description": (
        "Identifiant de la notification, une séquence (xs:unsignedLong), requis au contrat. La "
        "date de début étant incluse, une notification peut revenir d'un appel à l'autre : id "
        "permet de dédoublonner."
    )})
    cfNum: Optional[str] = field(default=None, metadata={
        "description": (
            "Numéro Communauté française de l'étudiant dont la signalétique a changé, requis au "
            "contrat. Relire l'étudiant par lire_etudiant(cf_num, from_date=date) pour obtenir sa "
            "signalétique à jour."
        ),
        "personal_data": True,
    })
    date: Optional[str] = field(default=None, metadata={"description": (
        "Date du changement, « AAAA-MM-JJ » (xs:date), requise au contrat. Celle de la dernière "
        "notification traitée sert de date_debut au prochain appel, où elle est incluse ; chacune "
        "sert de from_date à la relecture de l'étudiant."
    )})
    code: Optional[str] = field(default=None, metadata={"description": (
        "Type de changement, deux chiffres (pattern « \\d{2} » au contrat, sans énumération) : « "
        "02 » sexe, « 04 » nom ou prénom, « 05 » adresse, « 06 » nationalité, « 07 » NISS, « 08 » "
        "statut (manuel 2.3, CodeNotification). Prévoir un code non documenté."
    )})
    description: Optional[str] = field(default=None, metadata={"description": (
        "Libellé du changement, facultatif au contrat : une des cinq valeurs de son énumération, "
        "de la forme « MODIF ETUDIANT:CHANGEMENT ADRESSE ». L'énumération n'a pas de valeur pour "
        "le code 08 : les deux notifications 08 observées arrivaient sans description (production, "
        "2026-11-24)."
    )})
