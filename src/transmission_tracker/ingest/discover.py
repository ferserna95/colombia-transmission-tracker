"""Find documents that UPME published and the manifest does not list yet."""

from __future__ import annotations

import html
import json
import re

import httpx

from transmission_tracker.ingest.http import SourceError, request
from transmission_tracker.ingest.manifest import Manifest

HOME_URL = "https://www.upme.gov.co/"
CAPT_URL = (
    "https://www.upme.gov.co/simec/energia-electrica/"
    "transmision-de-energia-electrica/capt/actas-y-presentaciones/"
)
FIRST_CAPT_NUMBER = 196

_BULLETIN = re.compile(
    r"https://docs\.upme\.gov\.co/[^\"'<>\s]*/Boletin_convocatorias[^\"'<>\s]*\.pdf", re.IGNORECASE
)


def bulletin_urls(page: str) -> set[str]:
    return set(_BULLETIN.findall(html.unescape(page)))


def capt_urls(page: str) -> set[str]:
    """Read the minutes from the JSON list embedded in the CAPT page."""
    anchor = page.find('"FECHA_PUBLICACION"')
    start = page.rfind('[{"TITULO"', 0, anchor) if anchor >= 0 else -1
    if start < 0:
        raise SourceError("CAPT page no longer embeds its document list")
    try:
        entries, _ = json.JSONDecoder().raw_decode(page[start:])
    except ValueError as exc:
        raise SourceError("CAPT document list is not valid JSON") from exc
    urls = set()
    for entry in entries:
        number = re.fullmatch(r"CAPT (\d+)", entry["TITULO"].strip())
        if number and int(number[1]) >= FIRST_CAPT_NUMBER and entry["DOCUMENTOS"]:
            # The minutes come first; presentations follow.
            url = html.unescape(entry["DOCUMENTOS"][0]["URL_DOCUMENTO"])
            urls.add(url.replace(" ", "%20"))
    return urls


def find_new(client: httpx.Client, manifest: Manifest) -> list[str]:
    bulletins = bulletin_urls(request(client, "GET", HOME_URL).text)
    if not bulletins:
        raise SourceError("UPME home page no longer links any bulletin")
    minutes = capt_urls(request(client, "GET", CAPT_URL).text)
    known = {source.url for source in manifest.sources}
    return sorted((bulletins | minutes) - known)
