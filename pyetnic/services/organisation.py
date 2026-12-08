from datetime import date
from pprint import pformat
from typing import Optional
from ._helpers import organisation_request_id, response_organisation_id, _strip_none_recursive
from .models import Organisation, OrganisationId, StatutDocument
from ..exceptions import signal_business_error
from ..soap_client import SoapClientManager
import logging

# Configuration du logging
logger = logging.getLogger(__name__)


class OrganisationService:
    """Service pour gérer les organisations de formation."""

    def __init__(self):
        """Initialise le service d'organisation."""
        self.client_manager = SoapClientManager("ORGANISATION")

    # ------------------------------------------------------------------
    # Méthodes privées
    # ------------------------------------------------------------------

    def _parse_organisation_response(
        self,
        result: dict,
        organisation_id: Optional[OrganisationId] = None,
    ) -> Organisation:
        """Parse la réponse SOAP et retourne un objet Organisation.

        L'id est celui de la réponse, ``implId`` compris (#51) ; ``organisation_id``,
        l'id de l'appelant, complète ce qui y manquerait. Sans lui (CreerOrganisation,
        dont le numOrganisation est attribué par le serveur), l'id de la réponse est requis.
        """
        if (
            result
            and 'body' in result
            and result['body'].get('response')
            and 'organisation' in result['body']['response']
        ):
            org_data = result['body']['response']['organisation']
            if logger.isEnabledFor(logging.DEBUG):
                logger.debug("Organisation : %s", pformat(org_data))

            if organisation_id is None:
                id_data = org_data.get('id', {})
                organisation_id = OrganisationId(
                    anneeScolaire=id_data['anneeScolaire'],
                    etabId=id_data['etabId'],
                    numAdmFormation=id_data['numAdmFormation'],
                    numOrganisation=id_data['numOrganisation'],
                    implId=id_data.get('implId'),
                )
            else:
                organisation_id = response_organisation_id(org_data.get('id'), organisation_id)

            return Organisation(
                id=organisation_id,
                dateDebutOrganisation=org_data['dateDebutOrganisation'],
                dateFinOrganisation=org_data['dateFinOrganisation'],
                nombreSemaineFormation=org_data.get('nombreSemaineFormation'),
                statutDocumentOrganisation=StatutDocument(**org_data['statut']) if org_data.get('statut') else None,
                organisationPeriodesSupplOuEPT=org_data.get('organisationPeriodesSupplOuEPT'),
                valorisationAcquis=org_data.get('valorisationAcquis'),
                enPrison=org_data.get('enPrison'),
                eLearning=org_data.get('eLearning'),
                reorientation7TP=org_data.get('reorientation7TP'),
                activiteFormation=org_data.get('activiteFormation'),
                conseillerPrevention=org_data.get('conseillerPrevention'),
                partiellementDistance=org_data.get('partiellementDistance'),
                enseignementHybride=org_data.get('enseignementHybride'),
                numOrganisation2AnneesScolaires=org_data.get('numOrganisation2AnneesScolaires'),
                typeInterventionExterieure=org_data.get('typeInterventionExterieure'),
                interventionExterieure50p=org_data.get('interventionExterieure50p'),
                BESAeSI=org_data.get('BESAeSI'),
            )

        # Pas de message explicite : signal_business_error fait remonter le vrai
        # code ETNIC et sa description tirés de `result`, au lieu de les masquer.
        signal_business_error(result, service=self.client_manager.service_name)

    # ------------------------------------------------------------------
    # Opérations WSDL
    # ------------------------------------------------------------------

    def lire_organisation(self, organisation_id: OrganisationId) -> Organisation:
        """Lit une organisation existante.

        Le serveur ne rend ici que le statut propre de l'organisation : les champs
        ``statutDocumentPopulationPeriodes``, ``statutDocumentDroitsInscription``
        et ``statutDocumentAttributions`` valent toujours ``None``. Les statuts des
        documents se lisent avec :func:`lister_formations`.
        """
        logger.info("Lecture de l'organisation %s", organisation_id)
        result = self.client_manager.call_service(
            "LireOrganisation",
            id=organisation_request_id(organisation_id),
        )
        return self._parse_organisation_response(result, organisation_id)

    def creer_organisation(
        self,
        annee_scolaire: str,
        etab_id: int,
        impl_id: int,
        num_adm_formation: int,
        date_debut: date,
        date_fin: date,
        organisationPeriodesSupplOuEPT: Optional[bool] = None,
        valorisationAcquis: Optional[bool] = None,
        enPrison: Optional[bool] = None,
        reorientation7TP: Optional[bool] = None,
        activiteFormation: Optional[bool] = None,
        conseillerPrevention: Optional[bool] = None,
        enseignementHybride: Optional[bool] = None,
        numOrganisation2AnneesScolaires: Optional[int] = None,
        typeInterventionExterieure: Optional[str] = None,
        interventionExterieure50p: Optional[bool] = None,
        BESAeSI: Optional[bool] = None,
    ) -> Organisation:
        """Déclare une nouvelle organisation d'une formation.

        ``BESAeSI`` (Organisation v8) marque une UE donnée uniquement pour le BES
        « assistant en soins infirmiers », à partir de l'année scolaire 2026-2027.

        Le serveur attribue ``numOrganisation`` dans l'ordre des déclarations et le
        rend ; il ne peut pas être choisi. Deux déclarations menées en parallèle ne
        peuvent donc pas savoir quel numéro chacune recevra. Relire l'organisation
        après sa création plutôt que se fier à la seule réponse. Le numéro attribué
        est le plus grand ``numOrganisation`` existant + 1 : un trou laissé par une
        suppression n'est pas comblé (testé sur TQ le 2026-11-10).

        ``numOrganisation2AnneesScolaires`` prend le ``numOrganisation`` de l'année
        précédente pour une UE à cheval sur deux années scolaires : le second
        enregistrement porte les mêmes dates complètes et reçoit un nouveau numéro.
        L'erreur 20030 borne la date de début à partir de la date de déclaration
        (début à déclaration + 3 mois 4 jours accepté, + 4 mois 22 jours refusé, un
        début passé accepté ; observé en production le 2026-06-11).
        """
        logger.info("Création d'une organisation pour la formation %s", num_adm_formation)
        request_data = {
            'id': {
                'anneeScolaire': annee_scolaire,
                'etabId': etab_id,
                'implId': impl_id,
                'numAdmFormation': num_adm_formation,
            },
            'dateDebutOrganisation': date_debut,
            'dateFinOrganisation': date_fin,
            'organisationPeriodesSupplOuEPT': organisationPeriodesSupplOuEPT,
            'valorisationAcquis': valorisationAcquis,
            'enPrison': enPrison,
            'reorientation7TP': reorientation7TP,
            'activiteFormation': activiteFormation,
            'conseillerPrevention': conseillerPrevention,
            'enseignementHybride': enseignementHybride,
            'numOrganisation2AnneesScolaires': numOrganisation2AnneesScolaires,
            'typeInterventionExterieure': typeInterventionExterieure,
            'interventionExterieure50p': interventionExterieure50p,
            'BESAeSI': BESAeSI,
        }
        # Retirer les champs facultatifs à None : sinon zeep émettrait des éléments
        # XML vides qu'ETNIC lit comme « effacer cette valeur » (défaut D2).
        result = self.client_manager.call_service(
            "CreerOrganisation", **_strip_none_recursive(request_data)
        )
        # L'id complet (avec numOrganisation) est dans la réponse
        return self._parse_organisation_response(result)

    def modifier_organisation(self, organisation: Organisation) -> Organisation:
        """Modifie une organisation existante : le serveur la remplace en entier.

        Les champs laissés à ``None`` ne sont pas envoyés, et le serveur les remet
        alors à leur valeur par défaut (``False`` pour un indicateur) au lieu de
        garder la valeur enregistrée (testé sur TQ le 2026-11-24). Envoyer
        l'organisation telle que lue par :func:`lire_organisation`, modifications
        appliquées, par exemple avec
        ``dataclasses.replace(lire_organisation(org_id), BESAeSI=True)``.

        ``eLearning`` et ``partiellementDistance`` sont en lecture seule : le type
        de la requête n'a pas ces éléments.
        """
        logger.info("Modification de l'organisation %s", organisation.id)
        request_data = {
            'id': organisation_request_id(organisation.id),
            'dateDebutOrganisation': organisation.dateDebutOrganisation,
            'dateFinOrganisation': organisation.dateFinOrganisation,
            'organisationPeriodesSupplOuEPT': organisation.organisationPeriodesSupplOuEPT,
            'valorisationAcquis': organisation.valorisationAcquis,
            'enPrison': organisation.enPrison,
            'reorientation7TP': organisation.reorientation7TP,
            'activiteFormation': organisation.activiteFormation,
            'conseillerPrevention': organisation.conseillerPrevention,
            'enseignementHybride': organisation.enseignementHybride,
            'numOrganisation2AnneesScolaires': organisation.numOrganisation2AnneesScolaires,
            'typeInterventionExterieure': organisation.typeInterventionExterieure,
            'interventionExterieure50p': organisation.interventionExterieure50p,
            'BESAeSI': organisation.BESAeSI,
        }
        # Retirer les champs facultatifs à None (D2) : ETNIC lirait un élément XML
        # vide comme « effacer », ce qui corromprait une modification partielle.
        result = self.client_manager.call_service(
            "ModifierOrganisation", **_strip_none_recursive(request_data)
        )
        return self._parse_organisation_response(result, organisation.id)

    def supprimer_organisation(self, organisation_id: OrganisationId) -> bool:
        """Supprime une organisation.

        Rend ``True`` une fois la suppression faite. Un refus lève
        l'``EtnicBusinessError`` typée de son code (``EtnicNotFoundError`` pour
        00009).

        Observé en production (2026-09-30, six suppressions) : une organisation
        « Encodé école » sans documents est supprimée sans laisser de statut ni de
        trace ; elle disparaît de :func:`lister_formations` et les autres
        organisations de l'année restent inchangées. Les organisations approuvées
        ou dotées de documents n'ont pas été essayées.

        La création suivante reçoit le plus grand ``numOrganisation`` existant
        + 1 : un numéro supprimé au milieu de la série n'est pas redonné, alors
        que le dernier numéro, une fois supprimé, l'est (testé sur TQ le
        2026-11-10).
        """
        logger.info("Suppression de l'organisation %s", organisation_id)
        result = self.client_manager.call_service(
            "SupprimerOrganisation",
            id=organisation_request_id(organisation_id),
        )
        if not (result and result.get('body', {}).get('success', False)):
            signal_business_error(result, service=self.client_manager.service_name)
        return True
