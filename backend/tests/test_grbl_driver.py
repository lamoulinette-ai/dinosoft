import pytest

from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.machine.driver import MachineStatus
from dinosoft.machine.fake import FakeGrblTransport
from dinosoft.machine.grbl import GrblFamilyDriver, parse_status_report


@pytest.fixture
def fake() -> FakeGrblTransport:
    return FakeGrblTransport(probe_surface_z=-12.5)


@pytest.fixture
def driver(fake: FakeGrblTransport) -> GrblFamilyDriver:
    driver = GrblFamilyDriver(fake, timeout_s=0.1)
    driver.connect()
    return driver


def test_status_report_parsing_with_work_offset() -> None:
    state, wco = parse_status_report("<Run|MPos:10.000,20.000,-5.000|FS:1200,18000|WCO:1,2,3>")
    assert state.status is MachineStatus.RUN
    assert state.feed_mm_per_min == 1200
    assert state.spindle_rpm == 18000
    assert wco is not None
    assert state.work_position is not None
    assert (state.work_position.x, state.work_position.z) == (9.0, -8.0)


def test_disconnected_state_before_connect(fake: FakeGrblTransport) -> None:
    driver = GrblFamilyDriver(fake)
    assert driver.state().status is MachineStatus.DISCONNECTED
    with pytest.raises(DinosoftError) as info:
        driver.send("G0 X1")
    assert info.value.code is ErrorCode.MACHINE_DISCONNECTED


def test_stream_moves_machine_and_reports_progress(
    driver: GrblFamilyDriver, fake: FakeGrblTransport
) -> None:
    progress: list[tuple[int, int]] = []
    driver.stream(["G21 G90", "G0 X10 Y5", "", "G1 Z-1 F300"], lambda i, n: progress.append((i, n)))
    assert progress == [(1, 3), (2, 3), (3, 3)]
    state = driver.state()
    assert state.machine_position is not None
    assert (state.machine_position.x, state.machine_position.z) == (10.0, -1.0)


def test_jog_is_relative(driver: GrblFamilyDriver, fake: FakeGrblTransport) -> None:
    driver.jog(5, 0, 0, 1000)
    driver.jog(5, 0, -2, 1000)
    assert fake.position.x == 10.0
    assert fake.position.z == -2.0
    assert fake.received[-1].startswith("$J=G91")


def test_hold_resume_and_reset_are_realtime(driver: GrblFamilyDriver) -> None:
    driver.feed_hold()
    assert driver.state().status is MachineStatus.HOLD
    driver.resume()
    assert driver.state().status is MachineStatus.IDLE
    driver.feed_hold()
    driver.reset()
    assert driver.state().status is MachineStatus.IDLE


def test_probe_returns_contact_position(driver: GrblFamilyDriver) -> None:
    result = driver.probe_z(max_travel_mm=30, feed_mm_per_min=100)
    assert result.success
    assert result.position.z == -12.5


@pytest.mark.parametrize(
    ("reply", "code"),
    [("error:20", ErrorCode.MACHINE_REJECTED), ("ALARM:1", ErrorCode.MACHINE_ALARM)],
)
def test_controller_errors_become_error_codes(
    driver: GrblFamilyDriver, fake: FakeGrblTransport, reply: str, code: ErrorCode
) -> None:
    fake.reject_next = reply
    with pytest.raises(DinosoftError) as info:
        driver.send("G99")
    assert info.value.code is code
