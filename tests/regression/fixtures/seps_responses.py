"""Dicts canoniques de réponses SOAP pour les tests de régression SEPS."""

CANONICAL_ETUDIANT_DICT: dict = {
    "cfNum": "1234567-89",
    "rnDetails": {
        "niss": "85010112345",
        "nom": "Dupont",
        "prenom": "Jean",
        "autrePrenom": ["Marc"],
        "sexe": "M",
        "naissance": {
            "date": "1985-01-01",
            "codePays": "BE",
            "localite": {"code": "1000", "description": "Bruxelles"},
        },
        "deces": None,
        "adresse": {
            "rue": "Rue de la Loi",
            "codePostal": "1040",
            "codePays": "BE",
            "numero": "16",
            "boite": None,
            "extension": None,
            "localite": {"code": "1040", "description": "Etterbeek"},
            "localiteExtension": None,
        },
        "codeNationalite": "BE",
    },
    "cfwbDetails": None,
}

CANONICAL_LIRE_ETUDIANT_RESPONSE: dict = {
    "body": {
        "success": True,
        "response": {"etudiant": CANONICAL_ETUDIANT_DICT},
    },
}

LIRE_ETUDIANT_NONE_RESPONSE: dict = {
    "body": {
        "success": True,
        "response": None,
    },
}

CANONICAL_RECHERCHER_ETUDIANTS_RESPONSE: dict = {
    "body": {
        "success": True,
        "response": {"etudiant": [CANONICAL_ETUDIANT_DICT]},
    },
}

CANONICAL_RECHERCHER_ETUDIANTS_SINGLE_RESPONSE: dict = {
    # zeep peut rendre un dict seul au lieu d'une liste quand il n'y a qu'une correspondance
    "body": {
        "success": True,
        "response": {"etudiant": CANONICAL_ETUDIANT_DICT},
    },
}

EMPTY_RECHERCHER_ETUDIANTS_RESPONSE: dict = {
    "body": {
        "success": True,
        "response": None,
    },
}

NISS_MUTATION_ERROR_RESPONSE: dict = {
    "body": {
        "success": False,
        "messages": {
            "error": [
                {
                    "code": "30401",
                    "description": "Le NISS fourni a été remplacé par 99887766554",
                },
            ],
        },
    },
}

TROP_DE_RESULTATS_ERROR_RESPONSE: dict = {
    "body": {
        "success": False,
        "messages": {
            "error": [
                {"code": "30501", "description": "Trop de résultats"},
            ],
        },
    },
}

SEPS_AUTH_ERROR_RESPONSE: dict = {
    "body": {
        "success": False,
        "messages": {
            "error": [
                {"code": "30550", "description": "Certificat invalide"},
            ],
        },
    },
}

GENERIC_SEPS_ERROR_RESPONSE: dict = {
    "body": {
        "success": False,
        "messages": {
            "error": [
                {"code": "30999", "description": "Erreur SEPS générique"},
            ],
        },
    },
}

# success=False avec un code NOT_FOUND (30115) : le contrat « non trouvé » doit
# donner None ou [], et ne doit PAS lever, même si ETNIC le range parmi les erreurs.
NOT_FOUND_SEPS_RESPONSE: dict = {
    "body": {
        "success": False,
        "messages": {
            "error": [
                {"code": "30115", "description": "Aucun étudiant trouvé"},
            ],
        },
    },
}

# zeep rend une simple str (pas une liste à un élément) quand un élément répété de
# type simple (autrePrenom) n'apparaît qu'une fois.
ETUDIANT_SINGLE_AUTRE_PRENOM_DICT: dict = {
    "cfNum": "1234567-89",
    "rnDetails": {
        "niss": "85010112345",
        "nom": "Dupont",
        "prenom": "Jean",
        "autrePrenom": "Karim",
        "sexe": "M",
        "naissance": None,
        "deces": None,
        "adresse": None,
        "codeNationalite": "BE",
    },
    "cfwbDetails": None,
}

LIRE_ETUDIANT_SINGLE_AUTRE_PRENOM_RESPONSE: dict = {
    "body": {
        "success": True,
        "response": {"etudiant": ETUDIANT_SINGLE_AUTRE_PRENOM_DICT},
    },
}
