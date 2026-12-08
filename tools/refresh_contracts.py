"""Veille et mise à jour des contrats ETNIC embarqués dans pyetnic.

Trois sources sont comparées au dépôt, pour chaque service de
``Config.SERVICES`` :

1. **Le service en ligne.** Son WSDL est lu sur la passerelle ETNIC. Quand il
   importe ses schémas par URL absolue (SEPS, Formation Organisation), la
   passerelle les sert aussi et tout le contrat est comparé. Quand il les
   importe par chemin relatif (Formations Liste, Documents 1, 2 et 3), la
   passerelle les refuse (« Policy Falsified ») : seul le WSDL est comparé en
   ligne, et les schémas viennent de l'archive du catalogue.
2. **Le catalogue SOA** (extra.etnic.be, « Tableau services web ») : la version
   et les points d'accès qu'il annonce, son archive du contrat, et les manuels
   d'utilisation avec leur révision. Chaque fichier de manuel que le catalogue
   publie pour un service doit être nommé par la spec de ce service, pour
   qu'une nouvelle révision soit remarquée. Un service du catalogue qui relève
   d'un produit surveillé et que pyetnic n'embarque pas est signalé aussi.
3. **La version majeure suivante** de chaque service (``/v8`` quand ``/v7`` est
   embarquée) : la passerelle répond 404 pour une version qui n'existe pas.

Les documents sont comparés sous forme canonique (C14N 2.0, sans commentaires
ni blancs autour du texte, ``schemaLocation`` réduit au nom de fichier, adresse
du point d'accès ignorée) : une différence de mise en forme entre la passerelle,
le catalogue et le dépôt n'est pas un écart.

Sans ``--check``, les contrats embarqués sont réécrits depuis le service en
ligne (et depuis l'archive du catalogue pour les schémas que la passerelle ne
sert pas). Un dossier de service qui n'existe pas encore est d'abord créé depuis
l'archive du catalogue, qui donne les noms de fichiers, puis mis à jour depuis
le service en ligne. Les versions, les points d'accès et les manuels sont
seulement signalés : ils appellent un changement de code ou de spec, pas une
mise à jour de fichier.

Utilisation :
    python tools/refresh_contracts.py --check               # rapport, sortie 1 si écart
    python tools/refresh_contracts.py --check --report drift.md
    python tools/refresh_contracts.py                       # met à jour les contrats
    python tools/refresh_contracts.py --env tq --check      # TQ (en retard sur la production)
    python tools/refresh_contracts.py --service ORGANISATION
    python tools/refresh_contracts.py --check --no-catalogue  # passerelle seule

Le catalogue ferme la connexion des hôtes cloud comme les runners de GitHub
Actions, alors que la passerelle leur répond : le workflow hebdomadaire tourne
donc avec ``--no-catalogue`` (contrats en ligne et versions suivantes), et la
partie catalogue se lance depuis un poste de travail.

Codes de sortie : 0 rien ne diffère, 1 écart, 2 une source n'a pas pu être lue.
"""

from __future__ import annotations

import argparse
import html
import io
import posixpath
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
RESOURCES = ROOT / "pyetnic" / "resources"
SPECS = ROOT / "specs"

HOSTS = {"prod": "ws.etnic.be", "tq": "ws-tq.etnic.be"}
CONFIG_ENV = {"prod": "prod", "tq": "dev"}
CATALOGUE_ROOT = "https://extra.etnic.be"
CATALOGUE = CATALOGUE_ROOT + "/catalogue-de-services/solutions-applicatives/tableau-services-web"
WATCHED_PRODUCTS = ("EPROM", "SEPS")
USER_AGENT = "pyetnic-contract-watch (+https://github.com/Lapin-Blanc/pyetnic)"
TIMEOUT = 60


@dataclass(frozen=True)
class Watched:
    """Un service de ``Config.SERVICES``, et où le catalogue et les specs le décrivent."""

    key: str
    product: str
    catalogue_name: str
    specs: tuple[str, ...]


# Les listes de codes des pays et des communes, que le catalogue range avec les
# services étudiants de SEPS, sont décrites par la spec des référentiels.
REFERENTIELS = "15_referentiels_seps.md"

WATCHED = [
    Watched("LISTE_FORMATIONS", "EPROM", "Formations Liste", ("01_formations_liste_v2.md",)),
    Watched("ORGANISATION", "EPROM", "Formation Organisation", ("02_formation_organisation_v8.md",)),
    Watched("DOCUMENT1", "EPROM", "Formation Population", ("03_formation_population_v1.md",)),
    Watched("DOCUMENT1D", "EPROM", "Formation Droits Inscription", ("06_formation_droits_inscription_v1.md",)),
    Watched("DOCUMENT2", "EPROM", "Formation Périodes", ("04_formation_periodes_v1.md",)),
    Watched("DOCUMENT3", "EPROM", "Document 3", ("05_document3_v1.md",)),
    Watched("SEPS_RECHERCHE_ETUDIANTS", "SEPS", "Recherche Étudiants", ("09_seps_recherche_etudiants_v1.md", REFERENTIELS)),
    Watched("SEPS_ENREGISTRER_ETUDIANT", "SEPS", "Enregistrer Étudiant", ("10_seps_enregistrer_etudiant_v1.md", REFERENTIELS)),
    Watched("SEPS_ENREGISTRER_INSCRIPTION", "SEPS", "Enregistrer Inscription", ("11_seps_enregistrer_inscription_v1.md",)),
    Watched("SEPS_RECHERCHE_INSCRIPTIONS", "SEPS", "Recherche Inscriptions", ("12_seps_recherche_inscriptions_v1.md",)),
    Watched("SEPS_NOTIFICATIONS", "SEPS", "Notifications", ("13_seps_notifications_v1.md",)),
]


# ---------------------------------------------------------------------------
# Réseau
# ---------------------------------------------------------------------------


class SourceError(Exception):
    """Une source (passerelle, catalogue) n'a pas pu être lue."""


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise SourceError(f"HTTP {exc.code} pour {url}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SourceError(f"{exc} pour {url}") from exc


def status(url: str) -> int:
    """Statut HTTP d'un GET, sans lever d'exception sur 4xx/5xx."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SourceError(f"{exc} pour {url}") from exc


# ---------------------------------------------------------------------------
# Documents XML
# ---------------------------------------------------------------------------

SCHEMA_LOCATION = re.compile(rb'schemaLocation="([^"]+)"')


def target_namespace(data: bytes) -> str:
    namespace = ET.fromstring(data).get("targetNamespace")
    if not namespace:
        raise SourceError("document sans targetNamespace")
    return namespace


def imports(data: bytes) -> list[str]:
    return [html.unescape(m.decode()) for m in SCHEMA_LOCATION.findall(data)]


def is_absolute(location: str) -> bool:
    return urllib.parse.urlparse(location).scheme in ("http", "https")


XSD = "{http://www.w3.org/2001/XMLSchema}"
WSDL = "{http://schemas.xmlsoap.org/wsdl/}"
NOT_CONTRACT = {XSD + "annotation", WSDL + "documentation"}
# Enfants dont l'ordre n'a pas de sens : déclarations de premier niveau d'un WSDL
# ou d'un schéma, et opérations d'un port type ou d'un binding.
UNORDERED = {WSDL + "definitions", XSD + "schema", WSDL + "types", WSDL + "portType", WSDL + "binding"}


def file_name(location: str) -> str:
    """Dernier segment d'un chemin ou d'une URL ; le catalogue écrit parfois des séparateurs Windows."""
    return posixpath.basename(html.unescape(location).replace("\\", "/"))


def canonical(data: bytes) -> str:
    """Forme canonique d'un WSDL ou d'un XSD, aveugle à ce qui ne change pas le contrat.

    Sont ignorés : la mise en forme, les commentaires, les annotations, l'ordre
    des déclarations de premier niveau et des opérations, le chemin de chaque
    import (réduit à son nom de fichier) et l'adresse du point d'accès.
    """
    root = ET.fromstring(data)

    def serialised(element: ET.Element) -> str:
        return ET.canonicalize(ET.tostring(element, encoding="unicode"), strip_text=True)

    def clean(element: ET.Element) -> None:
        if element.text is not None and not element.text.strip():
            element.text = None
        for child in list(element):
            if child.tag in NOT_CONTRACT:
                element.remove(child)
                continue
            if child.tail is not None and not child.tail.strip():
                child.tail = None
            clean(child)
        if element.get("schemaLocation"):
            element.set("schemaLocation", file_name(element.get("schemaLocation")))
        if element.tag.endswith("}address") and "location" in element.attrib:
            del element.attrib["location"]
        if element.tag in UNORDERED:
            element[:] = sorted(element, key=serialised)

    clean(root)
    return serialised(root)


def element_names(data: bytes) -> set[str]:
    return {
        f"{el.tag.split('}')[-1]}:{el.get('name') or el.get('value')}"
        for el in ET.fromstring(data).iter()
        if el.get("name") or el.get("value")
    }


def describe_change(old: bytes, new: bytes) -> str:
    added = sorted(element_names(new) - element_names(old))
    removed = sorted(element_names(old) - element_names(new))
    parts = []
    if added:
        parts.append("ajout : " + ", ".join(added))
    if removed:
        parts.append("retrait : " + ", ".join(removed))
    return " ; ".join(parts) or "mêmes noms, autre contenu"


def normalise(data: bytes) -> bytes:
    data = data.replace(b"\r\n", b"\n")
    return data if data.endswith(b"\n") else data + b"\n"


@dataclass
class LiveDocument:
    url: str
    namespace: str
    data: bytes


def crawl(wsdl_url: str) -> dict[str, LiveDocument]:
    """Le WSDL en ligne et chaque schéma qu'il importe par URL absolue, indexés par URL."""
    documents: dict[str, LiveDocument] = {}
    queue = [wsdl_url]
    while queue:
        url = queue.pop(0)
        if url in documents:
            continue
        data = fetch(url)
        documents[url] = LiveDocument(url, target_namespace(data), data)
        queue.extend(loc for loc in imports(data) if is_absolute(loc))
    return documents


def local_files(folder: Path) -> dict[str, Path]:
    """Fichiers de contrat d'un dossier de service, indexés par espace de noms cible."""
    files = list(folder.glob("*.wsdl")) + list((folder / "xsd").glob("*.xsd"))
    return {target_namespace(path.read_bytes()): path for path in files}


def localise(document: LiveDocument, by_url: dict[str, LiveDocument],
             by_namespace: dict[str, Path], folder: Path, own_path: Path) -> bytes:
    """Fait pointer chaque schemaLocation absolu d'un document en ligne vers le fichier local.

    Le WSDL est à la racine du dossier et importe ``xsd/<fichier>`` ; un schéma
    est dans ``xsd/`` et importe ses voisins par leur seul nom de fichier.
    """
    in_xsd = own_path.parent.name == "xsd"

    def replace(match: re.Match[bytes]) -> bytes:
        target = by_url[html.unescape(match.group(1).decode())]
        relative = by_namespace[target.namespace].relative_to(folder)
        if in_xsd:
            relative = relative.relative_to("xsd")
        return b'schemaLocation="' + relative.as_posix().encode() + b'"'

    return normalise(SCHEMA_LOCATION.sub(replace, document.data))


def localise_relative(data: bytes) -> bytes:
    """Fait pointer les imports relatifs d'un WSDL en ligne (``../xsd/eprom/X.xsd``) vers ``xsd/X.xsd``."""

    def replace(match: re.Match[bytes]) -> bytes:
        return b'schemaLocation="xsd/' + file_name(match.group(1).decode()).encode() + b'"'

    return normalise(SCHEMA_LOCATION.sub(replace, data))


# ---------------------------------------------------------------------------
# Catalogue SOA
# ---------------------------------------------------------------------------

ANCHOR = re.compile(r'<a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', re.DOTALL)
FIELD = re.compile(r"<label\b[^>]*>(.*?)</label>\s*<div\b[^>]*>(.*?)</div>", re.DOTALL)
ROW = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.DOTALL)
CELL = re.compile(r"<td\b[^>]*>(.*?)</td>", re.DOTALL)
PLUGIN = "tx_etnicservices_webservicefrt"


@dataclass
class Manual:
    name: str
    revision: str
    date: str
    url: str

    @property
    def file(self) -> str:
        return file_name(urllib.parse.unquote(urllib.parse.urlparse(self.url).path))


@dataclass
class CatalogueEntry:
    product: str
    name: str
    version: str
    page: str
    contract: str | None = None
    endpoint_tq: str | None = None
    endpoint_prod: str | None = None
    manuals: list[Manual] = field(default_factory=list)


def decode(data: bytes) -> str:
    """Le catalogue déclare UTF-8 mais sert certaines pages en Windows-1252."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252")


def text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def fold(value: str) -> str:
    """Clé insensible à la casse et aux accents, pour les noms que le catalogue peut réencoder."""
    stripped = unicodedata.normalize("NFKD", value)
    return "".join(c for c in stripped if not unicodedata.combining(c)).casefold().strip()


def plugin_query(href: str) -> dict[str, str]:
    query = urllib.parse.parse_qs(urllib.parse.urlparse(html.unescape(href)).query)
    prefix = PLUGIN + "["
    return {k[len(prefix):-1]: v[0] for k, v in query.items() if k.startswith(prefix)}


def parse_table(page: str) -> list[CatalogueEntry]:
    """Services du tableau du catalogue : chaque ligne lie toutes ses cellules à la page du service."""
    cells: dict[str, list[str]] = {}
    hrefs: dict[str, str] = {}
    for href, inner in ANCHOR.findall(page):
        query = plugin_query(href)
        if query.get("action") != "show" or "serviceid" not in query:
            continue
        service_id = query["serviceid"]
        cells.setdefault(service_id, []).append(text(inner))
        hrefs[service_id] = html.unescape(href)
    return [
        CatalogueEntry(product=values[0], name=values[1], version=values[2],
                       page=urllib.parse.urljoin(CATALOGUE_ROOT, hrefs[service_id]))
        for service_id, values in cells.items()
        if len(values) >= 3
    ]


def parse_service_page(entry: CatalogueEntry, page: str) -> CatalogueEntry:
    fields = {text(label): text(value) for label, value in FIELD.findall(page)}
    entry.endpoint_tq = fields.get("Endpoint URL TQ") or None
    entry.endpoint_prod = fields.get("Endpoint URL PROD") or None
    for href, _ in ANCHOR.findall(page):
        if plugin_query(href).get("action") == "download":
            entry.contract = urllib.parse.urljoin(CATALOGUE_ROOT, html.unescape(href))
            break
    for row in ROW.findall(page):
        cells = CELL.findall(row)
        if len(cells) < 5:
            continue
        link = ANCHOR.search(cells[-1])
        if link:
            entry.manuals.append(Manual(
                name=text(cells[0]), revision=text(cells[1]), date=text(cells[2]),
                url=urllib.parse.urljoin(CATALOGUE_ROOT, html.unescape(link.group(1))),
            ))
    return entry


def read_catalogue() -> list[CatalogueEntry]:
    entries = [e for e in parse_table(decode(fetch(CATALOGUE))) if e.product in WATCHED_PRODUCTS]
    if not entries:
        raise SourceError(f"aucun service {'/'.join(WATCHED_PRODUCTS)} dans {CATALOGUE}")
    return [parse_service_page(e, decode(fetch(e.page))) for e in entries]


def read_archive(url: str) -> dict[str, bytes]:
    """Fichiers d'une archive de contrat du catalogue, par chemin (``X.wsdl``, ``xsd/Y.xsd``)."""
    with zipfile.ZipFile(io.BytesIO(fetch(url))) as archive:
        return {
            info.filename.replace("\\", "/"): archive.read(info)
            for info in archive.infolist()
            if not info.is_dir() and info.filename.lower().endswith((".wsdl", ".xsd"))
        }


# ---------------------------------------------------------------------------
# Comparaison
# ---------------------------------------------------------------------------


@dataclass
class Service:
    """Un service tel que pyetnic le configure, dans un environnement."""

    key: str
    endpoint: str
    wsdl_path: str

    @property
    def path(self) -> str:
        return urllib.parse.urlparse(self.endpoint).path.strip("/")

    @property
    def folder(self) -> Path:
        return RESOURCES / self.wsdl_path.split("/")[0]

    @property
    def wsdl(self) -> Path:
        return RESOURCES / self.wsdl_path

    @property
    def folder_version(self) -> str | None:
        match = re.search(r"_(\d+(?:\.\d+)*)$", self.folder.name)
        return match.group(1) if match else None


@dataclass
class Report:
    drift: list[tuple[str, str]] = field(default_factory=list)
    errors: list[tuple[str, str]] = field(default_factory=list)
    written: list[str] = field(default_factory=list)

    def add(self, service: str, message: str) -> None:
        self.drift.append((service, message))
        print(f"  ÉCART   {service} : {message}")

    def error(self, service: str, message: str) -> None:
        self.errors.append((service, message))
        print(f"  ERREUR  {service} : {message}")

    def wrote(self, path: Path) -> None:
        self.written.append(path.relative_to(ROOT).as_posix())
        print(f"  écrit   {path.relative_to(ROOT).as_posix()}")

    def markdown(self, env: str, use_catalogue: bool = True) -> str:
        scope = "" if use_catalogue else " --no-catalogue"
        lines = [f"Veille des contrats ({env}, `tools/refresh_contracts.py --check{scope}`).", ""]
        if self.drift:
            lines += ["### Écarts", ""]
            lines += [f"- **{service}** : {message}" for service, message in self.drift]
            lines.append("")
        if self.errors:
            lines += ["### Sources qui n'ont pas pu être lues", ""]
            lines += [f"- **{service}** : {message}" for service, message in self.errors]
            lines.append("")
        if not self.drift and not self.errors:
            lines.append("Rien ne diffère.")
        return "\n".join(lines) + "\n"


def bootstrap(service: Service, archive: dict[str, bytes], report: Report) -> None:
    """Crée un dossier de service manquant depuis l'archive du catalogue."""
    for name, data in archive.items():
        target = service.folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(normalise(data))
        report.wrote(target)


def compare_served(service: Service, url: str, report: Report, write: bool) -> None:
    """Contrat entier servi par la passerelle : compare (et met à jour) chaque document."""
    live = crawl(url)
    by_namespace = local_files(service.folder)
    live_namespaces = {doc.namespace for doc in live.values()}
    if live_namespaces != set(by_namespace):
        report.add(service.key, f"les espaces de noms diffèrent : en ligne seulement "
                                f"{sorted(live_namespaces - set(by_namespace))}, "
                                f"en local seulement {sorted(set(by_namespace) - live_namespaces)}")
        return
    for document in live.values():
        path = by_namespace[document.namespace]
        new = localise(document, live, by_namespace, service.folder, path)
        old = path.read_bytes()
        if canonical(new) == canonical(old):
            continue
        name = path.relative_to(service.folder).as_posix()
        if write:
            path.write_bytes(new)
            report.wrote(path)
        else:
            report.add(service.key, f"la version en ligne de `{name}` diffère ({describe_change(old, new)})")


def compare_wsdl_only(service: Service, live_wsdl: bytes, archive: dict[str, bytes] | None,
                      report: Report, write: bool) -> None:
    """Schémas non servis : compare le WSDL en ligne, et les schémas avec l'archive du catalogue."""
    old = service.wsdl.read_bytes()
    if canonical(live_wsdl) != canonical(old):
        if write:
            service.wsdl.write_bytes(localise_relative(live_wsdl))
            report.wrote(service.wsdl)
        else:
            report.add(service.key, f"le WSDL en ligne diffère ({describe_change(old, live_wsdl)})")
    if archive is None:
        return
    archive_wsdls = [data for name, data in archive.items() if name.endswith(".wsdl")]
    if archive_wsdls and canonical(archive_wsdls[0]) != canonical(live_wsdl):
        report.add(service.key, "le WSDL de l'archive du catalogue diffère du WSDL en ligne : "
                                "ses schémas peuvent être en retard sur le service")
        if write:
            return
    local = {p.name: p for p in (service.folder / "xsd").glob("*.xsd")}
    remote = {file_name(n): d for n, d in archive.items() if n.endswith(".xsd")}
    for name in sorted(set(remote) - set(local)):
        if write:
            target = service.folder / "xsd" / name
            target.write_bytes(normalise(remote[name]))
            report.wrote(target)
        else:
            report.add(service.key, f"le schéma `{name}` est dans l'archive du catalogue, pas dans le dépôt")
    for name in sorted(set(local) - set(remote)):
        report.add(service.key, f"le schéma `{name}` est dans le dépôt, pas dans l'archive du catalogue")
    for name in sorted(set(local) & set(remote)):
        old_xsd = local[name].read_bytes()
        if canonical(old_xsd) == canonical(remote[name]):
            continue
        if write:
            local[name].write_bytes(normalise(remote[name]))
            report.wrote(local[name])
        else:
            report.add(service.key, f"le schéma `{name}` du catalogue diffère ({describe_change(old_xsd, remote[name])})")


def watch_live(service: Service, url: str, host: str, archive: dict[str, bytes] | None,
               report: Report, write: bool) -> None:
    """Compare (ou met à jour) un service avec son contrat en ligne, puis sonde sa version suivante."""
    if not service.folder.exists():
        if not write:
            report.add(service.key, f"`{service.folder.relative_to(ROOT).as_posix()}` n'existe pas")
            return
        if archive is None:
            report.error(service.key, "pas d'archive du catalogue pour créer le dossier du service")
            return
        bootstrap(service, archive, report)
    live_wsdl = fetch(url)
    if all(is_absolute(location) for location in imports(live_wsdl)):
        compare_served(service, url, report, write)
    else:
        compare_wsdl_only(service, live_wsdl, archive, report, write)
    following = next_version(service.path)
    if following and status(f"https://{host}/{following}?wsdl") == 200:
        report.add(service.key, f"une version suivante est en ligne : https://{host}/{following}")


def next_version(path: str) -> str | None:
    match = re.search(r"/v(\d+)$", "/" + path)
    return re.sub(r"v\d+$", f"v{int(match.group(1)) + 1}", path) if match else None


def check_catalogue(watched: Watched, prod: Service, tq: Service,
                    entry: CatalogueEntry | None, report: Report) -> None:
    if entry is None:
        report.add(watched.key, f"aucune entrée du catalogue nommée {watched.product} / {watched.catalogue_name}")
        return
    if prod.folder_version and entry.version != prod.folder_version:
        report.add(watched.key, f"le catalogue annonce la version {entry.version}, "
                                f"le dépôt embarque `{prod.folder.name}`")
    for label, announced, configured in (("PROD", entry.endpoint_prod, prod.endpoint),
                                         ("TQ", entry.endpoint_tq, tq.endpoint)):
        if announced and announced.rstrip("/") != configured.rstrip("/"):
            report.add(watched.key, f"le catalogue annonce le point d'accès {label} {announced}, "
                                    f"pyetnic appelle {configured}")
    specs = ""
    for name in watched.specs:
        if (SPECS / name).exists():
            specs += (SPECS / name).read_text(encoding="utf-8")
        else:
            report.add(watched.key, f"`specs/{name}` n'existe pas")
    named_by = ", ".join(f"`specs/{name}`" for name in watched.specs)
    for manual in entry.manuals:
        if manual.file not in specs:
            report.add(watched.key, f"le manuel « {manual.name} » rév. {manual.revision} ({manual.date}) "
                                    f"n'est pas nommé par {named_by} : {manual.url}")


def load_services(env: str) -> dict[str, Service]:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from pyetnic.config import Config, _ConfigMeta  # l'outil tourne depuis un clone du dépôt

    # Laisser la configuration de l'appelant telle qu'elle était, avec ou sans surcharge.
    overrides = _ConfigMeta._overrides
    had_override, previous = "ENV" in overrides, overrides.get("ENV")
    Config.ENV = env
    try:
        return {key: Service(key, cfg.endpoint, cfg.wsdl_path) for key, cfg in Config.SERVICES.items()}
    finally:
        if had_override:
            overrides["ENV"] = previous
        else:
            overrides.pop("ENV", None)


def run(env: str, write: bool, only: set[str] | None, use_catalogue: bool = True) -> Report:
    report = Report()
    prod_services = load_services(CONFIG_ENV["prod"])
    tq_services = load_services(CONFIG_ENV["tq"])
    services = load_services(CONFIG_ENV[env])
    host = HOSTS[env]

    catalogue: list[CatalogueEntry] = []
    if use_catalogue:
        print(f"Catalogue <- {CATALOGUE}")
        try:
            catalogue = read_catalogue()
        except SourceError as exc:
            report.error("catalogue", str(exc))
    by_name = {(e.product, fold(e.name)): e for e in catalogue}

    for watched in WATCHED:
        if only and watched.key not in only:
            continue
        service = services.get(watched.key)
        if service is None:
            report.error(watched.key, "absent de Config.SERVICES")
            continue
        url = f"https://{host}/{service.path}?wsdl"
        print(f"{watched.key} <- {url}")
        entry = by_name.get((watched.product, fold(watched.catalogue_name)))
        archive = None
        if entry and entry.contract:
            try:
                archive = read_archive(entry.contract)
            except (SourceError, zipfile.BadZipFile) as exc:
                report.error(watched.key, f"archive du catalogue : {exc}")
        try:
            watch_live(service, url, host, archive, report, write)
        except (SourceError, ET.ParseError) as exc:
            report.error(watched.key, str(exc))
        if catalogue:
            check_catalogue(watched, prod_services[watched.key], tq_services[watched.key], entry, report)

    if catalogue and not only:
        known = {(w.product, fold(w.catalogue_name)) for w in WATCHED}
        for entry in catalogue:
            if (entry.product, fold(entry.name)) not in known:
                report.add(f"{entry.product} / {entry.name}",
                           f"la version {entry.version} est dans le catalogue, pas dans pyetnic : {entry.page}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--env", choices=sorted(HOSTS), default="prod")
    parser.add_argument("--check", action="store_true",
                        help="signaler sans rien écrire, code de sortie 1 en cas d'écart")
    parser.add_argument("--report", type=Path, help="écrire le rapport en Markdown dans ce fichier")
    parser.add_argument("--service", action="append", help="se limiter à ces clés de Config.SERVICES")
    parser.add_argument("--no-catalogue", action="store_true",
                        help="ignorer le catalogue SOA (versions, points d'accès, archives, manuels)")
    args = parser.parse_args()
    report = run(args.env, write=not args.check, only=set(args.service) if args.service else None,
                 use_catalogue=not args.no_catalogue)
    if args.report:
        args.report.write_text(report.markdown(args.env, not args.no_catalogue), encoding="utf-8")
    print(f"{len(report.drift)} écart(s), {len(report.errors)} erreur(s), {len(report.written)} fichier(s) écrit(s)")
    if report.errors:
        sys.exit(2)
    sys.exit(1 if (args.check and report.drift) else 0)


if __name__ == "__main__":
    main()
