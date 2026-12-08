from typing import Optional
from ._helpers import _as_list, organisation_request_id, response_organisation_id, to_soap_dict
from ..exceptions import signal_business_error
from ..soap_client import SoapClientManager
from .models import (
    FormationDocument1, OrganisationId,
    Doc1PopulationList, Doc1PopulationLine,
    Doc1PopulationListSave,
)
import logging
from pprint import pformat

logger = logging.getLogger(__name__)


class Document1Service:
    """Service pour gérer les opérations sur le document 1."""

    def __init__(self):
        self.client_manager = SoapClientManager("DOCUMENT1")

    # ------------------------------------------------------------------
    # Méthodes privées
    # ------------------------------------------------------------------

    def _parse_document1_response(
        self,
        result: dict,
        organisation_id: OrganisationId,
    ) -> FormationDocument1:
        """Parse la réponse SOAP et retourne un objet FormationDocument1."""
        if not (
            result
            and 'body' in result
            and result['body'].get('response')
            and 'document1' in result['body']['response']
        ):
            # signal_business_error fait remonter le vrai code ETNIC et sa description.
            signal_business_error(result, service=self.client_manager.service_name)

        doc_data = result['body']['response']['document1']
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug("document1 : %s", pformat(doc_data))

        population_liste = None
        if doc_data.get('populationListe'):
            population_liste = Doc1PopulationList(
                population=[
                    Doc1PopulationLine(
                        coAnnEtude=p['coAnnEtude'],
                        nbEleveA=p['nbEleveA'],
                        nbEleveEhr=p['nbEleveEhr'],
                        nbEleveFse=p['nbEleveFse'],
                        nbElevePi=p['nbElevePi'],
                        nbEleveB=p['nbEleveB'],
                        nbEleveTot2a5=p['nbEleveTot2a5'],
                        nbEleveDem=p['nbEleveDem'],
                        nbEleveMin=p['nbEleveMin'],
                        nbEleveExm=p['nbEleveExm'],
                        nbElevePl=p['nbElevePl'],
                        nbEleveTot6et8=p['nbEleveTot6et8'],
                        nbEleveTotFse=p['nbEleveTotFse'],
                        nbEleveTotPi=p['nbEleveTotPi'],
                        nbEleveTotHom=p['nbEleveTotHom'],
                        nbEleveTotFem=p['nbEleveTotFem'],
                        swAppPopD1=p['swAppPopD1'],
                        swAppD1=p['swAppD1'],
                        tsMaj=p.get('tsMaj'),
                        teUserMaj=p.get('teUserMaj'),
                    )
                    for p in _as_list(doc_data['populationListe'].get('population'))
                ]
            )

        return FormationDocument1(
            id=response_organisation_id(doc_data.get('id'), organisation_id),
            populationListe=population_liste,
        )

    # ------------------------------------------------------------------
    # Opérations WSDL
    # ------------------------------------------------------------------

    def lire_document_1(self, organisation_id: OrganisationId) -> FormationDocument1:
        """Lit le Doc 1 (population par année d'études).

        Avant tout encodage, le serveur rend déjà une ligne de population à zéro
        (``swAppPopD1`` faux ; observé en production le 2026-09-16, confirmé sur
        TQ le 2026-11-10) : sa présence ne veut pas dire que le Doc 1 a été
        encodé.

        Avant l'approbation du Doc A, le serveur refuse avec l'erreur 20101 (testé
        sur TQ le 2026-11-10) : ``EtnicDocumentNotAccessibleError``.
        """
        logger.info("Lecture du document 1 pour l'organisation : %s", organisation_id)
        result = self.client_manager.call_service(
            "LireDocument1",
            id=organisation_request_id(organisation_id),
        )
        return self._parse_document1_response(result, organisation_id)

    def modifier_document_1(
        self,
        organisation_id: OrganisationId,
        population_liste: Optional[Doc1PopulationListSave] = None,
    ) -> FormationDocument1:
        """Écrit la population du Doc 1 (par année d'études).

        Seules les lignes fournies sont envoyées, et dans chaque ligne, seuls les
        champs qui ne sont pas ``None``. Ce que le serveur fait des lignes et des
        champs omis n'est pas établi (spec 03).
        """
        logger.info("Modification du document 1 pour l'organisation : %s", organisation_id)
        request_data: dict = {'id': organisation_request_id(organisation_id)}
        if population_liste is not None:
            request_data['populationListe'] = to_soap_dict(population_liste)
        result = self.client_manager.call_service("ModifierDocument1", **request_data)
        return self._parse_document1_response(result, organisation_id)

    def approuver_document_1(
        self,
        organisation_id: OrganisationId,
        population_liste: Doc1PopulationListSave,
    ) -> FormationDocument1:
        """Valide la population du Doc 1 (``swAppPopD1``, la case « Validé »).

        ``population_liste`` est obligatoire, bien que le XSD la rende
        facultative : le serveur la compare à ce qu'il a enregistré et refuse avec
        l'erreur 20104 (``EtnicConcurrencyError``) quand elle diffère ou manque
        (observé en production le 2026-09-18). Renvoyer les lignes qui viennent
        d'être lues::

            doc = lire_document_1(org_id)
            approuver_document_1(org_id, Doc1PopulationListSave.from_document(doc))

        L'approbation par l'administration (``swAppD1``) est hors de portée de
        l'établissement.
        """
        if population_liste is None:
            raise TypeError(
                "approuver_document_1() exige population_liste : le serveur refuse une "
                "approbation sans la population (erreur 20104). Utiliser "
                "Doc1PopulationListSave.from_document(lire_document_1(organisation_id))."
            )
        logger.info("Approbation du document 1 pour l'organisation : %s", organisation_id)
        request_data: dict = {
            'id': organisation_request_id(organisation_id),
            'populationListe': to_soap_dict(population_liste),
        }
        result = self.client_manager.call_service("ApprouverDocument1", **request_data)
        return self._parse_document1_response(result, organisation_id)
