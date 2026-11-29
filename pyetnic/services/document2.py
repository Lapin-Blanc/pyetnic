from typing import Optional
from ._helpers import _as_list, organisation_request_id, response_organisation_id, to_soap_dict
from ..exceptions import signal_business_error
from ..soap_client import SoapClientManager
from .models import (
    FormationDocument2, OrganisationId,
    Doc2ActiviteEnseignementDetail, Doc2ActiviteEnseignementList, Doc2ActiviteEnseignementLine,
    Doc2ActiviteEnseignementListSave,
    Doc2InterventionExtList, Doc2InterventionExtLine,
    Doc2InterventionExtListSave,
    Doc2PeriodeExtList, Doc2PeriodeExtLine,
)
import logging
from pprint import pformat

logger = logging.getLogger(__name__)


class Document2Service:
    """Service pour gérer les opérations sur le document 2."""

    def __init__(self):
        self.client_manager = SoapClientManager("DOCUMENT2")

    # ------------------------------------------------------------------
    # Méthodes privées
    # ------------------------------------------------------------------

    def _parse_document2_response(
        self,
        result: dict,
        organisation_id: OrganisationId,
    ) -> Optional[FormationDocument2]:
        """Parse la réponse SOAP et retourne un objet FormationDocument2."""
        if not (
            result
            and 'body' in result
            and result['body'].get('response')
            and 'document2' in result['body']['response']
        ):
            # Let signal_business_error surface the real ETNIC code + description.
            return signal_business_error(result, service=self.client_manager.service_name)

        doc_data = result['body']['response']['document2']
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug("document2 : %s", pformat(doc_data))

        activite_enseignement_detail = None
        if doc_data.get('activiteEnseignementDetail'):
            ae = doc_data['activiteEnseignementDetail']
            activite_enseignement_detail = Doc2ActiviteEnseignementDetail(
                activiteEnseignementListe=Doc2ActiviteEnseignementList(
                    activiteEnseignement=[
                        Doc2ActiviteEnseignementLine(
                            coNumBranche=line['coNumBranche'],
                            coCategorie=line['coCategorie'],
                            teNomBranche=line['teNomBranche'],
                            coAnnEtude=line['coAnnEtude'],
                            nbEleveC1=line['nbEleveC1'],
                            nbPeriodeBranche=line['nbPeriodeBranche'],
                            nbPeriodePrevueAn1=line['nbPeriodePrevueAn1'],
                            nbPeriodePrevueAn2=line['nbPeriodePrevueAn2'],
                            nbPeriodeReelleAn1=line['nbPeriodeReelleAn1'],
                            nbPeriodeReelleAn2=line['nbPeriodeReelleAn2'],
                            coAdmReg=line['coAdmReg'],
                            coOrgReg=line['coOrgReg'],
                            coBraReg=line['coBraReg'],
                            coEtuReg=line['coEtuReg'],
                        )
                        for line in _as_list(ae.get('activiteEnseignementListe', {}).get('activiteEnseignement'))
                    ]
                ),
                nbTotPeriodePrevueAn1=ae['nbTotPeriodePrevueAn1'],
                nbTotPeriodePrevueAn2=ae['nbTotPeriodePrevueAn2'],
                nbTotPeriodeReelleAn1=ae['nbTotPeriodeReelleAn1'],
                nbTotPeriodeReelleAn2=ae['nbTotPeriodeReelleAn2'],
            )

        intervention_exterieure_liste = None
        if doc_data.get('interventionExterieureListe'):
            ie_list = doc_data['interventionExterieureListe']
            intervention_exterieure_liste = Doc2InterventionExtList(
                interventionExterieure=[
                    Doc2InterventionExtLine(
                        coNumIex=ie['coNumIex'],
                        coCatCol=ie['coCatCol'],
                        teTypeInterventionExt=ie['teTypeInterventionExt'],
                        coObjFse=ie['coObjFse'],
                        teSousTypeInterventionExt=ie['teSousTypeInterventionExt'],
                        coRefPro=ie['coRefPro'],
                        coCriCee=ie['coCriCee'],
                        periodeListe=Doc2PeriodeExtList(
                            periode=[
                                Doc2PeriodeExtLine(
                                    coCodePar=p['coCodePar'],
                                    teLibPeriode=p['teLibPeriode'],
                                    nbPerAn1=p['nbPerAn1'],
                                    nbPerAn2=p['nbPerAn2'],
                                )
                                for p in _as_list(ie.get('periodeListe', {}).get('periode'))
                            ]
                        ) if ie.get('periodeListe') else None,
                    )
                    for ie in _as_list(ie_list.get('interventionExterieure'))
                ]
            )

        return FormationDocument2(
            id=response_organisation_id(doc_data.get('id'), organisation_id),
            activiteEnseignementDetail=activite_enseignement_detail,
            interventionExterieureListe=intervention_exterieure_liste,
            swAppD2=doc_data.get('swAppD2', False),
            tsMaj=doc_data.get('tsMaj'),
            teUserMaj=doc_data.get('teUserMaj'),
        )

    # ------------------------------------------------------------------
    # Opérations WSDL
    # ------------------------------------------------------------------

    def lire_document_2(self, organisation_id: OrganisationId) -> Optional[FormationDocument2]:
        """Read Doc 2 (teaching periods).

        Refused until the Doc 1 population has been validated: the Doc 2 does
        not exist before that, and the server answers error 20103 (tested on
        TQ, 2026-11-10), raised as ``EtnicDocumentNotAccessibleError``.

        At validation it appears as a skeleton: every branch of the dossier
        with its volume (``nbPeriodeBranche``), lines 91 to 99 included, every
        figure at 0 (observed in production, 2026-09-18, tested on TQ,
        2026-11-10). ``nbEleveC1`` is 0 too: the Doc 1 head count is not
        carried over (tested on TQ, 2026-11-10).
        """
        logger.info("Lecture du document 2 pour l'organisation : %s", organisation_id)
        result = self.client_manager.call_service(
            "LireDocument2",
            id=organisation_request_id(organisation_id),
        )
        return self._parse_document2_response(result, organisation_id)

    def modifier_document_2(
        self,
        organisation_id: OrganisationId,
        activite_enseignement_liste: Optional[Doc2ActiviteEnseignementListSave] = None,
        intervention_exterieure_liste: Optional[Doc2InterventionExtListSave] = None,
    ) -> Optional[FormationDocument2]:
        """Write Doc 2 (teaching periods).

        Only the fields provided are sent. The server updates the activity
        lines sent, line by line; lines left out are not modified (tested on
        TQ, 2026-11-10: two branches written at 10 and 20, then only the first
        sent at 11, the second stayed at 20). This is unlike Doc 3, where
        :func:`modifier_document_3` replaces the teacher list of each branch
        sent. The first write sets ``statutDocumentPopulationPeriodes`` to
        "Encodé école" (tested on TQ, 2026-11-10). There is no school-side
        approval of Doc 2: the administration sets ``swAppD2``, after which
        writes are presumably refused (error 1530, the manual's label; its
        link to ``swAppD2`` is not confirmed, spec 04).
        """
        logger.info("Modification du document 2 pour l'organisation : %s", organisation_id)
        request_data: dict = {'id': organisation_request_id(organisation_id)}
        if activite_enseignement_liste is not None:
            request_data['activiteEnseignementListe'] = to_soap_dict(activite_enseignement_liste)
        if intervention_exterieure_liste is not None:
            request_data['interventionExterieureListe'] = to_soap_dict(intervention_exterieure_liste)
        result = self.client_manager.call_service("ModifierDocument2", **request_data)
        return self._parse_document2_response(result, organisation_id)
