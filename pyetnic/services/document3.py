from ._helpers import _as_list, organisation_request_id, response_organisation_id, to_soap_dict
from ..exceptions import signal_business_error
from ..soap_client import SoapClientManager
from .models import (
    FormationDocument3, OrganisationId,
    Doc3ActiviteListe, Doc3ActiviteDetail, Doc3EnseignantList, Doc3EnseignantDetail,
    Doc3ActiviteListeSave, Doc3ActiviteDetailSave, Doc3EnseignantDetailSave, Doc3EnseignantListSave,
)
import logging
from pprint import pformat

logger = logging.getLogger(__name__)


class Document3Service:
    """Service pour gérer les opérations sur le document 3."""

    def __init__(self):
        self.client_manager = SoapClientManager("DOCUMENT3")

    # ------------------------------------------------------------------
    # Méthodes privées
    # ------------------------------------------------------------------

    def _parse_document3_response(
        self,
        result: dict,
        organisation_id: OrganisationId,
    ) -> FormationDocument3:
        """Parse la réponse SOAP et retourne un objet FormationDocument3."""
        if not (
            result
            and 'body' in result
            and result['body'].get('response')
            and 'document3' in result['body']['response']
        ):
            # signal_business_error fait remonter le vrai code ETNIC et sa description.
            signal_business_error(result, service=self.client_manager.service_name)

        doc_data = result['body']['response']['document3']
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug("document3 : %s", pformat(doc_data))

        activite_liste = None
        if doc_data.get('activiteListe'):
            activite_liste = Doc3ActiviteListe(
                activite=[
                    Doc3ActiviteDetail(
                        coNumBranche=a.get('coNumBranche'),
                        coCategorie=a.get('coCategorie'),
                        teNomBranche=a.get('teNomBranche'),
                        noAnneeEtude=a.get('noAnneeEtude'),
                        nbPeriodesDoc8=a.get('nbPeriodesDoc8'),
                        nbPeriodesPrevuesDoc2=a.get('nbPeriodesPrevuesDoc2'),
                        nbPeriodesReellesDoc2=a.get('nbPeriodesReellesDoc2'),
                        enseignantListe=Doc3EnseignantList(
                            enseignant=[
                                Doc3EnseignantDetail(
                                    coNumAttribution=e.get('coNumAttribution'),
                                    noMatEns=e.get('noMatEns'),
                                    teNomEns=e.get('teNomEns'),
                                    tePrenomEns=e.get('tePrenomEns'),
                                    teAbrEns=e.get('teAbrEns'),
                                    teEnseignant=e.get('teEnseignant'),
                                    coDispo=e.get('coDispo'),
                                    teStatut=e.get('teStatut'),
                                    nbPeriodesAttribuees=e.get('nbPeriodesAttribuees'),
                                    tsMaj=e.get('tsMaj'),
                                    teUserMaj=e.get('teUserMaj'),
                                )
                                for e in _as_list(a['enseignantListe'].get('enseignant'))
                            ]
                        ) if a.get('enseignantListe') else None,
                    )
                    for a in _as_list(doc_data['activiteListe'].get('activite'))
                ]
            )

        return FormationDocument3(
            id=response_organisation_id(doc_data.get('id'), organisation_id),
            activiteListe=activite_liste,
        )

    # ------------------------------------------------------------------
    # Opérations WSDL
    # ------------------------------------------------------------------

    def lire_document_3(self, organisation_id: OrganisationId) -> FormationDocument3:
        """Lit le Doc 3 (attributions des enseignants).

        Inaccessible tant que le « Doc A » (l'organisation) et le Doc 2 ne sont
        pas approuvés : erreur 20102, ``EtnicDocumentNotAccessibleError``.

        Un Doc 3 accessible mais jamais écrit se lit comme un squelette : une
        ligne par branche, ``coNumAttribution`` à 1, matricule et statut vides,
        0 période. ``statutDocumentAttributions`` reste absent jusqu'à la
        première écriture, puis vaut « Encodé école » (observé en production,
        2025-2026) : l'existence du document ne veut pas dire qu'il a été encodé.
        """
        logger.info("Lecture du document 3 pour l'organisation : %s", organisation_id)
        result = self.client_manager.call_service(
            "LireDocument3",
            id=organisation_request_id(organisation_id),
        )
        return self._parse_document3_response(result, organisation_id)

    def modifier_document_3(
        self,
        organisation_id: OrganisationId,
        activite_liste: Doc3ActiviteListeSave,
    ) -> FormationDocument3:
        """Écrit les attributions des enseignants du Doc 3.

        .. warning::
           Pour chaque branche présente dans ``activite_liste``, le serveur
           **remplace** la liste des enseignants de la branche par celle envoyée ;
           il n'y ajoute rien. N'envoyer que l'attribution à ajouter supprime les
           autres attributions de cette branche. Toujours envoyer la liste
           complète de chaque branche touchée (les branches omises ne sont pas
           modifiées), puis relire tout le document : un contrôle limité aux
           lignes envoyées ne peut pas voir ce qui a été supprimé.

        ``activite_liste`` est obligatoire selon le XSD. ``coNumAttribution`` est
        un compteur tenu par le serveur ; les numéros libérés ne sont pas
        réemployés. Il ne vise pas une attribution existante : des lignes envoyées
        sans lui sont acceptées et numérotées par le serveur, et une ligne
        renvoyée avec son numéro le garde (testé sur TQ le 2026-11-24). Pour
        ajouter des attributions, préférer :func:`ajouter_attributions_document_3`,
        qui envoie aussi les lignes actuelles de la branche. Une branche peut
        porter plusieurs lignes avec le même ``noMatEns`` (``teStatut`` ou
        ``coDispo`` différents, voire des triplets identiques) : le serveur les
        garde séparées, et une relecture ne peut donc pas rapprocher les lignes
        sur le seul matricule (observé en production, 2026-09).

        Le total des lignes sans ``coDispo`` est plafonné par les périodes
        réelles du Doc 2 (erreur 1574) ; une ligne qui porte un ``coDispo`` n'y
        compte pas (observé en production, 2026-09).
        """
        logger.info("Modification du document 3 pour l'organisation : %s", organisation_id)
        result = self.client_manager.call_service(
            "ModifierDocument3",
            id=organisation_request_id(organisation_id),
            activiteListe=to_soap_dict(activite_liste),
        )
        return self._parse_document3_response(result, organisation_id)

    def ajouter_attributions_document_3(
        self,
        organisation_id: OrganisationId,
        activite_liste: Doc3ActiviteListeSave,
    ) -> FormationDocument3:
        """Ajoute des attributions d'enseignants au Doc 3 sans supprimer les autres.

        :func:`modifier_document_3` remplace la liste des enseignants de chaque
        branche qu'elle envoie. Cette fonction d'écriture lit d'abord le
        document, puis envoie, pour chaque branche de ``activite_liste``, les
        attributions déjà présentes suivies de celles fournies ; les branches
        omises ne sont pas envoyées, donc pas touchées. La ligne de remplissage
        d'une branche jamais écrite (sans matricule, voir :func:`lire_document_3`)
        n'est pas renvoyée. Une branche se repère par ``coNumBranche`` et
        ``noAnneeEtude`` ; une branche absente du document lève ``ValueError``
        avant toute écriture.

        Pas atomique : deux appels simultanés sur la même organisation (deux
        threads) peuvent chacun lire avant que l'autre écrive, et un lot
        d'attributions est alors perdu. Sérialiser les appels par organisation.

        Rend ce que le serveur répond à l'écriture : le document entier.
        """
        document = self.lire_document_3(organisation_id)
        current = {
            (activite.coNumBranche, activite.noAnneeEtude): activite
            for activite in (document.activiteListe.activite if document.activiteListe else [])
        }
        merged = []
        for branche in activite_liste.activite:
            key = (branche.coNumBranche, branche.noAnneeEtude)
            if key not in current:
                raise ValueError(
                    f"Le Doc 3 de {organisation_id} n'a pas de branche coNumBranche={key[0]}, noAnneeEtude={key[1]!r}"
                )
            existing = current[key].enseignantListe.enseignant if current[key].enseignantListe else []
            kept = [
                Doc3EnseignantDetailSave(
                    coNumAttribution=e.coNumAttribution, noMatEns=e.noMatEns, coDispo=e.coDispo,
                    teStatut=e.teStatut, nbPeriodesAttribuees=e.nbPeriodesAttribuees,
                )
                for e in existing
                if e.noMatEns  # la ligne de remplissage d'une branche jamais écrite n'en a pas
            ]
            merged.append(Doc3ActiviteDetailSave(
                coNumBranche=branche.coNumBranche,
                noAnneeEtude=branche.noAnneeEtude,
                enseignantListe=Doc3EnseignantListSave(kept + list(branche.enseignantListe.enseignant)),
            ))
        return self.modifier_document_3(organisation_id, Doc3ActiviteListeSave(merged))
