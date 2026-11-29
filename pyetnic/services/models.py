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
    "Always None on an Organisation (lire_organisation, creer_organisation, modifier_organisation): the "
    "Organisation service returns only the organisation's own status; read the document statuses with "
    "lister_formations."
)

@dataclass
class StatutDocument:
    """Statut d'un document (StatutCT)."""
    statut: str = field(metadata={"description": (
        "Status as the server writes it: \"Encodé école\", \"Encodé PO\" or \"Approuvé\" (the values "
        "the manuals list; free text in the contract)."
    )})
    dateStatut: date = field(metadata={"description": (
        "Date of the status's last update (the manual), read as the date the document entered this "
        "status, not the date of its last change, which the document's tsMaj gives (observed once, "
        "2026-09-18)."
    )})

@dataclass
class OrganisationId:
    """Identifiant d'une organisation (OrganisationReqIdCT en requête, OrganisationResIdCT en réponse)."""
    anneeScolaire: str = field(metadata={"description": "School year, \"AAAA-AAAA\" (e.g. \"2025-2026\")."})
    etabId: int = field(metadata={"description": "FASE identifier of the establishment."})
    numAdmFormation: int = field(metadata={"description": (
        "Administrative number of the formation (UE) in the establishment."
    )})
    numOrganisation: int = field(metadata={"description": (
        "Number of this organisation of the formation in the school year, assigned by the server at "
        "creation (highest existing + 1); a formation may be organised several times."
    )})
    implId: Optional[int] = field(default=None, metadata={"description": (
        "FASE identifier of the site (implantation): required by creer_organisation, never sent by the "
        "other organisation and document operations. In the objects returned it is the answer's value, "
        "else the caller's (lister_formations: the request's implId, which ETNIC leaves out of the answer"
        " when the request names one; TQ and production, 2026-11-25); None only when neither gives it."
    )})

@dataclass
class OrganisationApercu:
    """Vue légère d'une organisation, disponible depuis lister_formations() (OrganisationApercuCT)."""
    id: OrganisationId = field(metadata={"description": (
        "Identifier of the organisation, to pass as is to lire_organisation and the lire_document_* "
        "functions; its implId comes from the answer, else from the request or the caller's identifier."
    )})
    dateDebutOrganisation: date = field(metadata={"description": (
        "Start date of the organisation. Both yearly records of a unit spanning two school years carry "
        "the unit's full dates, so the second one starts before its school year (observed in production, "
        "2026-06-11, one establishment)."
    )})
    dateFinOrganisation: date = field(metadata={"description": (
        "End date of the organisation: at most 31 August of the school year's end year (error 20011, "
        "tested on TQ, 2026-11-10). Both records of a unit spanning two school years carry its full "
        "dates, so the first year's record can end later (one production record; how it passes 20011 is "
        "unexplained)."
    )})
    statutDocumentOrganisation: Optional[StatutDocument] = field(default=None, metadata={"description": (
        "Status of the Doc A, the organisation itself: \"Encodé école\" from its creation, \"Approuvé\" "
        "once the administration approves it."
    )})
    statutDocumentPopulationPeriodes: Optional[StatutDocument] = field(default=None, metadata={"description": (
        "Common status of Documents 1 and 2: None until the Document 2 is first written (a Document 1 "
        "validated alone leaves it None), \"Encodé école\" from that write, \"Approuvé\" once the "
        "administration has approved both (swAppD1 and swAppD2)."
    )})
    statutDocumentDroitsInscription: Optional[StatutDocument] = field(default=None, metadata={"description": (
        "Status of the Document 1D: None until its nbEleves5ieme is first written, then \"Encodé école\", "
        "still after the school's approval (swAppPopD1D) (tested on TQ, 2026-11-24); read \"Approuvé\" in "
        "production with swAppD1D true (2026-11-24)."
    )})
    statutDocumentAttributions: Optional[StatutDocument] = field(default=None, metadata={"description": (
        "Status of the Document 3: None until its first write, then \"Encodé école\" (production, "
        "2025-2026); the Document 3 has no approval field of its own."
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
        "Number of weeks, computed by the server and never sent. Capped at 40 (observed three times, "
        "production and TQ, 2026); under the cap the four known values match the rounded-up (end - start)"
        " in days / 7, an undocumented rule still to confirm."
    )})
    organisationPeriodesSupplOuEPT: Optional[bool] = field(default=None, metadata={"description": (
        "Organisation only for supplementary periods and/or pedagogical and technical expertise (EPT), as"
        " the screen labels it."
    )})
    valorisationAcquis: Optional[bool] = field(default=None, metadata={"description": (
        "Organisation only for the recognition of prior learning (valorisation des acquis, \"VA\"), as the "
        "screen labels it."
    )})
    enPrison: Optional[bool] = field(default=None, metadata={"description": "Organisation given in a prison."})
    eLearning: Optional[bool] = field(default=None, metadata={
        "description": (
            "E-learning: removed since school year 2022-2023 (replaced by enseignementHybride), still "
            "read, never sent."
        ),
        "deprecated": True,
    })
    reorientation7TP: Optional[bool] = field(default=None, metadata={"description": (
        "Organisation only for the 7TQ / 7P reorientations, from school year 2025-2026 (30009 before); "
        "must be true on a site reserved to them (20038, the manual's label)."
    )})
    activiteFormation: Optional[bool] = field(default=None, metadata={"description": (
        "Organisation within the training activities (activités de formation)."
    )})
    conseillerPrevention: Optional[bool] = field(default=None, metadata={"description": (
        "Organisation only for the mission of prevention adviser or DPO, as the screen labels it."
    )})
    partiellementDistance: Optional[bool] = field(default=None, metadata={
        "description": (
            "Partly remote: removed since school year 2022-2023 (replaced by enseignementHybride), still "
            "read, never sent."
        ),
        "deprecated": True,
    })
    enseignementHybride: Optional[bool] = field(default=None, metadata={"description": (
        "Hybrid teaching, from school year 2022-2023 (30008 before)."
    )})
    numOrganisation2AnneesScolaires: Optional[int] = field(default=None, metadata={"description": (
        "For a unit spanning two school years, the numOrganisation of the previous year's record; read 0 "
        "when there is none (observed once, 2026-06-11)."
    )})
    typeInterventionExterieure: Optional[str] = field(default=None, metadata={"description": (
        "One-letter code of the external intervention type, from the manual's list (a free string in the "
        "contract): the TypeInterventionExterieure enum holds the 14 active codes, while R and S, struck "
        "in the manual, have no member. None when there is none."
    )})
    interventionExterieure50p: Optional[bool] = field(default=None, metadata={"description": (
        "Intervention of a third party for 50 % or more (the manual does not say of what)."
    )})
    # Organisation v8. Last, so that positional construction keeps working.
    BESAeSI: Optional[bool] = field(default=None, metadata={"description": (
        "Unit given only for the BES \"assistant en soins infirmiers\" (Organisation v8), from school "
        "year 2026-2027 (30010 before); read false on an organisation without it (TQ, 2026-11-24)."
    )})

@dataclass
class Formation:
    """Formation (UE) de l'établissement (FormationCT)."""
    numAdmFormation: int = field(metadata={"description": (
        "Administrative number of the formation (UE) in the establishment."
    )})
    libelleFormation: str = field(metadata={"description": "Title of the formation (UE)."})
    codeFormation: str = field(metadata={"description": (
        "Official code of the formation (UE), e.g. \"761001U31C1\"."
    )})
    organisations: List[OrganisationApercu] = field(default_factory=list, metadata={"description": (
        "Its organisations in the school year asked, with their document statuses (lister_formations); "
        "limited to one site when the request carries an implId (argument or Config.IMPL_ID). Always "
        "empty from lister_formations_organisables."
    )})

@dataclass
class FormationsListeResult:
    """Résultat de lister_formations() et lister_formations_organisables()."""
    success: bool = field(metadata={"description": (
        "True when ETNIC accepted the request. A refusal or a transport failure raises, except in the "
        "deprecated permissive mode, where it returns success False with no formations."
    )})
    formations: List[Formation] = field(metadata={"description": (
        "The formations the establishment may organise, in the order ETNIC returns them; from "
        "lister_formations, a formation not organised that year comes with an empty organisations list."
    )})
    messages: List[str] = field(default_factory=list, metadata={"description": (
        "Filled only in the deprecated permissive mode when the call fails: ETNIC's messages as \"code: "
        "description\", or the transport error text. Always empty on success (warnings and infos are not "
        "kept)."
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
        "Year of study, the key of the line; an int here (xs:int), a str in Documents 1D and 2."
    )})
    nbEleveA: int = field(metadata={"description": "Number of students of type A, as the manual names them."})
    nbEleveEhr: int = field(metadata={"description": "Number of students on a reduced timetable (horaire réduit)."})
    nbEleveFse: int = field(metadata={
        "description": (
            "Number of FSE students: no longer used (manual §3.1.3.4), read, never written. Still added into "
            "nbEleveTot2a5; its production values were not recorded (non-zero in the manual's example)."
        ),
        "deprecated": True,
    })
    nbElevePi: int = field(metadata={
        "description": (
            "Number of students on an integration path (parcours d'insertion): no longer used, read, never "
            "written. Still added into nbEleveTot2a5; its production values were not recorded (non-zero in "
            "the manual's example)."
        ),
        "deprecated": True,
    })
    nbEleveB: int = field(metadata={"description": "Number of students of type B, as the manual names them."})
    nbEleveTot2a5: int = field(metadata={"description": (
        "Students counted once: A + Ehr + Fse + Pi + B, computed by the server."
    )})
    nbEleveDem: int = field(metadata={"description": (
        "Job seekers among the students counted once (nbEleveTot2a5); more is refused with 4004, going by"
        " that code's label in the manual (bound not tested)."
    )})
    nbEleveMin: int = field(metadata={"description": (
        "Students on integration income (minimexés) among the students counted once (nbEleveTot2a5); more"
        " is refused with 4008, going by that code's label in the manual (bound not tested)."
    )})
    nbEleveExm: int = field(metadata={"description": (
        "Exempted students, neither minimexés nor job seekers, among the students counted once "
        "(nbEleveTot2a5); more is refused with 4005 or 4012, going by those codes' labels in the manual "
        "(bound not tested)."
    )})
    nbElevePl: int = field(metadata={"description": "Students counted several times."})
    nbEleveTot6et8: int = field(metadata={"description": (
        "nbEleveTot2a5 + nbElevePl, computed by the server; equals nbEleveTotHom + nbEleveTotFem (4011)."
    )})
    nbEleveTotFse: int = field(metadata={
        "description": "Total of FSE students: no longer used, read, never written.",
        "deprecated": True,
    })
    nbEleveTotPi: int = field(metadata={
        "description": "Total of students on an integration path: no longer used, read, never written.",
        "deprecated": True,
    })
    nbEleveTotHom: int = field(metadata={"description": "Male students (with nbEleveTotFem: nbEleveTot6et8, 4011)."})
    nbEleveTotFem: int = field(metadata={"description": "Female students (with nbEleveTotHom: nbEleveTot6et8, 4011)."})
    swAppPopD1: bool = field(metadata={"description": (
        "The school's validation of the population (the \"Validé\" box), set by approuver_document_1; it "
        "opens the Document 2 (20103 before)."
    )})
    swAppD1: bool = field(metadata={"description": (
        "The administration's approval, set together with swAppD2 of the Document 2 (observed once, "
        "2026-09-19)."
    )})
    tsMaj: Optional[str] = field(default=None, metadata={"description": (
        "Last update, as the server writes it (\"2017-03-06 12:21:06.562526\" in the manual); the "
        "administration's approval leaves it unchanged (observed once, 2026-09-19)."
    )})
    teUserMaj: Optional[str] = field(default=None, metadata={
        "description": "Identifier of the user who updated the document last.",
        "personal_data": True,
    })

@dataclass
class Doc1PopulationList:
    """Liste de populations par année d'étude (PopDocument1AnneeEtudeLstCT)."""
    population: List[Doc1PopulationLine] = field(default_factory=list, metadata={"description": (
        "One line per year of study. Before anything is encoded the server already returns a line at 0 "
        "(coAnnEtude 1, both approvals false): its presence does not mean the Document 1 was encoded "
        "(production, 2026-09-16; TQ, 2026-11-10)."
    )})

@dataclass
class Doc1PopulationLineSave:
    """Ligne de population à sauvegarder (PopDocument1AnneeEtudeLineSaveCT).

    The totals, the counters no longer used, the approvals and ``tsMaj`` / ``teUserMaj``
    are not part of a write: the server computes or sets them.
    """
    coAnnEtude: int = field(metadata={"description": (
        "Year of study of the line to write (an int); an unknown year is refused with 2106, going by that"
        " code's label in the manual (not tested)."
    )})
    nbEleveA: Optional[int] = field(default=None, metadata={"description": "Students of type A to write; None is not sent."})
    nbEleveEhr: Optional[int] = field(default=None, metadata={"description": (
        "Students on a reduced timetable to write; None is not sent."
    )})
    nbEleveB: Optional[int] = field(default=None, metadata={"description": "Students of type B to write; None is not sent."})
    nbEleveDem: Optional[int] = field(default=None, metadata={"description": (
        "Job seekers to write; more than the students counted once is refused with 4004, going by that "
        "code's label in the manual (not tested). None is not sent."
    )})
    nbEleveMin: Optional[int] = field(default=None, metadata={"description": (
        "Minimexés to write; more than the students counted once is refused with 4008, going by that "
        "code's label in the manual (not tested). None is not sent."
    )})
    nbEleveExm: Optional[int] = field(default=None, metadata={"description": (
        "Exempted students to write; more than the students counted once is refused with 4005 or 4012, "
        "going by those codes' labels in the manual (not tested). None is not sent."
    )})
    nbElevePl: Optional[int] = field(default=None, metadata={"description": (
        "Students counted several times to write; None is not sent."
    )})
    nbEleveTotHom: Optional[int] = field(default=None, metadata={"description": (
        "Male students to write; with the female ones they must make nbEleveTot6et8, the students "
        "counted once and several times (4011). None is not sent."
    )})
    nbEleveTotFem: Optional[int] = field(default=None, metadata={"description": (
        "Female students to write; with the male ones they must make nbEleveTot6et8, the students "
        "counted once and several times (4011). None is not sent."
    )})

@dataclass
class Doc1PopulationListSave:
    """Liste de populations à sauvegarder (PopDocument1AnneeEtudeLstSaveCT)."""
    population: List[Doc1PopulationLineSave] = field(default_factory=list, metadata={"description": (
        "The lines to write; once the Document 1 is approved, a write is refused with 1545 (manual), and "
        "whether the school's or the administration's approval triggers it is not tested. For "
        "approuver_document_1, send back the population just read (from_document): without it, or with "
        "other values, the approval was refused with 20104 (production, 2026-09-18). What the server does"
        " with a line or a field left out of a write is not established."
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
        "The organisation, as the answer identifies it (implId included)."
    )})
    populationListe: Optional[Doc1PopulationList] = field(default=None, metadata={"description": (
        "The population by year of study. Read refused (20101) until the Doc A is approved."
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
        "Year of study, the key of the line. A str, as in Document 2; Document 1 types it int "
        "(xs:int), so compare it as a str when matching the two documents."
    )})
    nbEleves5ieme: int = field(metadata={"description": (
        "Number of students counted at five tenths of the unit's running (\"au 5ème/10ème de "
        "fonctionnement\", manual), distinct from the Document 1 head counts (at 1/10). Writable until the"
        " school approves it (swAppPopD1D); refused after (1545)."
    )})
    mtDroitsInscription: float = field(metadata={"description": (
        "Enrolment fee (\"montant des droits d'inscription\"). Writable only once swAppPopD1D is "
        "true (20112 before). The manual gives neither its unit nor whether it is per student or "
        "a total."
    )})
    mtDroitsInscriptionOccupationnel: float = field(metadata={
        "description": (
            "No longer used (manual §3.1.3.4): read, never written; 0 in every line read in "
            "production (2026-11-24)."
        ),
        "deprecated": True,
    })
    swAppPopD1D: bool = field(metadata={"description": (
        "The school's (or its organising authority's) approval of the population, set by "
        "approuver_document_1d: it freezes nbEleves5ieme and opens mtDroitsInscription. False, "
        "with every figure at 0 and no statutDocumentDroitsInscription, in the skeleton line the "
        "server returns before anything is written."
    )})
    swAppD1D: bool = field(metadata={"description": (
        "The administration's approval, set outside this service. Seen true while swAppPopD1D was false "
        "(production, observed once, 2026-11-24). Writes after it should be refused with 1530, going by "
        "that code's label in the manual (not observed)."
    )})
    tsMaj: Optional[str] = field(default=None, metadata={"description": (
        "Last update of the line, as the server writes it (\"2017-03-07 16:18:19.406491\" in the manual). A"
        " write with an empty list moves it too (TQ, 2026-11-24)."
    )})
    teUserMaj: Optional[str] = field(default=None, metadata={
        "description": "Identifier of the user who updated the line last; may be empty.",
        "personal_data": True,
    })

@dataclass
class Doc1DDroitInscriptionList:
    """Lignes du document 1D (Doc1DDroitInscriptionLstCT)."""
    droitInscription: List[Doc1DDroitInscriptionLine] = field(default_factory=list, metadata={"description": (
        "One line per year of study; every Document 1D read in production so far has a single "
        "line, coAnnEtude \"1\" (2026-11-24)."
    )})

@dataclass
class Doc1DDroitInscriptionLineSave:
    """Ligne à modifier (Doc1DDroitInscriptionSaveLineCT).

    ``nbEleves5ieme`` is writable until the population is approved,
    ``mtDroitsInscription`` only after (error 20112 before, 1546 in the manual).
    """
    coAnnEtude: str = field(metadata={"description": (
        "Year of study of the line to write, as read (a str); an unknown year is refused (2106)."
    )})
    nbEleves5ieme: Optional[int] = field(default=None, metadata={"description": (
        "Population at 5/10 to write, only before the school's approval (1545 after); None is not sent."
    )})
    mtDroitsInscription: Optional[float] = field(default=None, metadata={"description": (
        "Enrolment fee to write, only after the school's approval (20112 before); None is not sent."
    )})

@dataclass
class Doc1DDroitInscriptionListSave:
    """Lignes à modifier (Doc1DDroitInscriptionSaveLstCT)."""
    droitInscription: List[Doc1DDroitInscriptionLineSave] = field(default_factory=list, metadata={"description": (
        "The lines to write, each targeting its year by coAnnEtude. An empty list is accepted and "
        "moves tsMaj (TQ, 2026-11-24). What the server does with a line or a field left out is not "
        "established."
    )})

@dataclass
class Doc1DDroitInscriptionLineAppr:
    """Ligne à approuver (Doc1DDroitInscriptionApprLineCT): the population as read."""
    coAnnEtude: str = field(metadata={"description": "Year of study of the line to approve, as read."})
    nbEleves5ieme: int = field(metadata={"description": (
        "The population just read: the server refuses the approval (20104) when it differs from "
        "the stored one."
    )})

@dataclass
class Doc1DDroitInscriptionListAppr:
    """Lignes à approuver (Doc1DDroitInscriptionApprLstCT)."""
    droitInscription: List[Doc1DDroitInscriptionLineAppr] = field(default_factory=list, metadata={"description": (
        "Every line just read, as from_document builds it. An approval with an empty list has not "
        "been tried."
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
        "The organisation, as the answer identifies it (implId included)."
    )})
    droitInscriptionListe: Optional[Doc1DDroitInscriptionList] = field(default=None, metadata={"description": (
        "The lines by year of study; the read is refused with 20101 until the Doc A is approved "
        "(production, 2026-11-24). Before anything is written, the server already returns a skeleton line"
        " (coAnnEtude \"1\", every figure at 0, both approvals false), so its presence does not mean the "
        "document was encoded. Approved documents read at 0 too (production, 2026-11-24): tell the states"
        " apart by swAppPopD1D, swAppD1D and statutDocumentDroitsInscription, not by the figures."
    )})

# ---------------------------------------------------------------------------
# Modèles Document 2
# ---------------------------------------------------------------------------

_AN1 = ("the first calendar year of the school year (the screen heads the column with that year; the "
        "September to December bounds are deduced, not verified)")
_AN2 = ("the second calendar year of the school year (the screen heads the column with that year; the "
        "January to August bounds are deduced, not verified)")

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
        "Number of the teaching activity (branch) in the dossier; 91 to 99 are the administrative lines "
        "(SEtu, ExPT, PeSu, PSup, CEtu)."
    )})
    coCategorie: str = field(metadata={"description": (
        "Category code of the activity, e.g. \"CG\", \"CTPP\", \"PRET\" (code table in pyetnic's spec 04)."
    )})
    teNomBranche: str = field(metadata={"description": "Name of the teaching activity."})
    coAnnEtude: str = field(metadata={"description": "Year of study (a str, an int in Document 1)."})
    nbEleveC1: int = field(metadata={"description": (
        "Number of students of the activity; 0 in the skeleton: the Document 1 head count is not carried "
        "over (TQ, 2026-11-10)."
    )})
    nbPeriodeBranche: float = field(metadata={"description": (
        "Full volume of the activity in periods, from the dossier, not writable here; for a unit spanning "
        "two school years it differs from An1 + An2 (production, 2026-06-10)."
    )})
    nbPeriodePrevueAn1: float = field(metadata={"description": f"Periods planned in {_AN1}."})
    nbPeriodePrevueAn2: float = field(metadata={"description": f"Periods planned in {_AN2}."})
    nbPeriodeReelleAn1: float = field(metadata={"description": f"Periods actually given in {_AN1}."})
    nbPeriodeReelleAn2: float = field(metadata={"description": f"Periods actually given in {_AN2}."})
    coAdmReg: int = field(metadata={"description": (
        "Regroupement of activities (Rgp): administrative number; 0 outside a regroupement."
    )})
    coOrgReg: int = field(metadata={"description": (
        "Regroupement of activities (Rgp): organisation number; 0 outside a regroupement."
    )})
    coBraReg: int = field(metadata={"description": (
        "Regroupement of activities (Rgp): activity number; 0 outside a regroupement."
    )})
    # Required in the answer, but empty (None) outside a regroupement: no default, so that
    # positional construction still needs all 14 values.
    coEtuReg: Optional[str] = field(metadata={"description": (
        "Regroupement of activities (Rgp): year of study. None outside a regroupement, where the element "
        "comes empty (every activity read on TQ and in production, 2026-11-29); never seen filled."
    )})

@dataclass
class Doc2ActiviteEnseignementList:
    """Liste d'activités d'enseignement pour le document 2."""
    activiteEnseignement: List[Doc2ActiviteEnseignementLine] = field(default_factory=list, metadata={"description": (
        "Every activity of the dossier, lines 91 to 99 included. At the population's validation the "
        "document appears as a skeleton: every activity with its volume, every other figure at 0 "
        "(production, 2026-09-18; TQ, 2026-11-10)."
    )})

@dataclass
class Doc2ActiviteEnseignementDetail:
    """Détail des activités d'enseignement pour le document 2."""
    activiteEnseignementListe: Optional[Doc2ActiviteEnseignementList] = field(default=None, metadata={
        "description": "The teaching activities."})
    nbTotPeriodePrevueAn1: float = field(default=0.0, metadata={"description": (
        f"Total of the periods planned in {_AN1}, lines 91 to 99 included (observed once in production)."
    )})
    nbTotPeriodePrevueAn2: float = field(default=0.0, metadata={"description": (
        f"Total of the periods planned in {_AN2}, lines 91 to 99 included (observed once in production)."
    )})
    nbTotPeriodeReelleAn1: float = field(default=0.0, metadata={"description": (
        f"Total of the periods actually given in {_AN1}, lines 91 to 99 included (observed once in "
        "production)."
    )})
    nbTotPeriodeReelleAn2: float = field(default=0.0, metadata={"description": (
        f"Total of the periods actually given in {_AN2}, lines 91 to 99 included (observed once in "
        "production)."
    )})

@dataclass
class Doc2PeriodeExtLine:
    """Période pour intervention extérieure."""
    coCodePar: str = field(metadata={"description": (
        "Type of periods: \"CG\" (cas généraux), \"CP\" (cas particuliers), \"SU\" (suppléments)."
    )})
    teLibPeriode: str = field(metadata={"description": "Label of the type of periods."})
    nbPerAn1: float = field(metadata={"description": f"Periods in {_AN1}."})
    nbPerAn2: float = field(metadata={"description": f"Periods in {_AN2}."})

@dataclass
class Doc2PeriodeExtList:
    """Liste de périodes pour intervention extérieure."""
    periode: List[Doc2PeriodeExtLine] = field(default_factory=list, metadata={"description": (
        "The periods of the intervention, one line per type of periods. In the manual's example a write "
        "that sends CG and CP reads back all three lines, SU at 0: a line at 0 may never have been "
        "written."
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
    coNumIex: int = field(metadata={"description": "Number of the intervention in the document."})
    coCatCol: str = field(metadata={"description": (
        "Code of the external intervention type (the 14 active codes of the TypeInterventionExterieure "
        "enum; R and S, struck in the manual, have no member). Since manual rev 1.4, type J goes with "
        "sub-type OA and type G with AI."
    )})
    teTypeInterventionExt: str = field(metadata={"description": "Label of the external intervention type."})
    coObjFse: Optional[str] = field(metadata={"description": (
        "Code of the sub-type (code table in pyetnic's spec 04); None when the element comes empty, as in"
        " part of the interventions (TQ and production, 2026-11-29)."
    )})
    teSousTypeInterventionExt: Optional[str] = field(metadata={"description": (
        "Label of the sub-type; None when the element comes empty, as often as coObjFse (2026-11-29)."
    )})
    coRefPro: Optional[str] = field(metadata={"description": (
        "Code of the global project, or reference; None when the element comes empty."
    )})
    coCriCee: Optional[str] = field(metadata={"description": (
        "Agreement number (numéro d'agrément); None when the element comes empty."
    )})
    periodeListe: Optional[Doc2PeriodeExtList] = field(default=None, metadata={"description": (
        "Its periods by type of periods; None when the answer has none."
    )})

@dataclass
class Doc2InterventionExtList:
    """Liste d'interventions extérieures pour le document 2."""
    interventionExterieure: List[Doc2InterventionExtLine] = field(default_factory=list, metadata={"description": (
        "The external interventions of the organisation; at most four, if the label of error 1545 "
        "(\"5ième intervention extérieure\") is read so (not tested)."
    )})

@dataclass
class Doc2ActiviteEnseignementLineSave:
    """Activité d'enseignement à sauvegarder (Doc2ActiviteEnseignementLineSaveCT).

    ``coCategorie``, ``teNomBranche``, ``coAnnEtude`` and ``nbPeriodeBranche`` are not part
    of a write: this service cannot change them.
    """
    coNumBranche: int = field(metadata={"description": (
        "Number of the activity to write, as read; an incorrect number is refused (2118). By the manual's"
        " error labels, activity 98 (part supplémentaire) cannot be encoded (30017), and lines 92 and 94 "
        "are refused once a deadline has passed (30016)."
    )})
    nbEleveC1: Optional[int] = field(default=None, metadata={"description": (
        "Number of students of the activity to write; None is not sent."
    )})
    nbPeriodePrevueAn1: Optional[float] = field(default=None, metadata={"description": (
        "Periods planned in the first calendar year to write; None is not sent."
    )})
    nbPeriodePrevueAn2: Optional[float] = field(default=None, metadata={"description": (
        "Periods planned in the second calendar year to write; None is not sent."
    )})
    nbPeriodeReelleAn1: Optional[float] = field(default=None, metadata={"description": (
        "Periods actually given in the first calendar year to write; None is not sent."
    )})
    nbPeriodeReelleAn2: Optional[float] = field(default=None, metadata={"description": (
        "Periods actually given in the second calendar year to write; None is not sent."
    )})
    coAdmReg: Optional[int] = field(default=None, metadata={"description": (
        "Regroupement (Rgp) administrative number to write; an invalid combination is refused (1527, "
        "1528). None is not sent."
    )})
    coOrgReg: Optional[int] = field(default=None, metadata={"description": (
        "Regroupement (Rgp) organisation number to write (1527, 1528); None is not sent."
    )})
    coBraReg: Optional[int] = field(default=None, metadata={"description": (
        "Regroupement (Rgp) activity number to write (1528); None is not sent."
    )})
    coEtuReg: Optional[str] = field(default=None, metadata={"description": (
        "Regroupement (Rgp) year of study to write (1528); None is not sent."
    )})

@dataclass
class Doc2ActiviteEnseignementListSave:
    """Liste d'activités d'enseignement à sauvegarder."""
    activiteEnseignement: List[Doc2ActiviteEnseignementLineSave] = field(default_factory=list, metadata={"description": (
        "The activities to write, updated line by line: the lines left out are not modified (TQ, "
        "2026-11-10), unlike Document 3. The first write sets statutDocumentPopulationPeriodes to "
        "\"Encodé école\"."
    )})

@dataclass
class Doc2PeriodeExtLineSave:
    """Période d'intervention extérieure à sauvegarder (Doc2PeriodeExtLineSaveCT)."""
    coCodePar: str = field(metadata={"description": "Type of periods to write: \"CG\", \"CP\" or \"SU\"."})
    nbPerAn1: Optional[float] = field(default=None, metadata={"description": (
        "Periods in the first calendar year to write; None is not sent."
    )})
    nbPerAn2: Optional[float] = field(default=None, metadata={"description": (
        "Periods in the second calendar year to write; None is not sent."
    )})

@dataclass
class Doc2PeriodeExtListSave:
    """Liste de périodes d'intervention extérieure à sauvegarder."""
    periode: List[Doc2PeriodeExtLineSave] = field(default_factory=list, metadata={"description": (
        "The period lines to write, one per type of periods."
    )})

@dataclass
class Doc2InterventionExtLineSave:
    """Intervention extérieure à sauvegarder (Doc2InterventionExtLineSaveCT)."""
    coCatCol: str = field(metadata={"description": (
        "Type of the intervention to write (the TypeInterventionExterieure enum). Type J requires "
        "sub-type OA and type G requires AI (manual rev 1.4); the refusal is probably 20041, by its "
        "label, not tested."
    )})
    coNumIex: Optional[int] = field(default=None, metadata={"description": (
        "Number of an existing intervention; what the server does with it is not established (not "
        "tested). The manual's example sends an intervention without it and reads it back as number 1, "
        "which suggests a creation."
    )})
    coObjFse: Optional[str] = field(default=None, metadata={"description": "Sub-type code to write; None is not sent."})
    coRefPro: Optional[str] = field(default=None, metadata={"description": (
        "Global project code or reference to write; None is not sent."
    )})
    coCriCee: Optional[str] = field(default=None, metadata={"description": "Agreement number to write; None is not sent."})
    periodeListe: Optional[Doc2PeriodeExtListSave] = field(default=None, metadata={"description": (
        "Its periods to write; None is not sent."
    )})

@dataclass
class Doc2InterventionExtListSave:
    """Liste d'interventions extérieures à sauvegarder."""
    interventionExterieure: List[Doc2InterventionExtLineSave] = field(default_factory=list, metadata={"description": (
        "The interventions to write. What the server does with an intervention left out is not "
        "established (not tested); the label of 1545 (\"Vous ne pouvez pas créer une 5ième intervention "
        "extérieure\") reads as a limit of four per document (not tested)."
    )})

@dataclass
class FormationDocument2:
    """Représente un document 2 (périodes de formation)."""
    id: OrganisationId = field(metadata={"description": (
        "The organisation, as the answer identifies it (implId included)."
    )})
    activiteEnseignementDetail: Optional[Doc2ActiviteEnseignementDetail] = field(default=None, metadata={"description": (
        "The teaching activities and the period totals."
    )})
    interventionExterieureListe: Optional[Doc2InterventionExtList] = field(default=None, metadata={"description": (
        "The external interventions; None, or an empty list, when there is none."
    )})
    swAppD2: bool = field(default=False, metadata={"description": (
        "The administration's approval of the Document 2, its only approval (no school-side approval "
        "here), set together with swAppD1 (observed once, 2026-09-19). Writes to an approved document are"
        " presumably refused with 1530 (the manual's label), whose link to swAppD2 is not confirmed."
    )})
    tsMaj: Optional[str] = field(default=None, metadata={"description": (
        "Last update of the document, as the server writes it; the administration's approval leaves it "
        "unchanged (observed once, 2026-09-19)."
    )})
    teUserMaj: Optional[str] = field(default=None, metadata={
        "description": "Identifier of the user who updated the document last.",
        "personal_data": True,
    })


# ---------------------------------------------------------------------------
# Modèles Document 3
# ---------------------------------------------------------------------------

@dataclass
class Doc3EnseignantDetail:
    """Attribution d'enseignant pour le document 3 (Doc3EnseignantDetailCT)."""
    coNumAttribution: Optional[int] = field(default=None, metadata={"description": (
        "Number of the attribution, a server-side counter whose freed numbers are not reused; 1 on the "
        "placeholder line of a branch never written."
    )})
    noMatEns: Optional[str] = field(default=None, metadata={
        "description": (
            "The teacher's FWB staff number, the one of the payroll, distinct from the NISS. None on the "
            "placeholder line, which is how that line is recognised."
        ),
        "personal_data": True,
    })
    teNomEns: Optional[str] = field(default=None, metadata={
        "description": "The teacher's surname; a compound name was seen cut to its first part (observed once, 2026-09).",
        "personal_data": True,
    })
    tePrenomEns: Optional[str] = field(default=None, metadata={
        "description": "The teacher's first name.",
        "personal_data": True,
    })
    teAbrEns: Optional[str] = field(default=None, metadata={
        "description": "The teacher's abbreviation.",
        "personal_data": True,
    })
    teEnseignant: Optional[str] = field(default=None, metadata={
        "description": "The teacher's surname, first name and staff number, concatenated.",
        "personal_data": True,
    })
    coDispo: Optional[str] = field(default=None, metadata={"description": (
        "Availability code as it travels: two digits (\"05\", \"15\" periods covered by a convention, \"28\") "
        "or \"BE\" (code table in pyetnic's spec 05). None for no particular availability, the most common "
        "case (655 of 765 lines on TQ, 2024-2025). A line with a coDispo does not count toward the 1574 "
        "total (production, 2026-09)."
    )})
    teStatut: Optional[str] = field(default=None, metadata={"description": (
        "Status on this line: C (ACS), P (ACS discriminations positives), A (définitif accessoire), D "
        "(définitif), E (expert), X (expertise pédagogique et technique), T (temporaire); it belongs to "
        "the line, not to the person. None on the placeholder line but also on many real attributions "
        "(441 of 765 on TQ, 2024-2025): an empty status does not mark a placeholder."
    )})
    nbPeriodesAttribuees: Optional[float] = field(default=None, metadata={"description": (
        "Periods attributed on this line; 0 on the placeholder line. Over the whole formation, the lines "
        "without coDispo may not total more than the periods of the Document 2 (1574); the manual's "
        "per-branch ceiling (1538) has not been observed."
    )})
    tsMaj: Optional[str] = field(default=None, metadata={"description": (
        "Last update, as the server writes it (\"AAAA-MM-JJ hh:mm:ss.ffffff\")."
    )})
    teUserMaj: Optional[str] = field(default=None, metadata={
        "description": (
            "Identifier of the user who made the last update."
        ),
        "personal_data": True,
    })

@dataclass
class Doc3EnseignantList:
    """Liste des attributions d'enseignants pour le document 3 (Doc3EnseignantLstCT)."""
    enseignant: List[Doc3EnseignantDetail] = field(default_factory=list, metadata={"description": (
        "The attributions of the branch. One teacher may hold several lines in a branch (other teStatut "
        "or coDispo, even identical ones): they cannot be matched on noMatEns alone (production, 2026-09)."
    )})

@dataclass
class Doc3ActiviteDetail:
    """Détail d'une activité d'enseignement pour le document 3 (Doc3ActiviteDetailCT)."""
    coNumBranche: Optional[int] = field(default=None, metadata={"description": (
        "Number of the teaching activity (branch); 91 to 99 are the administrative lines, 95 (ExPT) and "
        "96 (SEtu) accept attributions (production, 2026-09)."
    )})
    coCategorie: Optional[str] = field(default=None, metadata={"description": (
        "Category code of the activity, the same table as in Document 2."
    )})
    teNomBranche: Optional[str] = field(default=None, metadata={"description": "Name of the teaching activity."})
    noAnneeEtude: Optional[str] = field(default=None, metadata={"description": "Year of study (a str)."})
    # xs:int in FormationDocument3_v1.xsd (audit D7): zeep returns integers.
    nbPeriodesDoc8: Optional[int] = field(default=None, metadata={"description": (
        "Periods of the branch at the Document 8bis: reference data from another document, read only."
    )})
    nbPeriodesPrevuesDoc2: Optional[int] = field(default=None, metadata={"description": (
        "Periods planned at the Document 2, read only (xs:int: a decimal raises EtnicResponseError)."
    )})
    nbPeriodesReellesDoc2: Optional[int] = field(default=None, metadata={"description": (
        "Periods actually given at the Document 2, read only. The 1574 ceiling applies to the formation's"
        " total of the attributions without coDispo, not to this branch; a branch was once accepted above"
        " its real periods."
    )})
    enseignantListe: Optional[Doc3EnseignantList] = field(default=None, metadata={"description": (
        "The attributions of the branch. A branch never written holds one placeholder line: attribution "
        "1, no staff number nor status, 0 period."
    )})

@dataclass
class Doc3ActiviteListe:
    """Liste des activités d'enseignement pour le document 3 (Doc3ActiviteListeCT)."""
    activite: List[Doc3ActiviteDetail] = field(default_factory=list, metadata={"description": (
        "Every branch of the Document 2, lines 91 to 99 and branches at 0 period included (production, "
        "2026-09)."
    )})

@dataclass
class Doc3EnseignantDetailSave:
    """Attribution d'enseignant à sauvegarder (Doc3EnseignantDetailSaveCT)."""
    coNumAttribution: Optional[int] = field(default=None, metadata={"description": (
        "Number of an attribution read, sent back to keep it (TQ, 2026-11-24); left out, the server "
        "numbers the line. It does not target an existing attribution: the list sent replaces the branch."
    )})
    noMatEns: Optional[str] = field(default=None, metadata={
        "description": (
            "The teacher's FWB staff number (the payroll one, not the NISS). Refused with 20108 when unknown,"
            " including a valid number whose teacher is not yet in EPROM's teacher registry, fed outside "
            "these services: the same write passes once the registry is updated (production, 2026-09)."
        ),
        "personal_data": True,
    })
    coDispo: Optional[str] = field(default=None, metadata={"description": (
        "Availability code, two digits (\"05\", \"15\") or \"BE\"; according to the manual an unknown one is "
        "refused with 20109 (not observed). Leave it None for no particular availability; a line with a "
        "coDispo does not count toward the 1574 total."
    )})
    teStatut: Optional[str] = field(default=None, metadata={"description": (
        "Status code (C, P, A, D, E, X, T); according to the manual an unknown one is refused with 20110 "
        "(not observed)."
    )})
    nbPeriodesAttribuees: Optional[float] = field(default=None, metadata={"description": (
        "Periods to attribute. Over the whole formation, the lines without coDispo may not total more "
        "than the periods of the Document 2 (1574); the per-branch ceiling (1538) has not been observed."
    )})

@dataclass
class Doc3EnseignantListSave:
    """Liste des attributions d'enseignants à sauvegarder (Doc3EnseignantLstSaveCT)."""
    enseignant: List[Doc3EnseignantDetailSave] = field(default_factory=list, metadata={"description": (
        "The complete list of the branch: the server replaces the branch's attributions with it, so a "
        "line left out is deleted. At least one line (an empty list is refused before sending); how to "
        "empty a branch is unknown."
    )})

@dataclass
class Doc3ActiviteDetailSave:
    """Détail d'une activité à sauvegarder (Doc3ActiviteDetailSaveCT).

    Les trois champs sont requis par le XSD (pas de minOccurs="0").
    """
    coNumBranche: int = field(metadata={"description": (
        "Number of the branch to write; with noAnneeEtude it designates the branch. What the server "
        "answers for a pair the document does not have is unknown."
    )})
    noAnneeEtude: str = field(metadata={"description": "Year of study of the branch to write (a str)."})
    enseignantListe: Doc3EnseignantListSave = field(metadata={"description": (
        "The branch's complete list of attributions, which replaces the stored one; "
        "ajouter_attributions_document_3 sends the current lines along."
    )})

@dataclass
class Doc3ActiviteListeSave:
    """Liste des activités à sauvegarder (Doc3ActiviteListeSaveCT)."""
    activite: List[Doc3ActiviteDetailSave] = field(default_factory=list, metadata={"description": (
        "The branches to write; the branches left out are not touched."
    )})

@dataclass
class FormationDocument3:
    """Représente un document 3 (attributions d'enseignants)."""
    id: OrganisationId = field(metadata={"description": (
        "The organisation, as the answer identifies it (implId included)."
    )})
    activiteListe: Optional[Doc3ActiviteListe] = field(default=None, metadata={"description": (
        "The branches and their attributions. Read refused with 20102 until, by the error's label, the "
        "Doc A and the Document 2 are approved (refusals seen on TQ and in production, 2026-11-29). No "
        "approval field: the status is statutDocumentAttributions of lister_formations, absent until the "
        "first write. Reachable but never written, it reads as a skeleton of placeholder lines."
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
