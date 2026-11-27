"""Entrega de estados ao ESP8266, independente da aquisição da câmera."""

import threading
from datetime import UTC, datetime
from time import monotonic
from typing import Literal

import httpx
from pydantic import BaseModel, Field, model_validator

from parking_monitor.settings import CameraSettings


class LedSettings(BaseModel):
    command_path: str = "/leds"
    heartbeat_seconds: float = Field(default=2, gt=0, allow_inf_nan=False)
    command_timeout_seconds: float = Field(default=5, gt=0, allow_inf_nan=False)
    request_timeout_seconds: float = Field(default=1, gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def validate_timing(self):
        CameraSettings(capture_path=self.command_path)
        if self.heartbeat_seconds + self.request_timeout_seconds >= self.command_timeout_seconds:
            raise ValueError("Heartbeat e timeout de rede devem caber no prazo dos LEDs.")
        return self


class LedController:
    def __init__(self, snapshot, settings: LedSettings, *, mode: Literal["simulation", "hardware"] = "simulation",
                 origin: str | None = None, transport=None, clock=monotonic):
        if mode not in ("simulation", "hardware"):
            raise ValueError("Modo dos LEDs inválido.")
        if mode == "hardware" and not origin:
            raise ValueError("Configure LED_BASE_URL para ativar LEDs reais.")
        self.snapshot = snapshot
        self.settings = settings
        self.mode = mode
        self.origin = origin.rstrip("/") if origin else None
        self.transport = transport
        self.clock = clock
        self.wake = threading.Event()
        self.stopped = threading.Event()
        self.lock = threading.Lock()
        self.thread = None
        self.last_success = None
        self.last_success_at = None
        self.error = "Aguardando comunicação com o ESP8266." if mode == "hardware" else None

    def start(self):
        if self.mode == "simulation" or (self.thread and self.thread.is_alive()):
            return
        self.stopped.clear()
        self.thread = threading.Thread(target=self._run, name="parking-leds", daemon=True)
        self.thread.start()

    def notify(self):
        self.wake.set()

    def stop(self):
        self.stopped.set()
        self.wake.set()
        if self.thread:
            self.thread.join(timeout=self.settings.request_timeout_seconds * 4 + 1)
        # Ao encerrar ou perder o computador, o firmware aplica unknown pelo watchdog.

    def status(self):
        with self.lock:
            connected = (
                self.mode == "hardware" and self.error is None and self.last_success is not None
                and self.clock() - self.last_success < self.settings.command_timeout_seconds
            )
            return {"mode": self.mode, "connected": connected, "url": self.origin,
                    "error": self.error, "last_success_at": self.last_success_at}

    def send_once(self, client):
        if self.mode == "simulation":
            return
        try:
            leds = self.snapshot()
            response = client.post(self.origin + self.settings.command_path,
                                   json={"schema_version": 1, "leds": leds})
            if response.status_code != 200:
                raise ValueError(f"ESP8266 recusou os estados (HTTP {response.status_code}).")
            acknowledgement = response.json()
            if not isinstance(acknowledgement, dict) or acknowledgement.get("ok") is not True:
                raise ValueError("ESP8266 não confirmou a aplicação dos estados.")
            if acknowledgement.get("simulation") is not False:
                raise ValueError("O firmware do ESP8266 ainda está em simulação.")
            if acknowledgement.get("applied") != len(leds):
                raise ValueError("ESP8266 confirmou uma quantidade diferente de LEDs.")
            with self.lock:
                self.error = None
                self.last_success = self.clock()
                self.last_success_at = datetime.now(UTC).isoformat()
        except (httpx.HTTPError, ValueError) as error:
            with self.lock:
                self.error = str(error) or "Falha de comunicação com o ESP8266."

    def _run(self):
        with httpx.Client(timeout=self.settings.request_timeout_seconds,
                          follow_redirects=False, trust_env=False, transport=self.transport) as client:
            while not self.stopped.is_set():
                self.wake.clear()
                self.send_once(client)
                self.wake.wait(self.settings.heartbeat_seconds)
                # Evita rajadas de requisições em sequências de mudanças muito rápidas.
                self.stopped.wait(0.05)
