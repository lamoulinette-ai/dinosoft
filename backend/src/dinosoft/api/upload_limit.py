"""Middleware ASGI qui contrôle les envois de dessin de pièce : taille et nom du fichier."""

import json
import re

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from dinosoft.api.multipart_head import file_part_names, multipart_boundary
from dinosoft.cam.defaults import PartImportDefaults
from dinosoft.errors import ErrorCode, ErrorParam
from dinosoft.part.importer import max_file_bytes
from dinosoft.text import strip_invisible

PART_UPLOAD_PATH = re.compile(r"/api/recipes/[^/]+/part")
HEADER_SCAN_BYTES = 64 * 1024
"""Début du corps gardé en mémoire pour y chercher l'en-tête de la partie ``file``."""
_BYTES_PER_KB = 1024
_STATUS = 422


_PATH_SEPARATORS = re.compile(r"[\\/]")


def _base_name(raw: str) -> str:
    """Dernier élément du chemin, sans caractères Unicode Cc et Cf ni espaces en bord."""
    return strip_invisible(_PATH_SEPARATORS.split(raw)[-1])


def max_upload_bytes(defaults: PartImportDefaults) -> int:
    """Taille maximale acceptée d'un envoi complet : fichier et enveloppe multipart."""
    return max_file_bytes(defaults) + int(defaults.upload_overhead_kb * _BYTES_PER_KB)


def _header(scope: Scope, wanted: bytes) -> bytes | None:
    for name, value in scope["headers"]:
        if name == wanted:
            return bytes(value)
    return None


def _declared_length(scope: Scope) -> int | None:
    value = _header(scope, b"content-length")
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


class UploadLimitMiddleware:
    """Contrôle un ``POST`` de pièce avant que l'application ne lise le formulaire.

    Répond ``part.too_large`` si l'envoi dépasse ``max_upload_bytes`` : l'en-tête
    ``Content-Length`` est contrôlé avant toute lecture, puis les octets reçus sont comptés
    et la lecture s'arrête dès que la limite est dépassée. Répond
    ``part.file_name_too_long`` si le nom du fichier, lu dans les ``HEADER_SCAN_BYTES``
    premiers octets, dépasse ``max_file_name_chars`` caractères ; les morceaux lus sont
    ensuite rejoués intacts à l'application.
    """

    def __init__(self, app: ASGIApp, defaults: PartImportDefaults) -> None:
        self._app = app
        self._defaults = defaults
        self._limit = max_upload_bytes(defaults)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or not PART_UPLOAD_PATH.fullmatch(scope["path"])
        ):
            await self._app(scope, receive, send)
            return
        declared = _declared_length(scope)
        if declared is not None and declared > self._limit:
            await self._refuse_too_large(send)
            return
        received = 0
        exceeded = False

        async def limited_receive() -> Message:
            nonlocal received, exceeded
            if exceeded:
                return {"type": "http.disconnect"}
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self._limit:
                    exceeded = True
                    return {"type": "http.disconnect"}
            return message

        buffered = await self._read_head(scope, limited_receive)
        if exceeded:
            await self._refuse_too_large(send)
            return
        if buffered is None:
            await self._refuse(
                send,
                ErrorCode.PART_FILE_NAME_TOO_LONG,
                {"max_chars": self._defaults.max_file_name_chars},
            )
            return

        async def replayed_receive() -> Message:
            return buffered.pop(0) if buffered else await limited_receive()

        async def guarded_send(message: Message) -> None:
            if not exceeded:
                await send(message)

        await self._app(scope, replayed_receive, guarded_send)
        if exceeded:
            await self._refuse_too_large(send)

    async def _read_head(self, scope: Scope, receive: Receive) -> list[Message] | None:
        """Messages lus jusqu'à l'en-tête de la partie ``file`` ; ``None`` si son nom de
        fichier est trop long.
        """
        boundary = multipart_boundary(_header(scope, b"content-type") or b"")
        buffered: list[Message] = []
        if boundary is None:
            return buffered
        head = b""
        while True:
            message = await receive()
            buffered.append(message)
            if message["type"] != "http.request":
                return buffered
            head = (head + message.get("body", b""))[:HEADER_SCAN_BYTES]
            names = file_part_names(head, boundary)
            if names is not None:
                break
            if len(head) >= HEADER_SCAN_BYTES or not message.get("more_body", False):
                return buffered
        limit = self._defaults.max_file_name_chars
        return None if any(len(_base_name(name)) > limit for name in names) else buffered

    async def _refuse_too_large(self, send: Send) -> None:
        await self._refuse(send, ErrorCode.PART_TOO_LARGE, {"max_mb": self._defaults.max_file_mb})

    async def _refuse(self, send: Send, code: ErrorCode, params: dict[str, ErrorParam]) -> None:
        body = json.dumps({"code": code.value, "params": params}).encode()
        await send(
            {
                "type": "http.response.start",
                "status": _STATUS,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                    (b"connection", b"close"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
