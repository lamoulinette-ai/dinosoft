"""Faux contrôleur de la famille grbl/FluidNC, pour les tests et la mise au point sans machine."""

import re
from collections import deque

from dinosoft.geometry import Axes

_WORD_RE = re.compile(r"([XYZF])(-?\d+(?:\.\d+)?)")


class FakeGrblTransport:
    """Simule les réponses d'un contrôleur FluidNC sur une liaison série.

    - acquitte chaque ligne par « ok » ;
    - suit la position en G90/G91 pour G0, G1 et les déplacements $J ;
    - répond aux commandes temps réel ?, !, ~ et Ctrl-X ;
    - simule un palpage qui touche à ``probe_surface_z``.
    """

    def __init__(self, probe_surface_z: float = -5.0) -> None:
        self.position = Axes(x=0.0, y=0.0, z=0.0)
        self.status = "Idle"
        self.received: list[str] = []
        self.probe_surface_z = probe_surface_z
        self.reject_next: str | None = None
        self.closed = False
        self._absolute = True
        self._out: deque[str] = deque()
        self._buffer = ""

    # --- Transport ------------------------------------------------------
    def write(self, data: bytes) -> None:
        for byte in data:
            char = chr(byte)
            if char == "?":
                self._out.append(self._report())
            elif char == "!":
                self.status = "Hold"
            elif char == "~":
                self.status = "Idle"
            elif char == "\x18":
                self.status = "Idle"
                self._out.append("Grbl 3.9 [FluidNC (fake) '$' for help]")
            elif char in "\r\n":
                if self._buffer.strip():
                    self._handle(self._buffer.strip())
                self._buffer = ""
            else:
                self._buffer += char

    def read_line(self, timeout_s: float) -> str | None:
        return self._out.popleft() if self._out else None

    def close(self) -> None:
        self.closed = True

    # --- Simulation -----------------------------------------------------
    def _report(self) -> str:
        p = self.position
        return f"<{self.status}|MPos:{p.x:.3f},{p.y:.3f},{p.z:.3f}|FS:0,0|WCO:0.000,0.000,0.000>"

    def _handle(self, line: str) -> None:
        self.received.append(line)
        if self.reject_next is not None:
            self._out.append(self.reject_next)
            self.reject_next = None
            return
        upper = line.upper()
        if "G90" in upper:
            self._absolute = True
        if "G91" in upper and not upper.startswith("$J="):
            self._absolute = False
        if upper.startswith("G38.2"):
            self.position = Axes(x=self.position.x, y=self.position.y, z=self.probe_surface_z)
            p = self.position
            self._out.append(f"[PRB:{p.x:.3f},{p.y:.3f},{p.z:.3f}:1]")
        elif upper.startswith("$J="):
            self._move(upper, absolute="G90" in upper)
        elif re.match(r"^G0?[01]\b", upper) or _WORD_RE.search(upper):
            self._move(upper, absolute=self._absolute)
        self._out.append("ok")

    def _move(self, line: str, *, absolute: bool) -> None:
        values = {axis: float(v) for axis, v in _WORD_RE.findall(line) if axis != "F"}
        p = self.position
        if absolute:
            self.position = Axes(
                x=values.get("X", p.x), y=values.get("Y", p.y), z=values.get("Z", p.z)
            )
        else:
            self.position = Axes(
                x=p.x + values.get("X", 0.0),
                y=p.y + values.get("Y", 0.0),
                z=p.z + values.get("Z", 0.0),
            )
