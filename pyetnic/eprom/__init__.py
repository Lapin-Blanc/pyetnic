"""Public namespace of the EPROM services (adult education: formations, organisations, documents).

Every function here may be called from several threads at once: each call keeps its own
request, answer and conversion failures, and each thread its own error mode (see
:mod:`pyetnic.error_mode`). Configure :class:`~pyetnic.config.Config` before starting the
threads, and do not write the same organisation from two threads at once. Details in
``docs/ARCHITECTURE.md``, "Concurrent calls".
"""

from typing import Any

# Exceptions — hiérarchie typée (voir pyetnic.exceptions)
from ..exceptions import (
    EtnicError,
    EtnicTransportError,
    EtnicResponseError,
    EtnicBusinessError,
    EtnicDocumentNotAccessibleError,
    EtnicNotFoundError,
    EtnicValidationError,
    EtnicAlreadyApprovedError,
    EtnicConcurrencyError,
)
from ..error_mode import permissive_errors, strict_errors
from .._deprecated import deprecated_name

# Fonctions de service — singletons gérés dans services/
from ..services import (
    lister_formations,
    lister_formations_organisables,
    lire_organisation,
    creer_organisation,
    modifier_organisation,
    supprimer_organisation,
    lire_document_1,
    modifier_document_1,
    approuver_document_1,
    lire_document_1d,
    modifier_document_1d,
    approuver_document_1d,
    lire_document_2,
    modifier_document_2,
    lire_document_3,
    modifier_document_3,
    ajouter_attributions_document_3,
)

# Nomenclatures — typed Enums (H9)
from ..nomenclatures import (
    TypeInterventionExterieure,
    CodeAdmission,
    CodeSanction,
    MotifAbandon,
    DureeInoccupation,
    SituationMenage,
)

# Modèles — types communs
from ..services.models import (
    StatutDocument,
    OrganisationId,
    OrganisationApercu,
    Organisation,
    Formation,
    FormationsListeResult,
)

# Modèles — Document 1
from ..services.models import (
    Doc1PopulationLine,
    Doc1PopulationList,
    Doc1PopulationLineSave,
    Doc1PopulationListSave,
    FormationDocument1,
)

# Modèles - Document 1D (droits d'inscription)
from ..services.models import (
    Doc1DDroitInscriptionLine,
    Doc1DDroitInscriptionList,
    Doc1DDroitInscriptionLineSave,
    Doc1DDroitInscriptionListSave,
    Doc1DDroitInscriptionLineAppr,
    Doc1DDroitInscriptionListAppr,
    FormationDocument1D,
)

# Modèles — Document 2
from ..services.models import (
    Doc2ActiviteEnseignementLine,
    Doc2ActiviteEnseignementList,
    Doc2ActiviteEnseignementDetail,
    Doc2PeriodeExtLine,
    Doc2PeriodeExtList,
    Doc2InterventionExtLine,
    Doc2InterventionExtList,
    Doc2ActiviteEnseignementLineSave,
    Doc2ActiviteEnseignementListSave,
    Doc2PeriodeExtLineSave,
    Doc2PeriodeExtListSave,
    Doc2InterventionExtLineSave,
    Doc2InterventionExtListSave,
    FormationDocument2,
)

# Modèles — Document 3
from ..services.models import (
    Doc3EnseignantDetail,
    Doc3EnseignantList,
    Doc3ActiviteDetail,
    Doc3ActiviteListe,
    Doc3EnseignantDetailSave,
    Doc3EnseignantListSave,
    Doc3ActiviteDetailSave,
    Doc3ActiviteListeSave,
    FormationDocument3,
)

__all__ = [
    # Exceptions
    "EtnicError",
    "EtnicTransportError",
    "EtnicResponseError",
    "EtnicBusinessError",
    "EtnicDocumentNotAccessibleError",
    "EtnicNotFoundError",
    "EtnicValidationError",
    "EtnicAlreadyApprovedError",
    "EtnicConcurrencyError",
    "strict_errors",
    "permissive_errors",
    # Fonctions
    "lister_formations",
    "lister_formations_organisables",
    "lire_organisation",
    "creer_organisation",
    "modifier_organisation",
    "supprimer_organisation",
    "lire_document_1",
    "modifier_document_1",
    "approuver_document_1",
    "lire_document_1d",
    "modifier_document_1d",
    "approuver_document_1d",
    "lire_document_2",
    "modifier_document_2",
    "lire_document_3",
    "modifier_document_3",
    "ajouter_attributions_document_3",
    # Nomenclatures
    "TypeInterventionExterieure",
    "CodeAdmission",
    "CodeSanction",
    "MotifAbandon",
    "DureeInoccupation",
    "SituationMenage",
    # Modèles communs
    "StatutDocument",
    "OrganisationId",
    "OrganisationApercu",
    "Organisation",
    "Formation",
    "FormationsListeResult",
    # Document 1
    "Doc1PopulationLine",
    "Doc1PopulationList",
    "Doc1PopulationLineSave",
    "Doc1PopulationListSave",
    "FormationDocument1",
    # Document 1D
    "Doc1DDroitInscriptionLine",
    "Doc1DDroitInscriptionList",
    "Doc1DDroitInscriptionLineSave",
    "Doc1DDroitInscriptionListSave",
    "Doc1DDroitInscriptionLineAppr",
    "Doc1DDroitInscriptionListAppr",
    "FormationDocument1D",
    # Document 2
    "Doc2ActiviteEnseignementLine",
    "Doc2ActiviteEnseignementList",
    "Doc2ActiviteEnseignementDetail",
    "Doc2PeriodeExtLine",
    "Doc2PeriodeExtList",
    "Doc2InterventionExtLine",
    "Doc2InterventionExtList",
    "Doc2ActiviteEnseignementLineSave",
    "Doc2ActiviteEnseignementListSave",
    "Doc2PeriodeExtLineSave",
    "Doc2PeriodeExtListSave",
    "Doc2InterventionExtLineSave",
    "Doc2InterventionExtListSave",
    "FormationDocument2",
    # Document 3
    "Doc3EnseignantDetail",
    "Doc3EnseignantList",
    "Doc3ActiviteDetail",
    "Doc3ActiviteListe",
    "Doc3EnseignantDetailSave",
    "Doc3EnseignantListSave",
    "Doc3ActiviteDetailSave",
    "Doc3ActiviteListeSave",
    "FormationDocument3",
]


def __getattr__(name: str) -> Any:
    """The deprecated names, served with a ``DeprecationWarning`` until 1.0."""
    if name in ("SoapError", "TYPES_INTERVENTION_EXTERIEURE",):
        return deprecated_name(name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
