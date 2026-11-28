"""DSP data adapter with simulated and read-only UDP telemetry modes."""

import atexit
from collections import deque
import json
import logging
import math
import socket
import struct
import threading
import time
from datetime import datetime, timezone
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_DIR / "config.json"
LOG_PATH = PROJECT_DIR / "logs" / "dsp_service.log"
UDP_LOGGER = logging.getLogger("dsp_mcp_service.udp")
_udp_logger_lock = threading.Lock()
SCOPE_SAMPLE_WINDOW_CAPACITY = 50_000


def _configure_udp_logger() -> logging.Logger:
    with _udp_logger_lock:
        UDP_LOGGER.setLevel(logging.INFO)
        UDP_LOGGER.propagate = False
        if not any(getattr(handler, "_dsp_udp_handler", False) for handler in UDP_LOGGER.handlers):
            LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
            handler._dsp_udp_handler = True
            handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
            UDP_LOGGER.addHandler(handler)
        return UDP_LOGGER

def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_config() -> dict:
    """Load and validate the single project configuration file."""
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as file:
            config = json.load(file)
    except FileNotFoundError as error:
        raise RuntimeError("Configuration file config.json was not found") from error
    except json.JSONDecodeError as error:
        raise RuntimeError(f"config.json is invalid JSON: {error}") from error

    required = ("device_name", "sampling_rate_hz", "mode")
    missing = [key for key in required if key not in config]
    if missing:
        raise RuntimeError(f"config.json is missing: {', '.join(missing)}")
    if config["mode"] not in ("simulated", "udp"):
        raise RuntimeError("config.json mode must be 'simulated' or 'udp'")
    return config


class UdpTelemetryReceiver:
    """Persistent, receive-only listener for the Linker periodic UDP stream."""

    def __init__(self, config: dict):
        settings = config.get("dsp_udp", {})
        self.device_ip = settings["device_ip"]
        self.device_port = int(settings["device_port"])
        self.bind_ip = settings["bind_ip"]
        self.bind_port = int(settings["bind_port"])
        self.sync_bytes = int(settings["sync_bytes"])
        self.tail_bytes = int(settings["tail_bytes"])
        self.sample_count = int(settings["sample_count"])
        self.sample_bytes = int(settings["sample_bytes"])
        self.sample_format = settings["sample_data_format"]
        self.sample_fields = tuple(settings["sample_fields"])
        self.sample_struct = struct.Struct(self.sample_format)
        self.stale_after_seconds = float(settings["stale_after_seconds"])
        self.packet_bytes = self.sync_bytes + self.tail_bytes
        self.transport = "udp"

        if not self.sample_format.startswith("<"):
            raise RuntimeError("sample_data_format must use the Linker little-endian '<' prefix")
        if len(self.sample_fields) != len(self.sample_struct.unpack(bytes(self.sample_struct.size))):
            raise RuntimeError("sample_fields length does not match sample_data_format")
        if self.sample_bytes < self.sample_struct.size:
            raise RuntimeError("dsp_udp.sample_bytes is too small for the configured fields")
        if self.sync_bytes != self.sample_count * self.sample_bytes:
            raise RuntimeError("sync_bytes must equal sample_count * sample_bytes")
        if self.packet_bytes <= 0 or self.stale_after_seconds <= 0:
            raise RuntimeError("UDP packet length and stale_after_seconds must be positive")

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._latest = None
        self._scope_sample_window = deque(maxlen=SCOPE_SAMPLE_WINDOW_CAPACITY)
        # Parallel host-receive metadata, used only by the new analysis path.
        # Preserve the existing Scope window and its public response shape.
        self._scope_receive_metadata = deque(maxlen=SCOPE_SAMPLE_WINDOW_CAPACITY)
        self._datagrams_received = 0
        self._valid_packets = 0
        self._invalid_packets = 0
        self._last_error_reason = None
        self._socket_error = None
        self._socket_error_kind = None
        self._socket_bound = False
        self._started = False
        self._stopped = False
        self._started_monotonic = None
        self._socket = None
        self._thread = None
        self._last_logged_state = None
        self._last_logged_counters = None
        self._last_log_monotonic = None

    @staticmethod
    def parse_packet(packet: bytes, sample_count: int, sample_bytes: int,
                     sync_bytes: int, tail_bytes: int, sample_struct: struct.Struct,
                     sample_fields: tuple[str, ...]) -> dict:
        """Validate and unpack sample rows, skipping each row's unused padding."""
        expected_length = sync_bytes + tail_bytes
        if len(packet) != expected_length:
            raise ValueError(f"invalid packet length: got {len(packet)}, expected {expected_length}")
        if sync_bytes != sample_count * sample_bytes:
            raise ValueError("sync area does not match sample_count * sample_bytes")
        if sample_bytes < sample_struct.size:
            raise ValueError("sample row is shorter than its defined telemetry fields")
        if tail_bytes != 32:
            raise ValueError("the configured Linker feedback tail must be 32 bytes")

        samples = []
        for index in range(sample_count):
            offset = index * sample_bytes
            values = sample_struct.unpack_from(packet, offset)
            if not all(math.isfinite(value) for value in values[1:]):
                raise ValueError(f"sample {index} contains a non-finite float")
            samples.append(dict(zip(sample_fields, values)))

        feedback_id = struct.unpack_from("<h", packet, sync_bytes)[0]
        return {"samples": samples, "feedback_id": feedback_id}

    def scope_sample_window(
        self,
        fields: list[str],
        max_samples: int = 5000,
    ) -> dict:
        """Return a bounded columnar view of recently accepted real UDP samples."""
        if type(max_samples) is not int or not 1 <= max_samples <= SCOPE_SAMPLE_WINDOW_CAPACITY:
            raise ValueError(
                f"max_samples must be between 1 and {SCOPE_SAMPLE_WINDOW_CAPACITY}"
            )
        if not isinstance(fields, (list, tuple)) or not fields:
            raise ValueError("fields must be a non-empty list of telemetry field names")
        unknown = set(fields) - set(self.sample_fields)
        if unknown:
            raise ValueError(f"Unknown telemetry field(s): {', '.join(sorted(unknown))}")

        indices = [self.sample_fields.index(field) for field in fields]
        with self._lock:
            rows = list(self._scope_sample_window)[-max_samples:]
        return {
            "sample_count": len(rows),
            "fields": list(fields),
            "columns": {
                field: [row[index] for row in rows]
                for field, index in zip(fields, indices)
            },
        }

    def start(self) -> None:
        with self._lock:
            if self._started or self._stopped:
                return
            self._started = True
            self._started_monotonic = time.monotonic()
            self._thread = threading.Thread(
                target=self._receive_loop,
                name="dsp-udp-receiver",
                daemon=True,
            )
            self._thread.start()

        _configure_udp_logger().info(
            "Telemetry receiver start requested; transport=%s endpoint=%s:%d expected_peer=%s:%d packet_bytes=%d",
            self.transport, self.bind_ip, self.bind_port,
            self.device_ip, self.device_port, self.packet_bytes,
        )
        self._log_diagnostics_if_due(force=True)

    def analysis_window(self, max_samples: int = 2048) -> dict:
        """Atomically capture only host-fresh samples, without sending UDP data."""
        if type(max_samples) is not int or not 32 <= max_samples <= 5000:
            raise ValueError("max_samples must be an integer between 32 and 5000")
        with self._lock:
            now = time.monotonic()
            diagnostic = self._diagnostics_locked(now)
            if diagnostic["state"] != "valid_data_fresh":
                return {"status": "error", "state": diagnostic["state"],
                        "error": "No fresh valid UDP waveform is available", "data": None}
            rows = list(self._scope_sample_window)[-max_samples:]
            metadata = list(self._scope_receive_metadata)[-max_samples:]
            if len(rows) != len(metadata):
                return {"status": "error", "state": "metadata_unavailable",
                        "error": "Waveform receive metadata is incomplete", "data": None}
            fresh = [(row, meta) for row, meta in zip(rows, metadata)
                     if 0 <= now - meta[0] <= self.stale_after_seconds]
        if len(fresh) < 32:
            return {"status": "error", "state": "insufficient_samples",
                    "error": f"Need at least 32 host-fresh samples; have {len(fresh)}", "data": None}
        return {
            "status": "success", "state": "valid_data_fresh",
            "sample_count": len(fresh),
            "columns": {name: [row[i] for row, _ in fresh]
                        for i, name in enumerate(self.sample_fields)
                        if name in ("pwm_cnt", "disp_x1", "disp_y1", "disp_x2", "disp_y2", "disp_z")},
            "first_host_received_at": fresh[0][1][1],
            "last_host_received_at": fresh[-1][1][1],
            "oldest_host_age_seconds": now - fresh[0][1][0],
            "newest_host_age_seconds": now - fresh[-1][1][0],
            "host_freshness_limit_seconds": self.stale_after_seconds,
            "valid_packets_at_capture": diagnostic["valid_packets"],
        }

    def _diagnostics_locked(self, now: float) -> dict:
        latest = self._latest
        age = None if latest is None else max(0.0, now - latest["received_monotonic"])
        if self._stopped or self._stop_event.is_set():
            state = "stopped"
        elif not self._started:
            state = "receiver_not_started"
        elif self._socket_error is not None:
            state = self._socket_error_kind or "socket_error"
        elif not self._socket_bound:
            state = "binding"
        elif latest is not None:
            state = "valid_data_stale" if age > self.stale_after_seconds else "valid_data_fresh"
        elif self._datagrams_received and self._invalid_packets == self._datagrams_received:
            state = "invalid_packets_only"
        elif now - self._started_monotonic > self.stale_after_seconds:
            state = "receive_timeout"
        else:
            state = "bound_waiting_for_data"

        return {
            "state": state,
            "transport": self.transport,
            "receiver_started": self._started,
            "socket_bound": self._socket_bound,
            "bind_ip": self.bind_ip,
            "bind_port": self.bind_port,
            "expected_device_ip": self.device_ip,
            "expected_device_port": self.device_port,
            "datagrams_received": self._datagrams_received,
            "valid_packets": self._valid_packets,
            "invalid_packets": self._invalid_packets,
            "last_valid_data_at": None if latest is None else latest["received_at"],
            "age_seconds": age,
            "last_error_reason": self._last_error_reason or self._socket_error,
        }

    def diagnostics(self) -> dict:
        with self._lock:
            return self._diagnostics_locked(time.monotonic())

    def _log_diagnostics_if_due(self, force: bool = False) -> None:
        now = time.monotonic()
        with self._lock:
            diagnostic = self._diagnostics_locked(now)
            counters = (
                diagnostic["datagrams_received"],
                diagnostic["valid_packets"],
                diagnostic["invalid_packets"],
            )
            state_changed = diagnostic["state"] != self._last_logged_state
            counters_changed = counters != self._last_logged_counters
            interval_elapsed = (
                self._last_log_monotonic is None
                or now - self._last_log_monotonic >= 60.0
            )
            should_log = force or state_changed or (counters_changed and interval_elapsed)
            if should_log:
                self._last_logged_state = diagnostic["state"]
                self._last_logged_counters = counters
                self._last_log_monotonic = now

        if should_log:
            logger = _configure_udp_logger()
            log_method = logger.error if diagnostic["state"] in (
                "socket_bind_failed", "receive_error", "invalid_packets_only"
            ) else logger.info
            log_method(
                "Telemetry receiver transport=%s state=%s bound=%s endpoint=%s:%s datagrams=%d valid=%d invalid=%d "
                "last_valid_at=%s age_seconds=%s last_error=%s",
                diagnostic["transport"], diagnostic["state"], diagnostic["socket_bound"],
                diagnostic["bind_ip"], diagnostic["bind_port"],
                diagnostic["datagrams_received"], diagnostic["valid_packets"],
                diagnostic["invalid_packets"], diagnostic["last_valid_data_at"],
                diagnostic["age_seconds"], diagnostic["last_error_reason"],
            )

    def _reject_datagram(self, reason: str) -> None:
        with self._lock:
            self._invalid_packets += 1
            self._last_error_reason = reason
        self._log_diagnostics_if_due()

    def _handle_datagram(self, packet: bytes, address: tuple[str, int]) -> bool:
        with self._lock:
            self._datagrams_received += 1

        if address[0] != self.device_ip or address[1] != self.device_port:
            self._reject_datagram(
                f"source {address[0]}:{address[1]} does not match "
                f"configured device {self.device_ip}:{self.device_port}"
            )
            return False

        try:
            parsed = self.parse_packet(
                packet,
                self.sample_count,
                self.sample_bytes,
                self.sync_bytes,
                self.tail_bytes,
                self.sample_struct,
                self.sample_fields,
            )
        except (ValueError, struct.error) as error:
            self._reject_datagram(str(error))
            return False

        received_at = _utc_now()
        received_monotonic = time.monotonic()
        sample_rows = [
            tuple(sample[field] for field in self.sample_fields)
            for sample in parsed["samples"]
        ]
        with self._lock:
            self._valid_packets += 1
            self._scope_sample_window.extend(sample_rows)
            self._scope_receive_metadata.extend(
                [(received_monotonic, received_at)] * len(sample_rows)
            )
            self._latest = {
                **parsed,
                "received_at": received_at,
                "received_monotonic": received_monotonic,
                "source_ip": address[0],
                "source_port": address[1],
                "packet_bytes": len(packet),
            }
        self._log_diagnostics_if_due()
        return True

    def _receive_loop(self) -> None:
        udp_socket = None
        try:
            udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            with self._lock:
                self._socket = udp_socket
            udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 * 1024 * 1024)
            udp_socket.bind((self.bind_ip, self.bind_port))
            udp_socket.settimeout(1.0)
            with self._lock:
                self._socket_bound = True
            self._log_diagnostics_if_due()

            while not self._stop_event.is_set():
                try:
                    packet, address = udp_socket.recvfrom(self.packet_bytes + 1)
                except socket.timeout:
                    self._log_diagnostics_if_due()
                    continue
                except OSError as error:
                    if self._stop_event.is_set():
                        break
                    with self._lock:
                        self._socket_error = f"UDP receive failed: {error}"
                        self._socket_error_kind = "receive_error"
                        self._last_error_reason = self._socket_error
                    self._log_diagnostics_if_due()
                    return

                self._handle_datagram(packet, address)
        except OSError as error:
            with self._lock:
                self._socket_error = f"Unable to bind UDP receiver at {self.bind_ip}:{self.bind_port}: {error}"
                self._socket_error_kind = "socket_bind_failed"
                self._last_error_reason = self._socket_error
            self._log_diagnostics_if_due()
        finally:
            with self._lock:
                self._socket_bound = False
                self._socket = None
                if self._stop_event.is_set():
                    self._stopped = True
            self._log_diagnostics_if_due()
            if udp_socket is not None:
                try:
                    udp_socket.close()
                except OSError:
                    pass

    def stop(self, timeout: float = 2.0) -> None:
        with self._lock:
            if self._stopped:
                return
            if not self._started:
                self._stopped = True
                return
            self._stop_event.set()
            udp_socket = self._socket
            thread = self._thread
        if udp_socket is not None:
            try:
                udp_socket.close()
            except OSError:
                pass
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=max(0.0, timeout))
        with self._lock:
            self._stopped = True
            self._socket_bound = False
        self._log_diagnostics_if_due()

    def snapshot(self, start: bool = True) -> dict:
        if start:
            self.start()
        now = time.monotonic()
        with self._lock:
            diagnostic = self._diagnostics_locked(now)
            latest = self._latest
            socket_error = self._socket_error
        self._log_diagnostics_if_due()

        result = {
            "status": "success" if diagnostic["state"] == "valid_data_fresh" else "error",
            **diagnostic,
        }
        if diagnostic["state"] == "valid_data_fresh":
            result["data"] = latest
        elif diagnostic["state"] == "valid_data_stale" and latest is not None:
            result["error"] = f"Latest valid telemetry is stale ({diagnostic['age_seconds']:.3f}s old)"
        elif diagnostic["state"] == "receive_timeout":
            result["error"] = f"No valid UDP telemetry arrived within {self.stale_after_seconds:.3f}s"
        elif diagnostic["state"] == "invalid_packets_only":
            result["error"] = diagnostic["last_error_reason"] or "All received UDP datagrams were rejected"
        elif diagnostic["state"] in ("socket_bind_failed", "receive_error"):
            result["error"] = socket_error
        elif diagnostic["state"] == "receiver_not_started":
            result["error"] = "UDP receiver has not been started"
        elif diagnostic["state"] == "stopped":
            result["error"] = "UDP receiver has been stopped"
        elif diagnostic["state"] == "binding":
            result["error"] = "UDP receiver is starting and has not bound its socket yet"
        else:
            result["error"] = "UDP socket is bound; waiting for the first valid telemetry packet"
        return result


class LinkerTelemetryReceiver(UdpTelemetryReceiver):
    """Read Linker's existing local PUB stream without opening UDP 5530."""

    def __init__(self, config: dict):
        super().__init__(config)
        self.transport = "linker_zmq"
        self.linker_port = int(config["dsp_udp"].get("linker_port", 11037))
        if not 1 <= self.linker_port <= 65535:
            raise ValueError("linker_port must be between 1 and 65535")
        self.bind_ip = "127.0.0.1"
        self.bind_port = self.linker_port

    def _handle_linker_columns(self, columns: dict) -> bool:
        with self._lock:
            self._datagrams_received += 1  # One Linker publication, not one UDP datagram.
        if not isinstance(columns, dict):
            self._reject_datagram("Linker publication is not a column dictionary")
            return False
        time_name = "pwm_cnt" if "pwm_cnt" in columns else "time"
        try:
            names = [time_name if field == "pwm_cnt" else field
                     for field in self.sample_fields]
            lengths = {len(columns[name]) for name in names}
            if len(lengths) != 1 or not lengths or next(iter(lengths)) == 0:
                raise ValueError("Linker columns have unequal or zero lengths")
            samples = []
            for row in zip(*(columns[name] for name in names)):
                if not all(math.isfinite(float(value)) for value in row):
                    raise ValueError("Linker publication contains non-finite telemetry")
                tick = float(row[0])
                if not 0 <= tick <= 0xFFFFFFFF or int(tick) != tick:
                    raise ValueError("Linker publication has invalid pwm_cnt")
                samples.append(dict(zip(self.sample_fields, (int(tick), *map(float, row[1:])))))
        except (KeyError, TypeError, ValueError, OverflowError) as error:
            self._reject_datagram(f"invalid Linker publication: {error}")
            return False

        received_at = _utc_now()
        received_monotonic = time.monotonic()
        sample_rows = [tuple(sample[field] for field in self.sample_fields)
                       for sample in samples]
        with self._lock:
            self._valid_packets += 1
            self._scope_sample_window.extend(sample_rows)
            self._scope_receive_metadata.extend(
                [(received_monotonic, received_at)] * len(sample_rows)
            )
            self._latest = {
                "samples": samples,
                "feedback_id": None,
                "received_at": received_at,
                "received_monotonic": received_monotonic,
                "source_ip": "127.0.0.1",
                "source_port": self.linker_port,
                "packet_bytes": None,
            }
        self._log_diagnostics_if_due()
        return True

    def _receive_loop(self) -> None:
        context = None
        subscriber = None
        try:
            import zmq
            context = zmq.Context()
            subscriber = context.socket(zmq.SUB)
            subscriber.setsockopt(zmq.SUBSCRIBE, b"")
            subscriber.setsockopt(zmq.RCVTIMEO, 500)
            subscriber.connect(f"tcp://localhost:{self.linker_port}")
            with self._lock:
                self._socket_bound = True
            self._log_diagnostics_if_due()
            while not self._stop_event.is_set():
                try:
                    columns = subscriber.recv_pyobj()
                except zmq.Again:
                    self._log_diagnostics_if_due()
                    continue
                self._handle_linker_columns(columns)
        except Exception as error:
            with self._lock:
                self._socket_error = f"Linker subscriber failed: {error}"
                self._socket_error_kind = "receive_error"
                self._last_error_reason = self._socket_error
            self._log_diagnostics_if_due()
        finally:
            with self._lock:
                self._socket_bound = False
                if self._stop_event.is_set():
                    self._stopped = True
            self._log_diagnostics_if_due()
            if subscriber is not None:
                subscriber.close(0)
            if context is not None:
                context.term()

    def snapshot(self, start: bool = True) -> dict:
        result = super().snapshot(start=start)
        result["transport"] = "linker_zmq"
        if "error" in result:
            result["error"] = result["error"].replace("UDP", "Linker")
        return result


_receiver_lock = threading.Lock()
_receiver = None
_receiver_config_signature = None


def _get_udp_receiver(config: dict) -> UdpTelemetryReceiver:
    global _receiver, _receiver_config_signature
    settings = config.get("dsp_udp", {})
    signature = json.dumps(settings, sort_keys=True)
    with _receiver_lock:
        if _receiver is None or signature != _receiver_config_signature:
            old_receiver = _receiver
            receiver_class = (LinkerTelemetryReceiver if settings.get("transport") == "linker_zmq"
                              else UdpTelemetryReceiver)
            _receiver = receiver_class(config)
            _receiver_config_signature = signature
            if old_receiver is not None:
                old_receiver.stop()
        return _receiver


def stop_udp_receiver() -> None:
    """Stop the process-wide UDP receiver and release its bound socket."""
    with _receiver_lock:
        receiver = _receiver
    if receiver is not None:
        receiver.stop()


def start_udp_receiver_if_configured() -> None:
    """Start the persistent listener during MCP server startup in UDP mode."""
    try:
        config = load_config()
        if config["mode"] == "udp":
            _get_udp_receiver(config).start()
    except (OSError, KeyError, TypeError, ValueError, RuntimeError) as error:
        _configure_udp_logger().error("UDP receiver startup could not be configured: %s", error)


atexit.register(stop_udp_receiver)


def _source(config: dict) -> str:
    return "dsp_udp" if config["mode"] == "udp" else "simulated_config"


def _udp_snapshot(config: dict) -> dict:
    try:
        return _get_udp_receiver(config).snapshot()
    except (KeyError, TypeError, ValueError, RuntimeError) as error:
        return {"status": "error", "error": f"Invalid UDP configuration: {error}", "state": "configuration_error"}


def get_udp_scope_window(fields: list[str], max_samples: int = 5000) -> dict:
    """Read a bounded sample window from the existing UDP receiver cache."""
    config = load_config()
    if config["mode"] != "udp":
        raise RuntimeError("Scope telemetry windows require UDP mode; no simulated waveform is generated")
    receiver = _get_udp_receiver(config)
    return receiver.scope_sample_window(fields, max_samples)


def get_udp_analysis_window(max_samples: int = 2048) -> dict:
    """Read analysis input from the same receiver used by the existing tools."""
    config = load_config()
    if config["mode"] != "udp":
        raise RuntimeError("Waveform analysis requires UDP mode; no simulated fallback")
    receiver = _get_udp_receiver(config)
    receiver.start()
    return receiver.analysis_window(max_samples)


def get_dsp_status() -> dict:
    config = load_config()
    if config["mode"] == "simulated":
        return {
            "device": config["device_name"],
            "connected": True,
            "status": "normal",
            "timestamp": _utc_now(),
            "timestamp_semantics": "MCP adapter response time",
            "simulated": True,
            "source": _source(config),
        }

    snapshot = _udp_snapshot(config)
    connected = snapshot["state"] == "valid_data_fresh"
    return {
        "device": config["device_name"],
        "connected": connected,
        "status": "normal" if connected else snapshot.get("state", "error"),
        "receiver_state": snapshot.get("state", "configuration_error"),
        "transport": snapshot.get("transport", config.get("dsp_udp", {}).get("transport", "udp")),
        "timestamp": snapshot.get("received_at") or snapshot.get("data", {}).get("received_at"),
        "timestamp_semantics": (
            ("host Linker publication receive time" if config.get("dsp_udp", {}).get("transport") == "linker_zmq"
             else "host UDP receive time") + "; firmware packet has no confirmed device timestamp"
            if snapshot.get("received_at") or snapshot.get("data", {}).get("received_at")
            else "no valid telemetry timestamp available"
        ),
        "simulated": False,
        "source": _source(config),
        "error": snapshot.get("error"),
        "age_seconds": snapshot.get("age_seconds"),
        "telemetry": snapshot.get("data"),
        "receiver_started": snapshot.get("receiver_started", False),
        "socket_bound": snapshot.get("socket_bound", False),
        "bind_ip": snapshot.get("bind_ip", config.get("dsp_udp", {}).get("bind_ip")),
        "bind_port": snapshot.get("bind_port", config.get("dsp_udp", {}).get("bind_port")),
        "datagrams_received": snapshot.get("datagrams_received", 0),
        "valid_packets": snapshot.get("valid_packets", 0),
        "invalid_packets": snapshot.get("invalid_packets", 0),
        "last_valid_data_at": snapshot.get("last_valid_data_at"),
        "last_error_reason": snapshot.get("last_error_reason", snapshot.get("error")),
    }


def get_temperature(connected: bool = True) -> dict:
    config = load_config()
    if config["mode"] == "simulated":
        if not connected:
            return {
                "device": config["device_name"], "value": None, "unit": "°C",
                "timestamp": _utc_now(), "status": "error",
                "error": "DSP 设备未连接", "simulated": True,
                "source": _source(config),
            }
        return {
            "device": config["device_name"], "value": config["temperature_c"],
            "unit": "°C", "timestamp": _utc_now(), "status": "success",
            "simulated": True, "source": _source(config),
        }

    snapshot = _udp_snapshot(config)
    if snapshot["status"] != "success":
        return {
            "device": config["device_name"], "value": None, "unit": "°C",
            "timestamp": snapshot.get("received_at"),
            "status": "error", "error": snapshot["error"],
            "state": snapshot.get("state"), "simulated": False,
            "source": _source(config),
        }
    return {
        "device": config["device_name"], "value": None, "unit": "°C",
        "timestamp": snapshot["data"]["received_at"], "status": "error",
        "error": "Temperature is not present in the confirmed UDP telemetry field map",
        "state": "unsupported_field", "simulated": False, "source": _source(config),
    }


def get_simulated_temperature(connected: bool = True) -> dict:
    """Compatibility wrapper for the earlier exercise module."""
    config = load_config()
    if config["mode"] != "simulated":
        return get_temperature(connected)
    if not connected:
        return {
            "device": config["device_name"], "value": None, "unit": "°C",
            "timestamp": _utc_now(), "status": "error",
            "error": "DSP 设备未连接", "simulated": True,
            "source": _source(config),
        }
    return {
        "device": config["device_name"], "value": config["temperature_c"],
        "unit": "°C", "timestamp": _utc_now(), "status": "success",
        "simulated": True, "source": _source(config),
    }


def get_displacement_data() -> dict:
    config = load_config()
    if config["mode"] == "simulated":
        return {
            "values": [0.10, 0.12, 0.11, 0.15, 0.13],
            "unit": "um", "unit_confirmed": False,
            "timestamp": _utc_now(), "timestamp_semantics": "MCP adapter response time",
            "status": "success", "simulated": True, "source": _source(config),
        }

    snapshot = _udp_snapshot(config)
    if snapshot["status"] != "success":
        return {
            "status": "error", "error": snapshot["error"],
            "state": snapshot.get("state"), "simulated": False,
            "source": _source(config),
            "timestamp": snapshot.get("received_at", _utc_now()),
        }
    latest_sample = snapshot["data"]["samples"][-1]
    names = ("disp_x1", "disp_y1", "disp_x2", "disp_y2", "disp_z")
    return {
        "values": {name: latest_sample[name] for name in names},
        "unit": None, "unit_confirmed": False,
        "timestamp": snapshot["data"]["received_at"],
        "timestamp_semantics": (
            "host Linker publication receive time" if config.get("dsp_udp", {}).get("transport") == "linker_zmq"
            else "host UDP receive time; sample time is not encoded in confirmed format"
        ),
        "status": "success", "simulated": False, "source": _source(config),
        "raw_fields": {name: latest_sample[name] for name in names},
    }


def get_recent_logs():
    """Legacy demo helper; MCP read_recent_logs reads local service logs."""
    return ["service started", "simulated device connected", "data read succeeded"]
