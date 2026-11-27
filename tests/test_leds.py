import json
import threading

import httpx
import pytest
from pydantic import ValidationError

from parking_monitor.leds import LedController, LedSettings
from parking_monitor.monitor import ParkingMonitor
from parking_monitor.settings import NetworkSettings


def test_simulation_does_not_contact_the_device():
    def forbidden(_):
        raise AssertionError("Simulação não deve acessar a rede.")
    controller = LedController(forbidden, LedSettings())
    with httpx.Client(transport=httpx.MockTransport(forbidden)) as client:
        controller.send_once(client)
    controller.start()
    assert controller.thread is None
    assert controller.status()["mode"] == "simulation"


def test_snapshot_uses_led_indices_and_canonical_colors(monitor_root, empty_scene, make_frame):
    # O transporte usa o cadastro, independentemente da posição visual e da ROI.
    monitor = ParkingMonitor(monitor_root, "http://camera.test")
    parking = monitor.repository.parking.model_copy(deep=True)
    for index, spot in enumerate(parking.spots):
        spot.led_index = 1 + index * 2
    monitor.repository.save_parking(parking)
    monitor.accept_frame(make_frame(empty_scene))
    monitor.detector.states["V01"].state = "free"
    monitor.detector.states["V02"].state = "occupied"
    payload = monitor.led_payload()
    assert [item["index"] for item in payload] == list(range(1, 20, 2))
    assert payload[0]["rgb"] == [0, 255, 0]
    assert payload[1]["rgb"] == [255, 0, 0]
    assert all(item["state"] == "unknown" for item in payload[2:])
    monitor.capture_failed("Desconectada")
    assert all(item["state"] == "unknown" for item in monitor.led_payload())


def test_http_acknowledgement_failure_and_recovery():
    clock = [0.0]
    fail = [False]
    leds = [{"index": 1, "state": "free", "rgb": [0, 255, 0]}]
    def handle(request):
        assert request.method == "POST"
        assert request.url == "http://leds.test/leds"
        assert json.loads(request.content) == {"schema_version": 1, "leds": leds}
        if fail[0]:
            raise httpx.ConnectError("Desconectado", request=request)
        return httpx.Response(200, json={"ok": True, "simulation": False, "applied": 1})
    controller = LedController(lambda: leds, LedSettings(), mode="hardware", origin="http://leds.test", clock=lambda: clock[0])
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        controller.send_once(client)
        assert controller.status()["connected"]
        clock[0] = 6
        assert not controller.status()["connected"]
        fail[0] = True
        controller.send_once(client)
        assert controller.status()["error"] == "Desconectado"
        fail[0] = False
        leds[0] = {"index": 1, "state": "unknown", "rgb": [255, 255, 0]}
        controller.send_once(client)
        assert controller.status()["connected"]


@pytest.mark.parametrize("code,body", [(302, {}), (400, {}), (200, []),
    (200, {"ok": True, "simulation": True, "applied": 1}),
    (200, {"ok": True, "simulation": False, "applied": 0})])
def test_rejected_or_simulated_commands_are_not_reported_as_applied(code, body):
    controller = LedController(lambda: [{"index": 1}], LedSettings(), mode="hardware", origin="http://leds.test")
    with httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(code, json=body))) as client:
        controller.send_once(client)
    assert not controller.status()["connected"]
    assert controller.status()["error"]


def test_led_delivery_does_not_block_camera_and_stale_images_become_unknown(monitor_root, empty_scene, make_frame):
    clock = [0.0]
    monitor = ParkingMonitor(monitor_root, "http://camera.test", clock=lambda: clock[0])
    monitor.accept_frame(make_frame(empty_scene))
    monitor.detector.states["V01"].state = "free"
    entered, release = threading.Event(), threading.Event()
    payloads = []
    def handle(request):
        payloads.append(json.loads(request.content))
        entered.set()
        assert release.wait(3)
        return httpx.Response(200, json={"ok": True, "simulation": False, "applied": 10})
    controller = LedController(monitor.led_payload, LedSettings(), mode="hardware", origin="http://leds.test",
                               transport=httpx.MockTransport(handle))
    controller.start()
    try:
        assert entered.wait(3)
        # Essa operação usa o lock da câmera enquanto a requisição LED está bloqueada.
        monitor.accept_frame(make_frame(empty_scene))
        assert monitor.frame_sequence == 2
        clock[0] = 6
        assert all(item["state"] == "unknown" for item in monitor.led_payload())
    finally:
        release.set()
        controller.stop()
    assert controller.thread is not None and not controller.thread.is_alive()


def test_hardware_requires_an_origin_and_valid_timing(tmp_path):
    config = tmp_path / ".env"
    config.write_text("ESP32_BASE_URL=http://camera.test\nLED_MODE=hardware\n", encoding="utf-8")
    with pytest.raises(ValidationError):
        NetworkSettings(_env_file=config)
    with pytest.raises(ValueError):
        LedController(lambda: [], LedSettings(), mode="hardware")
    with pytest.raises(ValidationError):
        LedSettings(heartbeat_seconds=4, request_timeout_seconds=1, command_timeout_seconds=5)
