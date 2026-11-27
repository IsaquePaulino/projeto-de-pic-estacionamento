"""QA da tela de monitor com respostas sintéticas, sem câmera ou LEDs reais."""

import json
import socket
import tempfile
import threading
from pathlib import Path

import uvicorn
from playwright.sync_api import expect, sync_playwright

from parking_monitor.app import create_app
from parking_monitor.monitor import ParkingMonitor

ROOT = Path(__file__).resolve().parents[1]


def main():
    artifacts = ROOT / "data/qa"
    artifacts.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="parking-display-") as directory:
        root = Path(directory)
        (root / "config").mkdir()
        for name in ["system.json", "parking.json"]:
            (root / "config" / name).write_bytes((ROOT / "config" / name).read_bytes())
        monitor = ParkingMonitor(root, "http://fonte-sintetica.test")
        application = create_app(monitor, start_acquisition=False)
        payload = monitor.status()
        payload.update(camera_online=True, reference_ready=True, analysis_enabled=True,
                       led_mode="hardware", led_transport={"connected": True})
        states = ["free", "occupied", "free", "unknown", "occupied", "free", "occupied", "unknown", "occupied", "occupied"]
        for spot, state in zip(payload["spots"], states, strict=True):
            spot["state"] = state
        offline = [False]
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(application, log_level="warning", access_log=False))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel="chrome", headless=True)
                page = browser.new_page(viewport={"width": 1920, "height": 1080})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                def status_response(route):
                    if offline[0]:
                        route.fulfill(status=503, json={"detail": "Falha sintética de conexão"})
                    else:
                        route.fulfill(json=payload)
                page.route("**/api/status", status_response)
                page.goto(f"http://127.0.0.1:{port}/monitor", wait_until="domcontentloaded")
                expect(page.locator("#free-count")).to_have_text("3")
                expect(page.locator("#occupied-count")).to_have_text("5")
                expect(page.locator("#unknown-count")).to_have_text("2")
                expect(page.locator("#parking-map .slot")).to_have_count(10)
                expect(page.locator("#parking-map .slot.free")).to_have_count(3)
                expect(page.locator("#parking-map .slot.occupied")).to_have_count(5)
                assert page.evaluate("document.documentElement.scrollHeight <= innerHeight + 1")
                page.screenshot(path=str(artifacts / "monitor-desktop-sintetico.png"), full_page=True)
                page.set_viewport_size({"width": 1366, "height": 768})
                assert page.evaluate("document.documentElement.scrollHeight <= innerHeight + 1")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                payload["spots"][0]["state"] = "occupied"
                expect(page.locator("#free-count")).to_have_text("2")
                expect(page.locator('[data-spot="V01"]')).to_have_attribute("aria-label", "Vaga 01: Ocupada")
                payload["camera_online"] = False
                expect(page.locator("#connection-label")).to_have_text("Câmera sem sinal")
                expect(page.locator("#parking-map .slot.unknown")).to_have_count(10)
                expect(page.locator("#free-count")).to_have_text("—")
                payload["camera_online"] = True
                payload["reference_ready"] = False
                expect(page.locator("#guidance")).to_contain_text("Capture a referência")
                expect(page.locator("#parking-map .slot.unknown")).to_have_count(10)
                payload["reference_ready"] = True
                payload["analysis_enabled"] = False
                expect(page.locator("#guidance")).to_contain_text("Ative a análise")
                payload["analysis_enabled"] = True
                offline[0] = True
                expect(page.locator("#connection-label")).to_have_text("Sistema desconectado")
                expect(page.locator("#parking-map .slot.unknown")).to_have_count(10)
                expect(page.locator("#led-connection")).to_have_text("Sinalização sem confirmação")
                offline[0] = False
                expect(page.locator("#free-count")).to_have_text("2")
                page.set_viewport_size({"width": 390, "height": 844})
                expect(page.locator("#compact-spots")).to_be_visible()
                expect(page.locator(".compact-spot")).to_have_count(10)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
                page.screenshot(path=str(artifacts / "monitor-mobile-sintetico.png"), full_page=True)
                page.locator("#fullscreen").click()
                page.wait_for_function("document.fullscreenElement !== null")
                page.locator("#fullscreen").click()
                page.wait_for_function("document.fullscreenElement === null")
                offline[0] = True
                page.reload(wait_until="domcontentloaded")
                expect(page.locator("#availability-title")).to_have_text("Aguardando conexão")
                offline[0] = False
                expect(page.locator("#free-count")).to_have_text("2")
                assert not errors, errors
                browser.close()
            print("OK: vagas, contadores, atualização, perda de câmera, referência, análise, reconexão e tela cheia.")
            print("OK: monitor 1920x1080 e 1366x768 sem rolagem; celular sem overflow.")
            print("Dados sintéticos de QA; não comprovam detecção física.")
        finally:
            server.should_exit = True
            thread.join(timeout=8)
            listener.close()
            if thread.is_alive():
                raise RuntimeError("Servidor de QA não encerrou.")


if __name__ == "__main__":
    main()
