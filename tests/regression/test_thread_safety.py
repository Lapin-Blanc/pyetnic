"""Several threads may call the EPROM services at once (#64).

The calls go through the public functions, the real ``SoapClientManager`` and the real zeep
client; only zeep's transport is fake. It answers each call from the request it receives, and
can hold every call of a round until all the threads are inside it, so that the parsing of
the responses overlaps. Identifiers are fictitious.
"""

from __future__ import annotations

import contextvars
import threading
import time
from typing import Any, Callable, Dict, List

import pytest
import requests
from zeep.transports import Transport

from pyetnic import soap_client
from pyetnic.config import Config
from pyetnic.eprom import (
    FormationDocument3,
    OrganisationId,
    lire_document_3,
    permissive_errors,
    strict_errors,
)
from pyetnic.exceptions import EtnicDocumentNotAccessibleError, EtnicError, EtnicResponseError
from pyetnic.soap_client import SoapClientManager

THREADS = 8
ROUNDS = 3
PERMISSIVE_WARNING = "ignore:pyetnic's permissive error mode:DeprecationWarning"

# As ETNIC does, the answer echoes the request's requestId in its SOAP header.
_ANSWER = """<soap-env:Envelope xmlns:soap-env="http://schemas.xmlsoap.org/soap/envelope/">
<soap-env:Header><q:requestId xmlns:q="http://etnic.be/types/technical/requestId/v1">{request_id}</q:requestId>
</soap-env:Header><soap-env:Body>
<m:LireDocument3Reponse xmlns:m="http://services-web.etnic.be/eprom/formation/document3/messages/v1"
  xmlns:r="http://etnic.be/types/technical/ResponseStatus/v3"
  xmlns:d="http://enseignement.cfwb.be/types/formation/document3/v1"
  xmlns:o="http://enseignement.cfwb.be/types/organisation/v1">
{body}
</m:LireDocument3Reponse></soap-env:Body></soap-env:Envelope>"""

_DOCUMENT = """<r:success>true</r:success>
 <m:response><d:document3>
  <d:id><o:anneeScolaire>2025-2026</o:anneeScolaire><o:etabId>1234</o:etabId>
   <o:numAdmFormation>{num}</o:numAdmFormation><o:numOrganisation>1</o:numOrganisation></d:id>
  <d:activiteListe><d:activite>
   <d:coNumBranche>10</d:coNumBranche><d:coCategorie>A</d:coCategorie>
   <d:teNomBranche>Branche</d:teNomBranche><d:noAnneeEtude>1</d:noAnneeEtude>
   <d:nbPeriodesDoc8>24</d:nbPeriodesDoc8>
   <d:nbPeriodesPrevuesDoc2>{prevues}</d:nbPeriodesPrevuesDoc2>
   <d:nbPeriodesReellesDoc2>24</d:nbPeriodesReellesDoc2>
  </d:activite></d:activiteListe>
 </d:document3></m:response>"""

_REFUSAL = """<r:success>false</r:success>
 <r:messages><r:error><r:code>20103</r:code><r:description>Document non accessible</r:description></r:error></r:messages>"""


def _kind(num: int) -> str:
    """What the fake server answers for ``numAdmFormation`` ``num``.

    ``document``: a Document 3 that echoes ``num``; ``broken``: the same with a decimal in an
    ``xs:int`` (a conversion failure that names ``num``); ``refused``: error 20103.
    """
    return ("document", "broken", "refused")[num % 3]


def _org_id(num: int) -> OrganisationId:
    return OrganisationId(anneeScolaire="2025-2026", etabId=1234, numAdmFormation=num, numOrganisation=1)


class _Server:
    """The fake server's state, shared by the transports of every client built."""

    def __init__(self) -> None:
        self.barrier: threading.Barrier | None = None
        self.request_ids: Dict[int, str] = {}

    def answer(self, envelope: Any) -> bytes:
        num = int(envelope.xpath("//*[local-name()='numAdmFormation']")[0].text)
        request_id = envelope.xpath("//*[local-name()='requestId']")[0].text
        self.request_ids[num] = request_id
        if self.barrier is not None:
            self.barrier.wait(timeout=10)
        kind = _kind(num)
        if kind == "refused":
            body = _REFUSAL
        else:
            body = _DOCUMENT.format(num=num, prevues=f"{num}.5" if kind == "broken" else num)
        return _ANSWER.format(request_id=request_id, body=body).encode()


@pytest.fixture
def server(monkeypatch) -> _Server:
    """Every zeep client pyetnic builds gets a transport that asks this fake server."""
    state = _Server()

    class _FakeTransport(Transport):
        def post_xml(self, address, envelope, headers):
            response = requests.Response()
            response.status_code = 200
            response.headers["Content-Type"] = "text/xml; charset=utf-8"
            response._content = state.answer(envelope)
            return response

    monkeypatch.setattr(soap_client, "Transport", _FakeTransport)
    Config.USERNAME = "user"
    Config.PASSWORD = "secret"
    SoapClientManager.reset_cache()
    yield state
    SoapClientManager.reset_cache()


def _run_in_threads(target: Callable[[int], None], count: int) -> List[BaseException]:
    """Run ``target(index)`` in ``count`` threads; the exceptions they raised."""
    failures: List[BaseException] = []

    def guarded(index: int) -> None:
        try:
            target(index)
        except BaseException as error:  # reported by the test, in the main thread
            failures.append(error)

    threads = [threading.Thread(target=guarded, args=(index,)) for index in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert not any(thread.is_alive() for thread in threads), "a thread is still running"
    return failures


@pytest.mark.filterwarnings(PERMISSIVE_WARNING)
def test_each_call_keeps_its_response_its_error_mode_and_its_conversion_failures(server):
    """8 threads, 3 rounds: in every round each thread is inside the transport at once.

    Odd threads run in the permissive mode, even ones in the strict mode, and every round mixes
    documents, broken documents and refusals across threads.
    """
    SoapClientManager("DOCUMENT3")._initialize_client()
    server.barrier = threading.Barrier(THREADS)
    outcomes: Dict[int, Any] = {}

    def read(index: int) -> None:
        with permissive_errors() if index % 2 else strict_errors():
            for round_ in range(ROUNDS):
                num = 100 * (index + 1) + round_ + index
                try:
                    outcomes[num] = lire_document_3(_org_id(num))
                except EtnicError as error:
                    outcomes[num] = error

    assert _run_in_threads(read, THREADS) == []
    assert len(outcomes) == THREADS * ROUNDS
    assert {_kind(num) for num in outcomes} == {"document", "broken", "refused"}
    for num, outcome in outcomes.items():
        permissive = (num // 100 - 1) % 2 == 1
        kind = _kind(num)
        if kind == "document":
            assert isinstance(outcome, FormationDocument3)
            assert outcome.id.numAdmFormation == num
            assert outcome.activiteListe.activite[0].nbPeriodesPrevuesDoc2 == num
        elif kind == "broken":
            # Raised in both modes: a broken answer is not a refusal.
            assert isinstance(outcome, EtnicResponseError)
            assert outcome.values == [("nbPeriodesPrevuesDoc2", f"{num}.5")]
            assert outcome.request_id == server.request_ids[num]
        elif permissive:
            assert outcome is None
        else:
            assert isinstance(outcome, EtnicDocumentNotAccessibleError)
            assert outcome.code == "20103"
            assert outcome.request_id == server.request_ids[num]
    # The threads' modes did not leak into the caller's.
    assert Config.RAISE_ON_ERROR is True


@pytest.mark.filterwarnings(PERMISSIVE_WARNING)
def test_a_worker_run_in_a_copy_of_the_callers_context_keeps_its_error_mode(server):
    """The error mode follows the context: copy the caller's into each worker to pass it on."""
    refused = 104
    assert _kind(refused) == "refused"
    outcomes: List[Any] = []

    with permissive_errors():
        context = contextvars.copy_context()

    def read(_: int) -> None:
        outcomes.append(context.copy().run(lire_document_3, _org_id(refused)))

    assert _run_in_threads(read, 4) == []
    assert outcomes == [None] * 4


@pytest.fixture
def builds(monkeypatch) -> List[int]:
    """The zeep clients built, while building one takes 0.3 s longer than it does.

    The delay holds the first build open until every thread has looked for the client.
    """
    built: List[int] = []
    real_client = soap_client.Client

    def slow_client(*args: Any, **kwargs: Any) -> Any:
        built.append(threading.get_ident())
        time.sleep(0.3)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(soap_client, "Client", slow_client)
    return built


def test_concurrent_first_calls_build_one_client_also_after_reset_cache(server, builds):
    """8 threads make the first call of a service at once: one client is built, used by all."""
    start = threading.Barrier(THREADS)
    outcomes: Dict[int, Any] = {}

    def first_call(index: int) -> None:
        num = 3 * (index + 1)  # documents only
        start.wait(timeout=10)
        outcomes[num] = lire_document_3(_org_id(num))

    assert _run_in_threads(first_call, THREADS) == []
    assert len(builds) == 1
    assert {num: document.id.numAdmFormation for num, document in outcomes.items()} == {
        num: num for num in outcomes
    }
    first = SoapClientManager("DOCUMENT3")._initialize_client()

    SoapClientManager.reset_cache()
    outcomes.clear()
    assert _run_in_threads(first_call, THREADS) == []
    assert len(builds) == 2
    assert len(outcomes) == THREADS
    assert SoapClientManager("DOCUMENT3")._initialize_client() is not first


def test_reset_cache_waits_for_a_build_in_progress(server, monkeypatch):
    """A client still being built when reset_cache() is called does not survive the reset."""
    inside, release = threading.Event(), threading.Event()
    real_client = soap_client.Client

    def held_client(*args: Any, **kwargs: Any) -> Any:
        inside.set()
        release.wait(timeout=10)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(soap_client, "Client", held_client)
    builder = threading.Thread(target=SoapClientManager("DOCUMENT3")._initialize_client)
    builder.start()
    assert inside.wait(timeout=10)
    resetter = threading.Thread(target=SoapClientManager.reset_cache)
    resetter.start()
    resetter.join(timeout=0.2)
    still_waiting = resetter.is_alive()
    release.set()
    builder.join(timeout=30)
    resetter.join(timeout=30)
    assert still_waiting, "reset_cache() returned while a client was being built"
    assert SoapClientManager._client_cache == {}
