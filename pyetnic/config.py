"""Configuration centralisée des services ETNIC.

Les attributs de Config se résolvent paresseusement (à l'accès, pas à l'import).
Un intégrateur (Django par exemple) peut ainsi fixer les identifiants par
programme avant le premier appel SOAP, sans toucher à os.environ avant l'import.

Usage :
    from pyetnic.config import Config

    # Fixer les identifiants par programme
    Config.ENV = "prod"
    Config.USERNAME = "my_user"
    Config.PASSWORD = "my_pass"

    # Ou s'en remettre à .env / os.environ (chargés au premier accès)
"""

from __future__ import annotations

import logging
import os
from typing import Any, Callable, NamedTuple, Optional

logger = logging.getLogger(__name__)

def _load_dotenv_compat() -> None:
    """Charge .env sans planter sur les anciens encodages Windows."""
    from dotenv import load_dotenv

    try:
        load_dotenv(encoding="utf-8")
        return
    except UnicodeDecodeError:
        logger.warning("Impossible de décoder .env en UTF-8. Nouvel essai en cp1252.")

    try:
        load_dotenv(encoding="cp1252")
    except UnicodeDecodeError:
        logger.warning("Impossible de décoder .env en cp1252. Le fichier .env n'est pas chargé.")


class ServiceConfig(NamedTuple):
    endpoint: str
    wsdl_path: str
    binding_name: str
    auth_type: str = "username_token"  # "username_token" | "x509_pfx"


# ---------------------------------------------------------------------------
# Correspondance : attribut de Config → (variable d'environnement, valeur par défaut,
# convertisseur). USERNAME et PASSWORD sont dynamiques (ils dépendent de ENV) et
# traités à part. Le convertisseur ne s'applique qu'aux valeurs lues dans
# l'environnement ; une valeur fixée explicitement (``Config.X = value``) est gardée
# telle quelle.
# ---------------------------------------------------------------------------
_SIMPLE_ENV_MAP: dict[str, tuple[str, Optional[str], Optional[Callable[[str], Any]]]] = {
    "ENV": ("ENV", "dev", None),
    "ANNEE_SCOLAIRE": ("DEFAULT_SCHOOLYEAR", "2023-2024", None),
    "ETAB_ID": ("DEFAULT_ETABID", None, int),
    "IMPL_ID": ("DEFAULT_IMPLID", None, int),
    "SEPS_PFX_PATH": ("SEPS_PFX_PATH", None, None),
    "SEPS_PFX_PASSWORD": ("SEPS_PFX_PASSWORD", None, None),
    # Connexions que garde le pool HTTP de chaque service ; None vaut la valeur par défaut de
    # requests, 10. À relever au-delà du nombre de threads qui appellent un même service en
    # même temps (voir soap_client._pool_maxsize).
    "POOL_MAXSIZE": ("PYETNIC_POOL_MAXSIZE", None, int),
}

_ALL_CONFIG_ATTRS = {*_SIMPLE_ENV_MAP, "USERNAME", "PASSWORD", "SERVICES"}


class _ConfigMeta(type):
    """Métaclasse qui résout paresseusement les attributs de Config.

    La lecture d'un attribut passe par __getattr__ (la classe n'en définit aucun).
    Une écriture ``Config.FOO = val`` va dans ``_overrides`` : la lecture suivante
    rend cette valeur au lieu de consulter os.environ.
    """

    _overrides: dict[str, Any] = {}
    _dotenv_loaded: bool = False

    # -- chargement de .env -------------------------------------------------

    def _ensure_dotenv(cls) -> None:
        """Charge .env au premier accès à un attribut."""
        if not _ConfigMeta._dotenv_loaded:
            _load_dotenv_compat()
            _ConfigMeta._dotenv_loaded = True

    # -- accès aux attributs ------------------------------------------------

    def __getattr__(cls, name: str) -> Any:
        if name not in _ALL_CONFIG_ATTRS:
            raise AttributeError(f"type object 'Config' has no attribute {name!r}")

        # 1. Une valeur fixée explicitement l'emporte
        if name in _ConfigMeta._overrides:
            return _ConfigMeta._overrides[name]

        # 2. .env doit être chargé
        cls._ensure_dotenv()

        # 3. Attributs dynamiques
        if name == "USERNAME":
            return os.getenv(f"{cls.ENV.upper()}_USERNAME")
        if name == "PASSWORD":
            return os.getenv(f"{cls.ENV.upper()}_PASSWORD")
        if name == "SERVICES":
            return cls._build_services()

        # 4. Lecture simple de l'environnement
        env_var, default, caster = _SIMPLE_ENV_MAP[name]
        value: Any = os.getenv(env_var, default)
        if value is not None and caster is not None:
            try:
                value = caster(value)
            except (ValueError, TypeError):
                # Une valeur d'environnement invalide (une chaîne vide pour un
                # int, par exemple) donne None au lieu de planter à l'import.
                # Config.validate() signalera la valeur manquante s'il le faut.
                value = None
        return value

    def __setattr__(cls, name: str, value: Any) -> None:
        if name in _ALL_CONFIG_ATTRS:
            _ConfigMeta._overrides[name] = value
        else:
            type.__setattr__(cls, name, value)


class Config(metaclass=_ConfigMeta):
    """Configuration centralisée de l'application.

    Tous les attributs se résolvent paresseusement, à l'accès. Une simple
    affectation remplace n'importe lequel (``Config.USERNAME = "foo"``).
    """

    @classmethod
    def load_from_dotenv(cls) -> None:
        """Charge explicitement le fichier .env. Idempotente : s'appelle sans risque plusieurs fois."""
        cls._ensure_dotenv()

    @classmethod
    def validate(cls) -> bool:
        """Vérifie que les variables d'environnement requises sont présentes."""
        missing = []

        if not cls.USERNAME:
            missing.append(f"{cls.ENV.upper()}_USERNAME")
        if not cls.PASSWORD:
            missing.append(f"{cls.ENV.upper()}_PASSWORD")

        if missing:
            logger.warning("Variables d'environnement manquantes : %s", ", ".join(missing))
            return False

        return True

    @classmethod
    def get_verify_ssl(cls) -> bool:
        """Indique si les certificats TLS sont vérifiés : toujours, depuis 0.3.0.

        Tous les services, EPROM comme SEPS, s'appellent désormais sur la
        passerelle ETNIC (``ws.etnic.be`` / ``ws-tq.etnic.be``), dont les
        certificats remontent à une autorité de certification publique dans les
        deux environnements. Les anciens hôtes EPROM
        (``services-web(.tq).etnic.be:11443``) obligeaient à couper la
        vérification sur TQ.
        """
        return True

    @classmethod
    def _build_services(cls) -> dict[str, ServiceConfig]:
        """Construit le dictionnaire SERVICES d'après la valeur courante de ENV.

        Les points d'accès sont ceux qu'annonce le catalogue SOA, sur la
        passerelle ETNIC (``ws.etnic.be`` en production, ``ws-tq.etnic.be`` sur
        TQ) ; ``tools/refresh_contracts.py`` signale tout écart.
        """
        env = cls.ENV
        return {
            "LISTE_FORMATIONS": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formations/liste/v2",
                wsdl_path="EPROM_Formations_Liste_2.0/EpromFormationsListeService_external_v2.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formations/liste/v2}EPROMFormationsListeExternalV2Binding",
            ),
            "ORGANISATION": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formation/organisation/v8",
                wsdl_path="EPROM_Formation_Organisation_8.0/EpromFormationOrganisationService_v8.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formation/organisation/v8}EPROMFormationOrganisationV8Binding",
            ),
            "DOCUMENT1": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formation/document1/v1",
                wsdl_path="EPROM_Formation_Population_1.0/EpromFormationDocument1Service_external_v1.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formation/document1/v1}EPROMFormationDocument1ExternalV1Binding",
            ),
            "DOCUMENT1D": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formation/document1D/v1",
                wsdl_path="EPROM_Formation_Droits_Inscription_1.0/EpromFormationDocument1DService_external_v1.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formation/document1D/v1}EPROMFormationDocument1DExternalV1Binding",
            ),
            "DOCUMENT2": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formation/document2/v1",
                wsdl_path="EPROM_Formation_Periodes_1.0/EpromFormationDocument2Service_external_v1.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formation/document2/v1}EPROMFormationDocument2ExternalV1Binding",
            ),
            "DOCUMENT3": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/eprom/formation/document3/v1",
                wsdl_path="EPROM_Document_3_1.0/EpromFormationDocument3Service_external_v1.wsdl",
                binding_name="{http://services-web.etnic.be/eprom/formation/document3/v1}EPROMFormationDocument3ExternalV1Binding",
            ),
            "SEPS_RECHERCHE_ETUDIANTS": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/seps/rechercheEtudiants/v1",
                wsdl_path="SEPS_Recherche_Etudiants_2.1/SEPSRechercheEtudiantsService_external_v1.wsdl",
                binding_name="{http://ws.etnic.be/seps/rechercheEtudiants/v1}SEPSRechercheEtudiantsV1ExternalBinding",
                auth_type="x509_pfx",
            ),
            "SEPS_ENREGISTRER_ETUDIANT": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/seps/enregistrerEtudiant/v1",
                wsdl_path="SEPS_Enregistrer_Etudiant_2.1/SEPSEnregistrerEtudiantService_external_v1.wsdl",
                binding_name="{http://ws.etnic.be/seps/enregistrerEtudiant/v1}SEPSEnregistrerEtudiantV1ExternalBinding",
                auth_type="x509_pfx",
            ),
            "SEPS_ENREGISTRER_INSCRIPTION": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/seps/enregistrerInscription/v1",
                wsdl_path="SEPS_Enregistrer_Inscription_2.1/SEPSEnregistrerInscriptionService_external_v1.wsdl",
                binding_name="{http://ws.etnic.be/seps/enregistrerInscription/v1}SEPSEnregistrerInscriptionV1ExternalBinding",
                auth_type="x509_pfx",
            ),
            "SEPS_RECHERCHE_INSCRIPTIONS": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/seps/rechercheInscriptions/v1",
                wsdl_path="SEPS_Recherche_Inscriptions_2.1/SEPSRechercheInscriptionsService_external_v1.wsdl",
                binding_name="{http://ws.etnic.be/seps/rechercheInscriptions/v1}SEPSRechercheInscriptionsV1ExternalBinding",
                auth_type="x509_pfx",
            ),
            "SEPS_NOTIFICATIONS": ServiceConfig(
                endpoint=f"https://ws{'-tq' if env == 'dev' else ''}.etnic.be/seps/notifications/v1",
                wsdl_path="SEPS_Notifications_1.0.8/SEPSNotificationsService_external_v1.wsdl",
                binding_name="{http://ws.etnic.be/seps/notifications/v1}SEPSNotificationsV1ExternalBinding",
                auth_type="x509_pfx",
            ),
        }

    @classmethod
    def _reset(cls) -> None:
        """Efface les valeurs fixées et l'état du chargement de .env. Réservé aux tests."""
        _ConfigMeta._overrides.clear()
        _ConfigMeta._dotenv_loaded = False
