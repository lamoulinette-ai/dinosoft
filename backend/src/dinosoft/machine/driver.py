"""Interface unique « pilote machine », indépendante du contrôleur."""

from collections.abc import Callable, Iterable
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, ConfigDict

from dinosoft.geometry import Axes


class MachineStatus(StrEnum):
    """États de la machine affichés par l'interface (mêmes couleurs partout)."""

    IDLE = "idle"
    RUN = "run"
    HOLD = "hold"
    JOG = "jog"
    HOME = "home"
    ALARM = "alarm"
    DOOR = "door"
    CHECK = "check"
    SLEEP = "sleep"
    DISCONNECTED = "disconnected"


class MachineState(BaseModel):
    """Instantané de l'état de la machine."""

    model_config = ConfigDict(frozen=True)

    status: MachineStatus
    machine_position: Axes | None = None
    work_position: Axes | None = None
    feed_mm_per_min: float | None = None
    spindle_rpm: float | None = None


class ProbeResult(BaseModel):
    """Résultat d'un palpage."""

    model_config = ConfigDict(frozen=True)

    position: Axes
    success: bool


type ProgressCallback = Callable[[int, int], None]


class MachineDriver(Protocol):
    """Ce que Dinosoft attend de n'importe quel contrôleur."""

    def connect(self) -> None:
        """Ouvre la liaison et attend que le contrôleur soit prêt."""
        ...

    def disconnect(self) -> None:
        """Ferme la liaison."""
        ...

    def state(self) -> MachineState:
        """Interroge l'état courant."""
        ...

    def send(self, line: str) -> None:
        """Envoie une ligne de G-code et attend son acquittement."""
        ...

    def stream(self, lines: Iterable[str], on_progress: ProgressCallback | None = None) -> None:
        """Envoie un programme complet, ligne par ligne."""
        ...

    def jog(self, dx: float, dy: float, dz: float, feed_mm_per_min: float) -> None:
        """Déplacement manuel relatif."""
        ...

    def probe_z(self, max_travel_mm: float, feed_mm_per_min: float) -> ProbeResult:
        """Palpage vers le bas sur l'axe Z."""
        ...

    def feed_hold(self) -> None:
        """Pause immédiate."""
        ...

    def resume(self) -> None:
        """Reprise après pause."""
        ...

    def reset(self) -> None:
        """Arrêt : réinitialisation logicielle du contrôleur."""
        ...
