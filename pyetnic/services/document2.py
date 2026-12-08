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
    ) -> FormationDocument2:
        """Parse la réponse SOAP et retourne un objet FormationDocument2."""
        if not (
            result
            and 'body' in result
            and result['body'].get('response')
            and 'document2' in result['body']['response']
        ):
            # signal_business_error fait remonter le vrai code ETNIC et sa description.
            signal_business_error(result, service=self.client_manager.service_name)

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

    def lire_document_2(self, organisation_id: OrganisationId) -> FormationDocument2:
        """Lit le Doc 2 (périodes d'enseignement).

        Refusé tant que la population du Doc 1 n'a pas été validée : le Doc 2
        n'existe pas avant, et le serveur répond par l'erreur 20103 (testé sur TQ
        le 2026-11-10), levée en ``EtnicDocumentNotAccessibleError``.

        À la validation, il apparaît sous forme de squelette : chaque branche du
        dossier avec son volume (``nbPeriodeBranche``), lignes 91 à 99 comprises,
        tous les chiffres à 0 (observé en production le 2026-09-18, testé sur TQ
        le 2026-11-10). ``nbEleveC1`` vaut 0 aussi : l'effectif du Doc 1 n'est pas
        reporté (testé sur TQ le 2026-11-10).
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
    ) -> FormationDocument2:
        """Écrit le Doc 2 (périodes d'enseignement).

        Seuls les champs fournis sont envoyés. Le serveur met à jour les lignes
        d'activité envoyées, ligne par ligne ; les lignes omises ne sont pas
        modifiées (testé sur TQ le 2026-11-10 : deux branches écrites à 10 et 20,
        puis seule la première envoyée à 11, la seconde est restée à 20). À la
        différence du Doc 3, où :func:`modifier_document_3` remplace la liste des
        enseignants de chaque branche envoyée. La première écriture fait passer
        ``statutDocumentPopulationPeriodes`` à « Encodé école » (testé sur TQ le
        2026-11-10). Le Doc 2 n'a pas d'approbation côté établissement :
        l'administration fixe ``swAppD2``, après quoi les écritures sont
        vraisemblablement refusées (erreur 1530, d'après le libellé du manuel ;
        son lien avec ``swAppD2`` n'est pas confirmé, spec 04).
        """
        logger.info("Modification du document 2 pour l'organisation : %s", organisation_id)
        request_data: dict = {'id': organisation_request_id(organisation_id)}
        if activite_enseignement_liste is not None:
            request_data['activiteEnseignementListe'] = to_soap_dict(activite_enseignement_liste)
        if intervention_exterieure_liste is not None:
            request_data['interventionExterieureListe'] = to_soap_dict(intervention_exterieure_liste)
        result = self.client_manager.call_service("ModifierDocument2", **request_data)
        return self._parse_document2_response(result, organisation_id)
