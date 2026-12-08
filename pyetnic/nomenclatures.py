"""ETNIC nomenclature codes as typed Enums.

These Enums document the valid values for various ETNIC code fields.
They can be used for autocompletion and readability but are NOT enforced
at the dataclass level — the raw string value is always accepted.

Every Enum uses ``(str, Enum)`` so members compare equal to raw strings:

    >>> CodeSanction.REUSSITE == "RE"
    True

Values for SEPS enums are pinned against the XSD enumerations in
``pyetnic/resources/SEPS_Enregistrer_Inscription_2.1/xsd/inscription_v1.xsd``,
except ``Sexe`` (``etudiantDetails_v1.xsd``) and ``ModeEnregistrement``
(``SEPSEnregistrerEtudiantMessages_external_v1.xsd``), both from the
EnregistrerEtudiant contract.
Values for ``TypeInterventionExterieure`` are the single-letter codes from
the Organisation v8 manual (list dated 2026-04-27); the XSD type is a
free-form ``xs:string`` so they are not contract-validated, but they are the
values ETNIC actually accepts.

Usage:
    from pyetnic.nomenclatures import TypeInterventionExterieure, CodeSanction

    # Using the Enum (recommended for new code):
    org.typeInterventionExterieure = TypeInterventionExterieure.CONVENTION

    # Using the raw string (still works, always will):
    org.typeInterventionExterieure = "C"

A member goes on the wire as its value: ``SoapClientManager.call_service``
replaces it before zeep, which would otherwise write ``str(member)``
(``"TypeInterventionExterieure.CONVENTION"``).
"""

from __future__ import annotations

import warnings
from enum import Enum, EnumMeta
from typing import Any, Dict

# Membres renommés en 1.0 : ancien nom -> nouveau nom, par énumération. L'ancien nom reste un
# alias du membre jusqu'à 2.0 et avertit (DeprecationWarning) quand on le lit.
_RENAMED_MEMBERS: Dict[str, Dict[str, str]] = {
    "CodeSanction": {"EN_HORAIRE": "ECHEC"},
    "MotifAbandon": {"MEMOIRE": "MISE_A_L_EMPLOI", "FORMATION_JEUNES": "FORCE_MAJEURE"},
}


def _warn_renamed(enum_name: str, old: str) -> None:
    new = _RENAMED_MEMBERS[enum_name][old]
    warnings.warn(
        f"{enum_name}.{old} est déprécié et disparaît en pyetnic 2.0 : utiliser {enum_name}.{new}, "
        "même valeur",
        DeprecationWarning,
        stacklevel=3,
    )


class _RenamedMembersMeta(EnumMeta):
    """Métaclasse des énumérations dont un membre a changé de nom en 1.0.

    Le nouveau nom est celui du membre (``.name``) ; l'ancien reste un alias de même
    valeur jusqu'à 2.0. Le lire, en attribut (``CodeSanction.EN_HORAIRE``) ou par nom
    (``CodeSanction["EN_HORAIRE"]``), émet un ``DeprecationWarning`` qui désigne la ligne
    de l'appelant. L'itération et la recherche par valeur (``CodeSanction("EH")``) ne
    voient que le nouveau nom et n'avertissent pas.
    """

    def __getattribute__(cls, name: str) -> Any:
        if name[:1] != "_":
            renamed = _RENAMED_MEMBERS.get(type.__getattribute__(cls, "__name__"))
            if renamed and name in renamed:
                _warn_renamed(type.__getattribute__(cls, "__name__"), name)
        return super().__getattribute__(name)

    def __getitem__(cls, name: str) -> Any:
        renamed = _RENAMED_MEMBERS.get(type.__getattribute__(cls, "__name__"))
        if renamed and name in renamed:
            _warn_renamed(type.__getattribute__(cls, "__name__"), name)
        return super().__getitem__(name)


class TypeInterventionExterieure(str, Enum):
    """Types d'intervention extérieure pour une organisation.

    Used in ``Organisation.typeInterventionExterieure``; the same 14 codes are
    the active ``coCatCol`` values of Document 2 (Périodes manual rev 1.4). The XSD defines
    the field as ``xs:string``: ETNIC expects the single-letter codes
    below (Organisation v8 manual rev. 6.0, list dated 2026-04-27), not
    the long French labels. ``G`` (BES) is new in v8. Codes ``R``
    (Récupération périodes) and ``S`` (CISCO Système) are struck through in
    the v7 and v8 manuals and have no member here; reading a legacy
    organisation that still carries them works (the dataclass keeps the raw
    string, the Enum simply has no matching member).
    """

    AGENCE_QUALITE = "Q"
    BES = "G"
    CONVENTION = "C"
    DISCRIMINATIONS_POSITIVES = "D"
    EHR = "E"
    FONDS_EUROPEENS = "F"
    FORMATION_PUBLICS_INFRA_SCOLARISES = "I"
    FORMATIONS_CONTINUEES = "P"
    OCTROI_PERIODES_CABINET_PROJETS_TRANSVER = "K"
    OCTROI_PERIODES_SUPPLEMENTAIRES_BONUS = "B"
    PERSONNEL_NON_CHARGE_DE_COURS = "A"
    REORIENTATION_7TQ_7P = "J"
    UNION_EUROPEENNE = "U"
    VALIDATION_DES_COMPETENCES = "V"


class CodeAdmission(str, Enum):
    """Codes d'admission pour une inscription SEPS.

    Used in ``SepsAdmission.codeAdmission``. Values pinned against XSD
    ``CodeAdmissionType``.
    """

    REUSSITE = "REUSSITE"
    TITRE_BELGE = "TITREBEL"
    TITRE_ETRANGER = "TITREETR"
    AUTRE = "AUTRE"
    AUCUN = "AUCUN"  # aucun titre requis (manuel Enregistrer Inscriptions 2.4)


class CodeSanction(str, Enum, metaclass=_RenamedMembersMeta):
    """Codes de sanction de formation : réussite, abandon, échec.

    Used in ``SepsSanction.codeSanction``. Values pinned against XSD
    ``CodeSanctionType``. ``EN_HORAIRE``, l'ancien nom d'``ECHEC``, est déprécié
    depuis 1.0 et disparaît en 2.0.
    """

    REUSSITE = "RE"
    ABANDON = "AB"
    ECHEC = "EH"
    EN_HORAIRE = "EH"  # alias déprécié d'ECHEC (1.0), retiré en 2.0


class MotifAbandon(str, Enum, metaclass=_RenamedMembersMeta):
    """Motifs d'abandon.

    Used in ``SepsSanction.motifAbandon`` when ``codeSanction == "AB"``.
    Values pinned against XSD ``MotifAbandonType``. ``MEMOIRE`` et
    ``FORMATION_JEUNES``, anciens noms de ``MISE_A_L_EMPLOI`` et ``FORCE_MAJEURE``,
    sont dépréciés depuis 1.0 et disparaissent en 2.0.
    """

    TEMPS = "TPS"
    PROFESSIONNEL = "PRO"
    FAMILIAL = "FAM"
    SANTE = "SAN"
    ATTENTES = "ATT"
    MISE_A_L_EMPLOI = "MEM"
    MEMOIRE = "MEM"  # alias déprécié de MISE_A_L_EMPLOI (1.0), retiré en 2.0
    FORCE_MAJEURE = "FMJ"
    FORMATION_JEUNES = "FMJ"  # alias déprécié de FORCE_MAJEURE (1.0), retiré en 2.0
    NUMERIQUE = "NUM"
    AUTRE = "AUT"
    INCONNU = "INC"


class DureeInoccupation(str, Enum):
    """Durée d'inoccupation.

    Used in ``SepsSpecificite.dureeInoccupation``. Values pinned against
    XSD ``DureeInoccupationType``. Les noms suivent la borne basse de chaque
    tranche : ``C00`` moins de 6 mois, ``C06`` de 6 à 12, ``C12`` de 12 à 24,
    ``C24`` plus de 24. ``MOINS_DE_SIX_MOIS`` est un alias de ``ZERO`` (1.0).
    """

    ZERO = "C00"
    MOINS_DE_SIX_MOIS = "C00"  # alias de ZERO (1.0)
    SIX_MOIS = "C06"
    DOUZE_MOIS = "C12"
    VINGT_QUATRE_MOIS = "C24"


class SituationMenage(str, Enum):
    """Situation de ménage.

    Used in ``SepsSpecificite.situationMenage``. Values pinned against
    XSD ``SituationMenageType``.
    """

    ISOLE = "ISOL"
    SANS_EMPLOI = "SSEM"
    UN_EMPLOI = "A1EM"
    INCONNU = "X"


class CodeStatut(str, Enum):
    """Statut d'une inscription (CodeStatutType).

    Used in ``Inscription.statut`` / ``InscriptionInputSave.statut``.
    Values pinned against XSD ``CodeStatutType``.
    """

    DEFINITIVE = "DE"
    ANNULEE = "AN"


class Indicateur(str, Enum):
    """Indicateur booléen ETNIC (IndicateurType) : oui / non.

    Pilote les nombreux champs ``"O"`` / ``"N"`` du contrat inscription
    (``regulier1`` / ``regulier5``, ``enfantACharge``, ``fse``, les
    indicateurs DI/DIS…). Values pinned against XSD ``IndicateurType``.
    """

    OUI = "O"
    NON = "N"


class IndicateurX(str, Enum):
    """Indicateur ternaire (IndicateurXType) : oui / non / n'accepte pas de préciser.

    Distinct de :class:`Indicateur` (qui n'accepte pas ``"X"``). Utilisé par
    ``SepsSpecificite.difficulteHandicap`` et ``difficulteAutre``. Values
    pinned against XSD ``IndicateurXType``.
    """

    OUI = "O"
    NON = "N"
    NON_PRECISE = "X"


class MotifExemption(str, Enum):
    """Motif d'exemption du droit d'inscription (MotifExemptionType, DI).

    Used in ``SepsExempteDroitInscription.motifExemption``. Libellés : spec 11
    (manuel Enregistrer Inscription 2.4, §3.1.4.4). Values pinned against XSD
    ``MotifExemptionType``.
    """

    MINEUR = "C01"                  # Mineur soumis à l'obligation scolaire
    CHOMEUR_INDEMNISE = "C02"       # Chômeur complet indemnisé
    HANDICAP = "C03"                # Étudiant avec handicap reconnu
    RIS = "C04"                     # Bénéficiaire du revenu d'intégration (RIS)
    PERSONNEL_ENSEIGNANT = "C05"    # Personnel enseignant en formation continuée
    AUTORITE_PUBLIQUE = "C06"       # Obligation d'une autorité publique
    AUTRE = "C07"                   # Autre


class MotifExemptionSpec(str, Enum):
    """Motif d'exemption du droit d'inscription spécifique (MotifExemptionSpecType, DIS).

    Réservé aux étudiants de nationalité hors CEE selon le manuel (30023), contrôle
    que la production n'applique pas (spec 11). Used in
    ``SepsExempteDroitInscriptionSpec.motifExemptionSpec``. Members are the raw
    codes; the 14 motifs (manuel Enregistrer Inscription 2.4, §3.1.4.5) are:

    - C01 Soumis à l'obligation scolaire
    - C02 Ressortissant d'un État membre UE
    - C03 Parents/tuteur belges
    - C04 Parents/tuteur (non belges) résidant en Belgique
    - C05 Marié/cohabitant avec conjoint résidant en Belgique
    - C06 Résidant en Belgique avec activité prof. ou revenu de remplacement
    - C07 Réfugié ou candidat réfugié reconnu
    - C08 Pris en charge par le CPAS
    - C09 Admis à séjourner > 3 mois (loi 15/12/1980)
    - C10 Demande de régularisation (loi 15/12/1980)
    - C11 Placé par le juge de la jeunesse
    - C12 Sous tutelle officieuse (Code civil)
    - C13 Visé par l'art. 42bis du décret du 30/06/1998
    - C50 Séjour limité aux études

    Values pinned against XSD ``MotifExemptionSpecType``. ⚠️ Préfixe ``C0x``
    partagé avec :class:`MotifExemption` mais sémantique différente.
    """

    C01 = "C01"
    C02 = "C02"
    C03 = "C03"
    C04 = "C04"
    C05 = "C05"
    C06 = "C06"
    C07 = "C07"
    C08 = "C08"
    C09 = "C09"
    C10 = "C10"
    C11 = "C11"
    C12 = "C12"
    C13 = "C13"
    C50 = "C50"


class TypeEnseignement(str, Enum):
    """Type d'enseignement (TypeEnseignementType).

    Used in ``SepsAdmission.typeEnseignement`` (obligatoire si
    ``codeAdmission == "TITREBEL"``). PRI primaire ; SIPE/SSPE secondaire
    inf./sup. plein exercice ; SIPS/SSPS secondaire inf./sup. promotion
    sociale ; SCPE/SLPE supérieur court/long plein exercice ; SCPS/SLPS
    supérieur court/long promotion sociale. Pinned against XSD
    ``TypeEnseignementType``.
    """

    PRI = "PRI"
    SIPE = "SIPE"
    SSPE = "SSPE"
    SIPS = "SIPS"
    SSPS = "SSPS"
    SCPE = "SCPE"
    SLPE = "SLPE"
    SCPS = "SCPS"
    SLPS = "SLPS"


class TitreDelivre(str, Enum):
    """Titre délivré (TitreDelivreType, 23 valeurs).

    Used in ``SepsAdmission.titreDelivre`` (obligatoire si
    ``codeAdmission == "TITREBEL"``, applicabilité selon ``typeEnseignement``).
    Members are the canonical ETNIC codes. Pinned against XSD
    ``TitreDelivreType``.
    """

    CEB = "CEB"
    CE1D = "CE1D"
    CESI = "CESI"
    CE2D = "CE2D"
    CQ4 = "CQ4"
    CESSG = "CESSG"
    CESST = "CESST"
    CESSQ = "CESSQ"
    CESSP = "CESSP"
    CESSA = "CESSA"
    CE6P = "CE6P"
    CQ6 = "CQ6"
    CQ7 = "CQ7"
    DAES = "DAES"
    BES = "BES"
    BACH = "BACH"
    MAST = "MAST"
    CESS = "CESS"
    CQSUP = "CQSUP"
    CQINF = "CQINF"
    MASTSPE = "MASTSPE"
    DOC = "DOC"
    BACHSPE = "BACHSPE"


class Equivalence(str, Enum):
    """Équivalence d'un titre étranger (EquivalenceType).

    Used in ``SepsAdmission.equivalence`` (obligatoire si
    ``codeAdmission == "TITREETR"``). Pinned against XSD ``EquivalenceType``.
    """

    SECONDAIRE_INFERIEUR = "C01"
    SECONDAIRE_SUPERIEUR = "C02"
    SUPERIEUR = "C03"
    CEB = "C04"


class ValorisationAcquis(str, Enum):
    """Valorisation des acquis à l'admission (ValorisationAcquisType).

    Used in ``SepsAdmission.valorisationAcquis`` (obligatoire si
    ``codeAdmission == "AUTRE"``). C01-C04 valorisation formelle V1-V4 ;
    C10 VANFI Test/Épreuve ; C20 VANFI Dossier ; C30 Autres ; C40 Aucun titre
    requis ; C50 Inconnu (uniquement pour les années scolaires antérieures à
    2023). Distinct de :class:`ValorisationAcquisSanction`. Pinned against
    XSD ``ValorisationAcquisType``.
    """

    C01 = "C01"
    C02 = "C02"
    C03 = "C03"
    C04 = "C04"
    C10 = "C10"
    C20 = "C20"
    C30 = "C30"
    C40 = "C40"
    C50 = "C50"


class ValorisationAcquisSanction(str, Enum):
    """Valorisation des acquis en sanction (ValorisationAcquisSanctionType).

    Used in ``SepsSanction.valorisationAcquisSanction`` (obligatoire si
    ``codeSanction == "RE"``). C00 Réussite ; C01-C04 valorisation formelle
    V1-V4 ; C05 VANFI Test/Épreuves. Distinct de :class:`ValorisationAcquis`
    (pas de C00/C05, mais C10-C40). Pinned against XSD
    ``ValorisationAcquisSanctionType``.
    """

    C00 = "C00"
    C01 = "C01"
    C02 = "C02"
    C03 = "C03"
    C04 = "C04"
    C05 = "C05"


class StatutFinFormation(str, Enum):
    """Statut de fin de formation (StatutFinFormationType, FSE).

    Used in ``SepsSanction.statutFinFormation``, pour une UE FSE seulement. Le XSD
    et le manuel 2.4 écrivent ``C01``-``C06`` (le manuel 2.1.9 écrivait ``01``-``06``).

    - C01 Mise à l'emploi après la formation
    - C02 Poursuite d'une formation dans le cadre du PI
    - C03 Poursuite d'une formation hors du cadre du PI
    - C04 Aide à la recherche d'emploi après la formation
    - C05 Réorientation vers un autre type d'action
    - C06 Fin de formation sans suite connue
    """

    C01 = "C01"
    C02 = "C02"
    C03 = "C03"
    C04 = "C04"
    C05 = "C05"
    C06 = "C06"


class Sexe(str, Enum):
    """Sexe d'un étudiant (SexeType).

    Used in ``EtudiantDetails.sexe``, ``EtudiantDetailsSave.sexe`` and the
    ``sexe`` filter of ``rechercher_etudiants``. Pinned against XSD
    ``SexeType`` (``etudiantDetails_v1.xsd``, EnregistrerEtudiant and
    RechercheEtudiants).
    """

    MASCULIN = "M"
    FEMININ = "F"
    AUTRE = "X"


class ModeEnregistrement(str, Enum):
    """Mode d'enregistrement d'un étudiant (ModeEnregistrement).

    The ``mode_enregistrement`` parameter of ``enregistrer_etudiant``: ``NISS``
    looks the student up by NISS, ``DETAILS`` by identity. Pinned against XSD
    ``ModeEnregistrement`` (``SEPSEnregistrerEtudiantMessages_external_v1.xsd``).
    """

    NISS = "NISS"
    DETAILS = "DETAILS"


class CodeNiveau(str, Enum):
    """Code niveau d'une UE (CodeNiveauType).

    Used in ``SepsUE.codeNiveau`` (lecture). Pinned against XSD
    ``CodeNiveauType``.
    """

    SI = "SI"
    SS = "SS"
    SC = "SC"
    SL = "SL"


class CodeNotification(str, Enum):
    """Type de changement notifié par ``lire_notifications`` (NotificationCodeType).

    Le contrat ne déclare que le motif ``[0-9]{2}`` ; les codes viennent du manuel
    « Notifications 2.3 » (juin 2026) ; 08 figure déjà dans l'historique du 2.1.9. Used in
    ``SepsNotification.code``.
    """

    SEXE = "02"
    NOM_PRENOM = "04"
    ADRESSE = "05"
    NATIONALITE = "06"
    NISS = "07"
    STATUT = "08"

