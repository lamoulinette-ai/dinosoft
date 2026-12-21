"""Transports bas niveau vers le contrôleur (USB série aujourd'hui)."""

from typing import Protocol

import serial


class Transport(Protocol):
    """Canal d'octets bidirectionnel orienté lignes."""

    def write(self, data: bytes) -> None:
        """Écrit des octets."""
        ...

    def read_line(self, timeout_s: float) -> str | None:
        """Lit une ligne (sans fin de ligne), ou None si rien n'arrive à temps."""
        ...

    def close(self) -> None:
        """Ferme le canal."""
        ...


class SerialTransport:
    """Liaison USB série (FluidNC, grbl, grblHAL : 115200 bauds par défaut)."""

    def __init__(self, port: str, baudrate: int = 115200) -> None:
        self._serial = serial.Serial(port=port, baudrate=baudrate, timeout=0.1)

    def write(self, data: bytes) -> None:
        self._serial.write(data)

    def read_line(self, timeout_s: float) -> str | None:
        self._serial.timeout = timeout_s
        raw = self._serial.readline()
        if not raw:
            return None
        return raw.decode("ascii", errors="replace").strip()

    def close(self) -> None:
        self._serial.close()
