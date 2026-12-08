"""Tests de régression des réponses SOAP à un seul élément (correctif Q8).

zeep rend un dict seul au lieu d'une liste quand un élément XML à
maxOccurs="unbounded" n'apparaît qu'une fois. Ces tests vérifient que les
parseurs traitent bien ce cas depuis le passage à _as_list().

Chacun de ces tests aurait ÉCHOUÉ avant ce passage : l'ancien code
parcourait les clés du dict au lieu de son unique élément.
"""

from datetime import date

from pyetnic.eprom import (
    OrganisationId,
    FormationDocument1,
    FormationDocument2,
    FormationDocument3,
    lire_document_1,
    lire_document_2,
    lire_document_3,
    lister_formations,
)


def _org_id() -> OrganisationId:
    return OrganisationId(
        anneeScolaire="2024-2025",
        etabId=1234,
        numAdmFormation=455,
        numOrganisation=1,
    )


def test_document1_single_population_line(mock_soap_call):
    """Un document avec exactement une ligne de population doit être lu correctement."""
    mock_soap_call.return_value = {
        'body': {
            'success': True,
            'response': {
                'document1': {
                    'populationListe': {
                        # zeep rend un DICT, pas une liste, pour un élément unique
                        'population': {
                            'coAnnEtude': 1,
                            'nbEleveA': 12,
                            'nbEleveEhr': 0, 'nbEleveFse': 0, 'nbElevePi': 0,
                            'nbEleveB': 0, 'nbEleveTot2a5': 12, 'nbEleveDem': 0,
                            'nbEleveMin': 0, 'nbEleveExm': 0, 'nbElevePl': 0,
                            'nbEleveTot6et8': 0, 'nbEleveTotFse': 0, 'nbEleveTotPi': 0,
                            'nbEleveTotHom': 5, 'nbEleveTotFem': 7,
                            'swAppPopD1': False, 'swAppD1': False,
                        }
                    }
                }
            }
        }
    }
    result = lire_document_1(_org_id())
    assert isinstance(result, FormationDocument1)
    assert len(result.populationListe.population) == 1
    assert result.populationListe.population[0].coAnnEtude == 1
    assert result.populationListe.population[0].nbEleveA == 12


def test_document2_single_activite_single_intervention_single_periode(mock_soap_call):
    """Une activité, une intervention extérieure, une période : toutes en dicts.

    Exerce d'un coup les trois endroits migrés de document2 : zeep rend
    chacune des collections activiteEnseignement, interventionExterieure et
    periode (imbriquée) comme un dict seul.
    """
    mock_soap_call.return_value = {
        'body': {
            'success': True,
            'response': {
                'document2': {
                    'activiteEnseignementDetail': {
                        'activiteEnseignementListe': {
                            # Activité unique en dict (pas en liste)
                            'activiteEnseignement': {
                                'coNumBranche': 10,
                                'coCategorie': 'A',
                                'teNomBranche': 'Mathématiques',
                                'coAnnEtude': '1',
                                'nbEleveC1': 15,
                                'nbPeriodeBranche': 30.0,
                                'nbPeriodePrevueAn1': 28.0,
                                'nbPeriodePrevueAn2': 0.0,
                                'nbPeriodeReelleAn1': 26.0,
                                'nbPeriodeReelleAn2': 0.0,
                                'coAdmReg': 328,
                                'coOrgReg': 1,
                                'coBraReg': 10,
                                'coEtuReg': '1',
                            }
                        },
                        'nbTotPeriodePrevueAn1': 28.0,
                        'nbTotPeriodePrevueAn2': 0.0,
                        'nbTotPeriodeReelleAn1': 26.0,
                        'nbTotPeriodeReelleAn2': 0.0,
                    },
                    'interventionExterieureListe': {
                        # Intervention unique en dict
                        'interventionExterieure': {
                            'coNumIex': 1,
                            'coCatCol': 'X',
                            'teTypeInterventionExt': 'FSE',
                            'coObjFse': 'OBJ1',
                            'teSousTypeInterventionExt': 'SOUS1',
                            'coRefPro': 'REF1',
                            'coCriCee': 'CEE1',
                            'periodeListe': {
                                # Période unique en dict
                                'periode': {
                                    'coCodePar': 'PAR1',
                                    'teLibPeriode': 'Période 1',
                                    'nbPerAn1': 10.0,
                                    'nbPerAn2': 0.0,
                                }
                            },
                        }
                    },
                    'swAppD2': True,
                }
            }
        }
    }
    result = lire_document_2(_org_id())
    assert isinstance(result, FormationDocument2)

    ae = result.activiteEnseignementDetail
    assert len(ae.activiteEnseignementListe.activiteEnseignement) == 1
    assert ae.activiteEnseignementListe.activiteEnseignement[0].coNumBranche == 10

    ie_list = result.interventionExterieureListe
    assert len(ie_list.interventionExterieure) == 1
    intervention = ie_list.interventionExterieure[0]
    assert intervention.coNumIex == 1
    assert len(intervention.periodeListe.periode) == 1
    assert intervention.periodeListe.periode[0].coCodePar == 'PAR1'


def test_document3_single_activite_single_enseignant(mock_soap_call):
    """Un document avec une activité qui contient un enseignant."""
    mock_soap_call.return_value = {
        'body': {
            'success': True,
            'response': {
                'document3': {
                    'activiteListe': {
                        # Activité unique en dict (pas en liste)
                        'activite': {
                            'coNumBranche': 1,
                            'coCategorie': 'A',
                            'teNomBranche': 'Mathématiques',
                            'noAnneeEtude': '1',
                            'nbPeriodesDoc8': 40.0,
                            'nbPeriodesPrevuesDoc2': 40.0,
                            'nbPeriodesReellesDoc2': 38.0,
                            'enseignantListe': {
                                # Enseignant unique en dict
                                'enseignant': {
                                    'coNumAttribution': 1,
                                    'noMatEns': '12345678901',
                                    'teNomEns': 'DUPONT',
                                    'tePrenomEns': 'Jean',
                                    'nbPeriodesAttribuees': 40.0,
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    result = lire_document_3(_org_id())
    assert isinstance(result, FormationDocument3)
    assert len(result.activiteListe.activite) == 1
    activite = result.activiteListe.activite[0]
    assert activite.coNumBranche == 1
    assert len(activite.enseignantListe.enseignant) == 1
    assert activite.enseignantListe.enseignant[0].teNomEns == 'DUPONT'


def test_lister_formations_single_formation_single_org(mock_soap_call):
    """Une réponse avec une formation qui contient une organisation."""
    mock_soap_call.return_value = {
        'body': {
            'success': True,
            'response': {
                # Formation unique en dict
                'formation': {
                    'numAdmFormation': 455,
                    'libelleFormation': 'Informatique',
                    'codeFormation': 'INF',
                    # Organisation unique en dict
                    'organisation': {
                        'numOrganisation': 1,
                        'implId': 5678,
                        'dateDebutOrganisation': date(2024, 9, 2),
                        'dateFinOrganisation': date(2025, 6, 27),
                        'statutDocumentOrganisation': None,
                        'statutDocumentPopulationPeriodes': None,
                        'statutDocumentDroitsInscription': None,
                        'statutDocumentAttributions': None,
                    }
                }
            }
        }
    }
    result = lister_formations(annee_scolaire="2024-2025")
    assert result.success
    assert len(result.formations) == 1
    assert result.formations[0].numAdmFormation == 455
    assert len(result.formations[0].organisations) == 1
    assert result.formations[0].organisations[0].id.numOrganisation == 1
