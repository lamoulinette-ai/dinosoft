"""Pilote pour la famille grbl : grbl, grblHAL et FluidNC parlent le même protocole de base."""

import re
from collections.abc import Callable, Iterable

from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.geometry import Axes
from dinosoft.machine.driver import MachineState, MachineStatus, ProbeResult, ProgressCallback
from dinosoft.machine.transport import Transport
from dinosoft.telemetry import get_tracer

_tracer = get_tracer(__name__)

STATUS_QUERY = b"?"
FEED_HOLD = b"!"
CYCLE_START = b"~"
SOFT_RESET = b"\x18"

_STATUS_MAP = {
    "Idle": MachineStatus.IDLE,
    "Run": MachineStatus.RUN,
    "Hold": MachineStatus.HOLD,
    "Jog": MachineStatus.JOG,
    "Home": MachineStatus.HOME,
    "Alarm": MachineStatus.ALARM,
    "Door": MachineStatus.DOOR,
    "Check": MachineStatus.CHECK,
    "Sleep": MachineStatus.SLEEP,
}
_PROBE_RE = re.compile(r"^\[PRB:([-\d.]+),([-\d.]+),([-\d.]+)(?:,[-\d.]+)*:(\d)\]$")


def _axes(text: str) -> Axes:
    values = [float(v) for v in text.split(",")]
    return Axes(x=values[0], y=values[1], z=values[2])


def parse_status_report(
    report: str, last_wco: Axes | None = None
) -> tuple[MachineState, Axes | None]:
    """Décode un rapport « <Idle|MPos:...|FS:...|WCO:...> ».

    Retourne l'état et le décalage de travail (WCO) à retenir pour les rapports suivants.
    """
    body = report.strip().removeprefix("<").removesuffix(">")
    fields = body.split("|")
    status = _STATUS_MAP.get(fields[0].split(":")[0], MachineStatus.ALARM)
    mpos: Axes | None = None
    wpos: Axes | None = None
    wco = last_wco
    feed: float | None = None
    rpm: float | None = None
    for field in fields[1:]:
        key, _, value = field.partition(":")
        if key == "MPos":
            mpos = _axes(value)
        elif key == "WPos":
            wpos = _axes(value)
        elif key == "WCO":
            wco = _axes(value)
        elif key == "FS":
            parts = value.split(",")
            feed = float(parts[0])
            rpm = float(parts[1]) if len(parts) > 1 else None
        elif key == "F":
            feed = float(value)
    if mpos is not None and wpos is None and wco is not None:
        wpos = Axes(x=mpos.x - wco.x, y=mpos.y - wco.y, z=mpos.z - wco.z)
    if wpos is not None and mpos is None and wco is not None:
        mpos = Axes(x=wpos.x + wco.x, y=wpos.y + wco.y, z=wpos.z + wco.z)
    state = MachineState(
        status=status,
        machine_position=mpos,
        work_position=wpos,
        feed_mm_per_min=feed,
        spindle_rpm=rpm,
    )
    return state, wco


class GrblFamilyDriver:
    """Pilote « envoi puis acquittement », le plus sûr pour grbl et FluidNC.

    Les commandes temps réel (?, !, ~, Ctrl-X) passent hors file, comme le prévoit grbl.
    """

    def __init__(self, transport: Transport, timeout_s: float = 30.0) -> None:
        self._transport = transport
        self._timeout_s = timeout_s
        self._wco: Axes | None = None
        self._connected = False

    def connect(self) -> None:
        with _tracer.start_as_current_span("machine.connect"):
            self._transport.write(b"\r\n\r\n")
            self._transport.write(STATUS_QUERY)
            if self._read_until(lambda line: line.startswith("<"), timeout_s=5.0) is None:
                raise DinosoftError(ErrorCode.MACHINE_DISCONNECTED)
            self._connected = True

    def disconnect(self) -> None:
        self._transport.close()
        self._connected = False

    def state(self) -> MachineState:
        if not self._connected:
            return MachineState(status=MachineStatus.DISCONNECTED)
        self._transport.write(STATUS_QUERY)
        report = self._read_until(lambda line: line.startswith("<"), timeout_s=2.0)
        if report is None:
            raise DinosoftError(ErrorCode.MACHINE_TIMEOUT)
        state, self._wco = parse_status_report(report, self._wco)
        return state

    def send(self, line: str) -> None:
        self._require_connection()
        clean = line.strip()
        if not clean:
            return
        self._transport.write(clean.encode("ascii") + b"\n")
        self._wait_ok(clean)

    def stream(self, lines: Iterable[str], on_progress: ProgressCallback | None = None) -> None:
        program = [line.strip() for line in lines if line.strip()]
        with _tracer.start_as_current_span("machine.stream") as span:
            span.set_attribute("dinosoft.lines", len(program))
            for index, line in enumerate(program, start=1):
                self.send(line)
                if on_progress is not None:
                    on_progress(index, len(program))

    def jog(self, dx: float, dy: float, dz: float, feed_mm_per_min: float) -> None:
        self.send(f"$J=G91 G21 X{dx:.3f} Y{dy:.3f} Z{dz:.3f} F{feed_mm_per_min:.0f}")

    def probe_z(self, max_travel_mm: float, feed_mm_per_min: float) -> ProbeResult:
        self._require_connection()
        with _tracer.start_as_current_span("machine.probe_z"):
            command = f"G38.2 Z{-abs(max_travel_mm):.3f} F{feed_mm_per_min:.0f}"
            self._transport.write(command.encode("ascii") + b"\n")
            result = self._read_until(lambda line: line.startswith("[PRB:"), self._timeout_s)
            if result is None:
                raise DinosoftError(ErrorCode.MACHINE_TIMEOUT)
            match = _PROBE_RE.match(result)
            if match is None:
                raise DinosoftError(ErrorCode.MACHINE_REJECTED, line=command, reply=result)
            self._wait_ok(command)
            position = Axes(x=float(match[1]), y=float(match[2]), z=float(match[3]))
            return ProbeResult(position=position, success=match[4] == "1")

    def feed_hold(self) -> None:
        self._transport.write(FEED_HOLD)

    def resume(self) -> None:
        self._transport.write(CYCLE_START)

    def reset(self) -> None:
        self._transport.write(SOFT_RESET)

    def _require_connection(self) -> None:
        if not self._connected:
            raise DinosoftError(ErrorCode.MACHINE_DISCONNECTED)

    def _wait_ok(self, command: str) -> None:
        reply = self._read_until(
            lambda line: line == "ok" or line.startswith(("error:", "ALARM:")), self._timeout_s
        )
        if reply is None:
            raise DinosoftError(ErrorCode.MACHINE_TIMEOUT, line=command)
        if reply.startswith("ALARM:"):
            raise DinosoftError(ErrorCode.MACHINE_ALARM, line=command, reply=reply)
        if reply.startswith("error:"):
            raise DinosoftError(ErrorCode.MACHINE_REJECTED, line=command, reply=reply)

    def _read_until(self, accept: Callable[[str], bool], timeout_s: float) -> str | None:
        while True:
            line = self._transport.read_line(timeout_s)
            if line is None:
                return None
            if line.startswith("<") and not accept(line):
                self._wco = parse_status_report(line, self._wco)[1]
                continue
            if accept(line):
                return line
