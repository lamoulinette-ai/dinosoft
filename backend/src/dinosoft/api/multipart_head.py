"""Lecture des noms de fichier dans le début d'un corps ``multipart/form-data``."""

from urllib.parse import unquote

from python_multipart.multipart import parse_options_header

FILE_FIELD = b"file"
_HEADERS_END = b"\r\n\r\n"
_LINE_END = b"\r\n"
_CLOSE = b"--"


def multipart_boundary(content_type: bytes) -> bytes | None:
    """Délimiteur d'un en-tête ``Content-Type`` ``multipart/form-data``, sinon ``None``."""
    kind, options = parse_options_header(content_type)
    boundary = options.get(b"boundary")
    return boundary if kind == b"multipart/form-data" and boundary else None


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def _extended_value(disposition: str) -> str | None:
    for segment in disposition.split(";"):
        key, _, value = segment.partition("=")
        if key.strip().lower() == "filename*":
            charset, _, rest = value.strip().partition("'")
            _, _, encoded = rest.partition("'")
            try:
                return unquote(encoded, encoding=charset or "utf-8", errors="strict")
            except (LookupError, UnicodeDecodeError):
                return unquote(encoded, encoding="latin-1")
    return None


def _file_names(headers: bytes) -> list[str] | None:
    for line in headers.split(_LINE_END):
        name, _, value = line.partition(b":")
        if name.strip().lower() != b"content-disposition":
            continue
        _, options = parse_options_header(value.strip())
        if options.get(b"name") != FILE_FIELD:
            return None
        names = [_decode(options[b"filename"])] if b"filename" in options else []
        extended = _extended_value(value.decode("latin-1"))
        return names if extended is None else [*names, extended]
    return None


def file_part_names(head: bytes, boundary: bytes) -> list[str] | None:
    """Noms de fichier (``filename`` et ``filename*`` décodé) de la partie ``file`` ;
    ``None`` tant que l'en-tête de cette partie n'est pas entièrement dans ``head``.
    """
    delimiter = _CLOSE + boundary
    position = head.find(delimiter)
    while position != -1:
        start = position + len(delimiter)
        if head[start : start + len(_CLOSE)] == _CLOSE:
            return None
        end = head.find(_HEADERS_END, start)
        if end == -1:
            return None
        names = _file_names(head[start:end])
        if names is not None:
            return names
        position = head.find(delimiter, end)
    return None
