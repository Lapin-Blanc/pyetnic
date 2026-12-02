"""
Module pour le service de liste des formations.

Ce module fournit des fonctions pour lister les formations organisables
et les formations existantes avec leurs organisations.
"""

from __future__ import annotations

from typing import Any, Optional
from ..soap_client import SoapClientManager, SoapError
from ..config import Config
from ..exceptions import extract_error_info, map_etnic_error_code_to_class
from ._helpers import _as_list, _flatten_messages
from .models import Formation, FormationsListeResult, OrganisationApercu, OrganisationId, StatutDocument
import logging
from pprint import pformat

# Configuration du logging
logger = logging.getLogger(__name__)


class FormationsListeService:
    """Service pour gérer les listes de formations."""
    
    def __init__(self):
        """Initialise le service de liste des formations."""
        self.client_manager = SoapClientManager("LISTE_FORMATIONS")
    
    def lister_formations_organisables(
        self,
        annee_scolaire: str | None = None,
        etab_id: int | None = None,
        impl_id: int | None = None,
    ) -> FormationsListeResult:
        """List the formations the establishment may organise in a school year.

        A refused call raises a typed ``EtnicBusinessError``, a failed one an
        ``EtnicTransportError``. In the deprecated permissive mode
        (:func:`permissive_errors`) both return
        ``FormationsListeResult(success=False, formations=[])``, which iterates
        like an empty catalogue: check ``success`` there.
        """
        try:
            request_data = {
                "anneeScolaire": annee_scolaire if annee_scolaire is not None else Config.ANNEE_SCOLAIRE,
                "etabId": etab_id if etab_id is not None else Config.ETAB_ID,
                "implId": impl_id if impl_id is not None else Config.IMPL_ID,
            }

            result = self.client_manager.call_service("ListerFormationsOrganisables", **request_data)

            if result['body']['success']:
                formations = []
                for f in _as_list((result['body'].get('response') or {}).get('formation')):
                    formations.append(Formation(
                        numAdmFormation=f['numAdmFormation'],
                        libelleFormation=f['libelleFormation'],
                        codeFormation=f['codeFormation'],
                        organisations=[]  # Liste vide car pas d'organisations pour les formations organisables
                    ))
                return FormationsListeResult(True, formations)
            else:
                if Config.RAISE_ON_ERROR:
                    code, description, request_id = extract_error_info(result)
                    cls = map_etnic_error_code_to_class(code, self.client_manager.service_name)
                    raise cls(
                        f"ListerFormationsOrganisables a échoué (code={code}, description={description})",
                        code=code,
                        description=description,
                        request_id=request_id,
                    )
                return FormationsListeResult(False, [], messages=_flatten_messages(result['body'].get('messages')))

        except SoapError as e:
            if Config.RAISE_ON_ERROR:
                raise
            return FormationsListeResult(False, [], messages=[str(e)])

    def lister_formations(
        self,
        annee_scolaire: str | None = None,
        etab_id: int | None = None,
        impl_id: int | None = None,
    ) -> FormationsListeResult:
        """List the organised formations with their organisations and statuses.

        The only service that returns the four document statuses of an
        organisation. A refused call raises a typed ``EtnicBusinessError``, a
        failed one an ``EtnicTransportError``. In the deprecated permissive
        mode (:func:`permissive_errors`) both return
        ``FormationsListeResult(success=False, formations=[])``, which iterates
        like a year without any organisation: check ``success`` there.
        """
        logger.info("Appel de lister_formations")
        if annee_scolaire is None:
            annee_scolaire = Config.ANNEE_SCOLAIRE
        if etab_id is None:
            etab_id = Config.ETAB_ID
        if impl_id is None:
            impl_id = Config.IMPL_ID
        try:
            request_data = {
                "anneeScolaire": annee_scolaire,
                "etabId": etab_id,
                "implId": impl_id,
            }
            
            result = self.client_manager.call_service("ListerFormations", **request_data)
            if result['body']['success']:
                if logger.isEnabledFor(logging.DEBUG):
                    logger.debug("Résultat : %s", pformat(result))
                formations = []
                for f in _as_list((result['body'].get('response') or {}).get('formation')):
                    if logger.isEnabledFor(logging.DEBUG):
                        logger.debug("Formation : %s", pformat(f))
                    organisations = []
                    for org_data in _as_list(f.get('organisation')):
                        if logger.isEnabledFor(logging.DEBUG):
                            logger.debug("Organisation : %s", pformat(org_data))
                        # The answer names the implantation only when the request does not
                        # (#51): a request filtered on impl_id lists that implantation alone.
                        returned_impl = org_data.get('implId')
                        org_id = OrganisationId(
                            anneeScolaire=annee_scolaire,
                            etabId=etab_id,
                            numAdmFormation=f['numAdmFormation'],
                            numOrganisation=org_data['numOrganisation'],
                            implId=returned_impl if returned_impl is not None else impl_id,
                        )
                        organisation = OrganisationApercu(
                            id=org_id,
                            dateDebutOrganisation=org_data['dateDebutOrganisation'],
                            dateFinOrganisation=org_data['dateFinOrganisation'],
                            statutDocumentOrganisation=StatutDocument(**org_data['statutDocumentOrganisation']) if org_data.get('statutDocumentOrganisation') else None,
                            statutDocumentPopulationPeriodes=StatutDocument(**org_data['statutDocumentPopulationPeriodes']) if org_data.get('statutDocumentPopulationPeriodes') else None,
                            statutDocumentDroitsInscription=StatutDocument(**org_data['statutDocumentDroitsInscription']) if org_data.get('statutDocumentDroitsInscription') else None,
                            statutDocumentAttributions=StatutDocument(**org_data['statutDocumentAttributions']) if org_data.get('statutDocumentAttributions') else None,
                        )
                        organisations.append(organisation)
                    formations.append(Formation(
                        numAdmFormation=f['numAdmFormation'],
                        libelleFormation=f['libelleFormation'],
                        codeFormation=f['codeFormation'],
                        organisations=organisations
                    ))
                return FormationsListeResult(True, formations)
            else:
                if Config.RAISE_ON_ERROR:
                    code, description, request_id = extract_error_info(result)
                    cls = map_etnic_error_code_to_class(code, self.client_manager.service_name)
                    raise cls(
                        f"ListerFormations a échoué (code={code}, description={description})",
                        code=code,
                        description=description,
                        request_id=request_id,
                    )
                return FormationsListeResult(False, [], messages=_flatten_messages(result['body'].get('messages')))

        except SoapError as e:
            if Config.RAISE_ON_ERROR:
                raise
            return FormationsListeResult(False, [], messages=[str(e)])

