"""Service SEPS - Enregistrement et modification d'étudiants."""

import logging
from typing import Optional

from ..soap_client import SoapClientManager
from ._helpers import merge_given, to_soap_dict
from .models import EnregistrerEtudiantResult, EtudiantDetailsSave, ModifierEtudiantResult
from .seps import RechercheEtudiantsService
from .seps_errors import (
    SepsEtudiantInconnuError,
    check_seps_response,
    primary_code,
    seps_messages,
    seps_response,
)

logger = logging.getLogger(__name__)


class EnregistrerEtudiantService:
    """Client pour le service SEPS EnregistrerEtudiant v1.

    Authentification par certificat X509 (PFX configuré dans .env via
    SEPS_PFX_PATH et SEPS_PFX_PASSWORD).

    Remarque : le service SEPS n'est disponible qu'en production (ws.etnic.be).

    Opérations :
    - ``enregistrer_etudiant`` : crée un étudiant dans la base CFWB
    - ``modifier_etudiant`` : modifie les données d'un étudiant existant
    """

    def __init__(self):
        self.client_manager = SoapClientManager("SEPS_ENREGISTRER_ETUDIANT")
        self._parse_etudiant = RechercheEtudiantsService._parse_etudiant
        self._recherche = RechercheEtudiantsService()

    # ------------------------------------------------------------------
    # Parsers internes
    # ------------------------------------------------------------------

    def _parse_enregistrer_response(self, result) -> EnregistrerEtudiantResult:
        check_seps_response(result)
        messages = seps_messages(result)
        etudiant = seps_response(result, "etudiant")
        bis = etudiant.get("bisCreated") if etudiant else None
        return EnregistrerEtudiantResult(
            code=primary_code(messages),
            messages=messages,
            etudiant=self._parse_etudiant(etudiant) if etudiant else None,
            bis_cree={"O": True, "N": False}.get(bis),
        )

    def _parse_modifier_response(self, result) -> ModifierEtudiantResult:
        check_seps_response(result)
        messages = seps_messages(result)
        # modifierEtudiant nomme son élément etudiantDetails (type EtudiantType).
        etudiant = seps_response(result, "etudiantDetails")
        return ModifierEtudiantResult(
            code=primary_code(messages),
            messages=messages,
            etudiant=self._parse_etudiant(etudiant) if etudiant else None,
        )

    # ------------------------------------------------------------------
    # API publique
    # ------------------------------------------------------------------

    def enregistrer_etudiant(
        self,
        mode_enregistrement: str,
        etudiant_details: EtudiantDetailsSave,
        double_flag: Optional[bool] = None,
        create_bis_flag: Optional[bool] = None,
    ) -> EnregistrerEtudiantResult:
        """Enregistre un nouvel étudiant dans la base CFWB.

        Args:
            mode_enregistrement: ``"NISS"`` (recherche par NISS) ou ``"DETAILS"``
                (recherche par données d'identité), voir
                :class:`~pyetnic.nomenclatures.ModeEnregistrement`.
            etudiant_details: Données de l'étudiant à enregistrer, le NISS seul
                en mode ``NISS``. Obligatoire : le contrat le déclare facultatif,
                mais le serveur refuse un enregistrement sans (30042).
            double_flag: Autoriser l'enregistrement en cas de doublon potentiel.
            create_bis_flag: Créer un numéro BIS si l'étudiant n'a pas de NISS.

        Returns:
            Le résultat : ``etudiant`` tel que le serveur le renvoie, ``code``
            (``cree`` pour 201, nouveau CF ; ``fusionne`` pour 200, rattaché à
            une fiche existante qui garde son CF), ``bis_cree`` et ``messages``.

        Raises:
            TypeError: ``etudiant_details`` est ``None`` ; rien n'est envoyé.
            SepsEtnicError: une sous-classe choisie par le code, pour tout refus
                (``success=false``), que le code arrive en erreur ou en
                avertissement (``SepsEtudiantExisteError`` pour 30201, avec ``cf_num``).
        """
        if etudiant_details is None:
            raise TypeError(
                "enregistrer_etudiant() exige etudiant_details : le serveur refuse un "
                "enregistrement sans fiche (erreur 30042). En mode NISS, "
                "EtudiantDetailsSave(niss=...) suffit."
            )
        kwargs = {
            "modeEnregistrement": mode_enregistrement,
            "etudiantDetails": to_soap_dict(etudiant_details),
        }
        if double_flag is not None:
            kwargs["doubleFlag"] = double_flag
        if create_bis_flag is not None:
            kwargs["createBisFlag"] = create_bis_flag

        result = self.client_manager.call_service("enregistrerEtudiant", **kwargs)
        return self._parse_enregistrer_response(result)

    def modifier_etudiant(
        self,
        cf_num: str,
        etudiant_details: EtudiantDetailsSave,
    ) -> ModifierEtudiantResult:
        """Modifie un étudiant existant (la version de l'établissement, ``cfwbDetails``).

        Un champ facultatif omis est **effacé** par le serveur, et un champ
        obligatoire à la création le reste : envoyer la fiche complète, telle
        que lue, avec les changements appliqués
        (``EtudiantDetailsSave.from_details``), ou employer
        :func:`mettre_a_jour_etudiant`, qui le fait.

        Args:
            cf_num: Numéro CF de l'étudiant (format : [0-9]{1,10}-[0-9]{2}).
            etudiant_details: La fiche complète, avec les changements.
                Obligatoire : le contrat la déclare facultative, et une
                requête sans fiche n'a jamais été essayée (elle pourrait
                effacer la version établissement).

        Returns:
            Le résultat : ``etudiant`` mis à jour, ``code`` et ``messages``.

        Raises:
            TypeError: ``etudiant_details`` est ``None`` ; rien n'est envoyé.
            SepsEtnicError: une sous-classe choisie par le code, pour tout refus
                (``success=false``), que le code arrive en erreur ou en
                avertissement (``SepsAucuneModificationError`` pour 30443).
        """
        if etudiant_details is None:
            raise TypeError(
                "modifier_etudiant() exige etudiant_details : un champ facultatif absent "
                "est effacé par le serveur. Envoyer la fiche complète "
                "(EtudiantDetailsSave.from_details) ou utiliser mettre_a_jour_etudiant."
            )
        kwargs = {"cfNum": cf_num, "etudiantDetails": to_soap_dict(etudiant_details)}

        result = self.client_manager.call_service("modifierEtudiant", **kwargs)
        return self._parse_modifier_response(result)

    def mettre_a_jour_etudiant(
        self,
        cf_num: str,
        changements: EtudiantDetailsSave,
    ) -> ModifierEtudiantResult:
        """Modifie un étudiant en gardant chaque champ non fourni.

        Lit la version de l'établissement (``cfwbDetails``) avec
        :func:`lire_etudiant`, remplace les champs de ``changements`` qui ne sont
        pas ``None`` (une ``adresse`` ou une ``naissance`` imbriquée fournie
        remplace en entier celle qui a été lue), puis envoie la fiche complète
        avec :func:`modifier_etudiant`. Pour effacer un champ, employer
        :func:`modifier_etudiant` avec ``EtudiantDetailsSave.from_details``.

        Raises:
            SepsEtudiantInconnuError: ``lire_etudiant`` ne trouve aucun étudiant.
            ValueError: l'étudiant n'a pas de version établissement où fusionner.
            SepsAucuneModificationError: rien n'a changé (30443). La première
                écriture d'une fiche inchangée a été acceptée (200), les
                suivantes refusées avec 30443 (production, 2026-11-25).
        """
        etudiant = self._recherche.lire_etudiant(cf_num)
        if etudiant is None:
            raise SepsEtudiantInconnuError(None, f"lireEtudiant ne trouve aucun étudiant {cf_num}")
        if etudiant.cfwbDetails is None:
            raise ValueError(
                f"l'étudiant {cf_num} n'a pas de version établissement (cfwbDetails) où fusionner : "
                "envoyer la fiche complète avec modifier_etudiant"
            )
        merged = merge_given(EtudiantDetailsSave.from_details(etudiant.cfwbDetails), changements)
        return self.modifier_etudiant(cf_num, merged)
