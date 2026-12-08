"""``import pyetnic`` ne fait aucune entrée-sortie (H7, tranché pour 1.0).

L'audit (H7) avait constaté que l'import de pyetnic instanciait tous les services,
y compris les clients SEPS et leur certificat X509. Les singletons de service
existent toujours, mais un service ne retient que son nom jusqu'au premier appel :
l'import ne lit ni ``.env``, ni certificat, ni WSDL, et ne construit aucun client
zeep. Ce test le fige, dans un interpréteur neuf, puisque la session de test a déjà
importé pyetnic.
"""

from __future__ import annotations

import subprocess
import sys

_PROBE = """
import builtins, io
opened = []
_open = io.open
def spy(file, *args, **kwargs):
    opened.append(str(file))
    return _open(file, *args, **kwargs)
builtins.open = io.open = spy

import pyetnic, pyetnic.eprom, pyetnic.seps, pyetnic.services
from pyetnic.config import _ConfigMeta
from pyetnic.soap_client import SoapClientManager

assert not _ConfigMeta._dotenv_loaded, "the import read the .env"
assert not SoapClientManager._client_cache, "the import built a zeep client"
touched = [f for f in opened if f.lower().endswith((".env", ".pfx", ".p12", ".wsdl", ".xsd"))]
assert not touched, touched
print("clean")
"""


def test_import_reads_nothing_and_builds_no_client(tmp_path):
    done = subprocess.run(
        [sys.executable, "-c", _PROBE], cwd=tmp_path, capture_output=True, text=True, timeout=120,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "clean"
