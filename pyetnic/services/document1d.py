"""EPROM Formation Document 1D : population au 5/10 et droits d'inscription.

Le service « droits d'inscription » (``/eprom/formation/document1D/v1``) porte,
par année d'études, la population comptée au 5/10 de l'UE (``nbEleves5ieme``) et
le droit d'inscription (``mtDroitsInscription``). Son statut est
``statutDocumentDroitsInscription`` dans :func:`lister_formations`.

Une ligne passe par deux phases (manuel §3.1.4.1, testé sur TQ le 2026-11-24) :
la population s'écrit jusqu'à ce que l'établissement l'approuve avec
:func:`approuver_document_1d` (``swAppPopD1D``), puis elle est refusée (erreur
1545) ; le droit d'inscription seulement après (erreur 20112 avant ; le manuel la
numérote 1546). Une fois le document approuvé par l'administration
(``swAppD1D``), les écritures sont refusées avec l'erreur 1530 selon le manuel
(non observé). pyetnic ne vérifie pas ces phases lui-même : le serveur décide, et
son refus remonte en exception typée.

Chaque champ des modèles (``FormationDocument1D`` et les classes
``Doc1DDroitInscription*``) porte son sens dans ses métadonnées,
``dataclasses.fields(...)[i].metadata`` ; la spec 06 donne les détails.
"""

from __future__ import annotations

import logging
from pprint import pformat

from ..exceptions import signal_business_error
from ..soap_client import SoapClientManager
from ._helpers import _as_list, organisation_request_id, response_organisation_id, to_soap_dict
from .models import (
    Doc1DDroitInscriptionLine,
    Doc1DDroitInscriptionList,
    Doc1DDroitInscriptionListAppr,
    Doc1DDroitInscriptionListSave,
    FormationDocument1D,
    OrganisationId,
)

logger = logging.getLogger(__name__)


class Document1DService:
    """Opérations du Document 1D (droits d'inscription)."""

    def __init__(self) -> None:
        self.client_manager = SoapClientManager("DOCUMENT1D")

    def _parse_document1d_response(
        self,
        result: dict,
        organisation_id: OrganisationId,
    ) -> FormationDocument1D:
        if not (
            result
            and 'body' in result
            and result['body'].get('response')
            and 'document1D' in result['body']['response']
        ):
            signal_business_error(result, service=self.client_manager.service_name)

        doc_data = result['body']['response']['document1D']
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug("document1D : %s", pformat(doc_data))

        droit_inscription_liste = None
        if doc_data.get('droitInscriptionListe'):
            droit_inscription_liste = Doc1DDroitInscriptionList(
                droitInscription=[
                    Doc1DDroitInscriptionLine(
                        coAnnEtude=line['coAnnEtude'],
                        nbEleves5ieme=line['nbEleves5ieme'],
                        mtDroitsInscription=line['mtDroitsInscription'],
                        mtDroitsInscriptionOccupationnel=line['mtDroitsInscriptionOccupationnel'],
                        swAppPopD1D=line['swAppPopD1D'],
                        swAppD1D=line['swAppD1D'],
                        tsMaj=line.get('tsMaj'),
                        teUserMaj=line.get('teUserMaj'),
                    )
                    for line in _as_list(doc_data['droitInscriptionListe'].get('droitInscription'))
                ]
            )

        return FormationDocument1D(
            id=response_organisation_id(doc_data.get('id'), organisation_id),
            droitInscriptionListe=droit_inscription_liste,
        )

    def lire_document_1d(self, organisation_id: OrganisationId) -> FormationDocument1D:
        """Lit le Document 1D : la population au 5/10 et le droit d'inscription, une ligne par année d'études.

        Refusé avec l'erreur 20101 tant que le Doc A (l'organisation) n'est pas
        approuvé (observé en production le 2026-11-24) :
        ``EtnicDocumentNotAccessibleError``. N'attend ni le Document 1 ni le 2.

        Avant toute écriture, le serveur rend déjà une ligne squelette :
        ``coAnnEtude`` « 1 », tous les chiffres à 0, ``swAppPopD1D`` et
        ``swAppD1D`` faux, et pas de ``statutDocumentDroitsInscription`` dans
        :func:`lister_formations` (testé sur TQ, observé en production, le
        2026-11-24) : sa présence ne veut pas dire que le document a été encodé.
        Des chiffres à 0 ne prouvent rien non plus, puisque des documents
        approuvés se lisent aussi à 0 (production, 2026-11-24) : ce sont les deux
        approbations et le statut qui distinguent les états. Le statut vaut
        « Encodé école » dès la première écriture d'une population et le reste
        après l'approbation par l'établissement (TQ) ; il vaut « Approuvé » avec
        ``swAppD1D`` vrai (production). L'administration peut approuver sans
        l'établissement : ``swAppD1D`` vrai, ``swAppPopD1D`` faux (observé une
        fois en production, le 2026-11-24).
        """
        logger.info("Lecture du document 1D pour l'organisation : %s", organisation_id)
        result = self.client_manager.call_service(
            "LireDocument1D",
            id=organisation_request_id(organisation_id),
        )
        return self._parse_document1d_response(result, organisation_id)

    def modifier_document_1d(
        self,
        organisation_id: OrganisationId,
        droit_inscription_liste: Doc1DDroitInscriptionListSave,
    ) -> FormationDocument1D:
        """Écrit la population au 5/10 ou le droit d'inscription de certaines années d'études.

        Une ligne vise son année par ``coAnnEtude`` (une année inconnue : erreur
        2106, ``EtnicValidationError``) et n'envoie que ses champs qui ne sont pas
        ``None`` :

        - ``nbEleves5ieme`` jusqu'à l'approbation de la population par
          l'établissement ; après, erreur 1545 (``EtnicAlreadyApprovedError``) ;
        - ``mtDroitsInscription`` seulement après cette approbation ; avant, erreur
          20112 (``EtnicDocumentNotAccessibleError`` ; le manuel la numérote 1546).

        Les deux testés sur TQ le 2026-11-24. La première écriture d'une
        population fait passer ``statutDocumentDroitsInscription`` à « Encodé
        école ». Une liste vide est acceptée et fait bouger ``tsMaj``. Ce que le
        serveur fait d'une ligne ou d'un champ omis n'est pas établi (spec 06).
        Après l'approbation par l'administration, les écritures sont refusées avec
        l'erreur 1530 selon le manuel (``EtnicAlreadyApprovedError`` ; non
        observé).
        """
        logger.info("Modification du document 1D pour l'organisation : %s", organisation_id)
        result = self.client_manager.call_service(
            "ModifierDocument1D",
            id=organisation_request_id(organisation_id),
            droitInscriptionListe=to_soap_dict(droit_inscription_liste),
        )
        return self._parse_document1d_response(result, organisation_id)

    def approuver_document_1d(
        self,
        organisation_id: OrganisationId,
        droit_inscription_liste: Doc1DDroitInscriptionListAppr,
    ) -> FormationDocument1D:
        """Approuve la population au 5/10 (``swAppPopD1D``, l'approbation par l'établissement).

        Renvoyer, par année d'études, le ``nbEleves5ieme`` qui vient d'être lu :
        le serveur vérifie que rien n'a changé depuis (erreur 20104, testé sur TQ
        le 2026-11-24 ; ``EtnicConcurrencyError``). Construire la liste à partir
        d'une lecture avec :meth:`Doc1DDroitInscriptionListAppr.from_document`.
        Après l'approbation, la population est figée et les droits d'inscription
        peuvent s'écrire ; une nouvelle approbation est refusée (erreur 1545,
        ``EtnicAlreadyApprovedError``), et ``statutDocumentDroitsInscription``
        reste « Encodé école » (TQ, 2026-11-24). Une approbation avec une liste
        vide n'a pas été essayée.
        """
        logger.info("Approbation du document 1D pour l'organisation : %s", organisation_id)
        result = self.client_manager.call_service(
            "ApprouverDocument1D",
            id=organisation_request_id(organisation_id),
            droitInscriptionListe=to_soap_dict(droit_inscription_liste),
        )
        return self._parse_document1d_response(result, organisation_id)
