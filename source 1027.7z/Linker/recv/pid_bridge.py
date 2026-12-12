"""Loopback control endpoint hosted inside the existing Linker process.

The Linker socket remains the sole owner of UDP 5530. The endpoint is local
only and refuses writes until Kp/Ki bounds and the live v2 stream are ready.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import threading

from pid_transaction import PID_NAMES, PIDTransaction, TransactionError, validate_policy
from map_parser import Map_parser


ROOT = Path(__file__).resolve().parents[3]
POLICY_PATH = ROOT / "integration" / "dsh" / "pid_proposal_policy.json"
BRIDGE_PORT = 11038


class LinkerPidBridge:
    def __init__(self, panel, *, port=BRIDGE_PORT, policy_path=POLICY_PATH):
        self.panel = panel
        self.policy_path = Path(policy_path)
        self.report_path = self.policy_path.with_name("last_pid_write.json")
        try:
            self.last_transaction = json.loads(self.report_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.last_transaction = None
        self.lock = threading.Lock()
        self.httpd = None
        self.error = None
        handler = self._handler_class()
        try:
            self.httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
        except OSError as exc:
            self.error = f"PID bridge could not bind loopback port {port}: {exc}"
            return
        self.httpd.daemon_threads = True
        self.thread = threading.Thread(target=self.httpd.serve_forever,
                                       name="linker-pid-bridge", daemon=True)
        self.thread.start()

    def close(self):
        if self.httpd is not None:
            self.httpd.shutdown()
            self.httpd.server_close()

    def _load_policy(self):
        return json.loads(self.policy_path.read_text(encoding="utf-8"))

    def _map_addresses(self):
        path = self.panel.map_parser.map_path
        if not path or not os.path.isfile(path):
            raise ValueError("Configured CPU1 map is missing")
        parser = Map_parser()
        parser.set_map_path(path)
        parser.parse_map()
        names = set(PID_NAMES) | {"control_flag", "capture_id", "amb_pair_toggle_request"}
        addresses = {name: parser.dict_map.get(name) for name in names}
        if any(not isinstance(address, int) or address <= 0 for address in addresses.values()):
            raise ValueError("Configured CPU1 map lacks capture-v2/PID symbols")
        return addresses

    def status(self):
        return {**self._status(), "last_transaction": self.last_transaction}

    def _status(self):
        panel = self.panel
        if self.error:
            return {"ready": False, "reason": self.error}
        if self.lock.locked():
            return {"ready": False, "reason": "PID transaction in progress"}
        socket = getattr(panel, "thread_socket", None)
        publisher = getattr(panel, "thread_publisher", None)
        if getattr(panel, "is_com_reload", True) or socket is None or not socket.is_alive():
            return {"ready": False, "reason": "Linker UDP receiver is not running"}
        if not getattr(publisher, "protocol_v2_verified", False) or not socket.received_packets:
            return {"ready": False, "reason": "Current DSP capture protocol v2 not verified"}
        try:
            policy = self._load_policy()
            validate_policy(policy)
            self._map_addresses()
            variable_names = {item.show_name for item in panel.variable_parser.get_variables()}
            if not set(PID_NAMES).issubset(variable_names) or "control_flag.all" not in variable_names:
                raise ValueError("Linker variable table lacks four-axis PID or control_flag")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return {"ready": False, "reason": str(exc)}
        return {"ready": True, "reason": "Kp/Ki bounds and live Linker v2 are ready",
                "map_path": os.path.abspath(panel.map_parser.map_path),
                "linker_pid": os.getpid()}

    def apply(self, request):
        if not isinstance(request, dict) or request.get("operator_confirmed") is not True:
            raise TransactionError("Operator confirmation is required")
        if not self.lock.acquire(blocking=False):
            raise TransactionError("Another PID transaction is in progress")
        panel = self.panel
        panel.pid_transaction_active.set()
        try:
            # Recheck the state immediately before issuing any command.
            socket = getattr(panel, "thread_socket", None)
            if getattr(panel, "is_com_reload", True) or socket is None or not socket.is_alive() or not socket.received_packets or not getattr(
                getattr(panel, "thread_publisher", None), "protocol_v2_verified", False
            ):
                raise TransactionError("Linker v2 stream is not available")
            policy = self._load_policy()
            validate_policy(policy)
            addresses = self._map_addresses()
            variable_names = {item.show_name for item in panel.variable_parser.get_variables()}
            if not set(PID_NAMES).issubset(variable_names) or "control_flag.all" not in variable_names:
                raise TransactionError("Linker variable table lacks four-axis PID or control_flag")
            transaction = PIDTransaction(socket.exchange_variable, addresses, policy)
            result = transaction.apply(request.get("suggested_pid"))
            self._remember(result)
            return result
        except TransactionError as exc:
            self._remember(exc.report, str(exc))
            raise
        except (OSError, ValueError, KeyError, TypeError) as exc:
            error = f"PID request rejected: {exc}"
            report = {"status": "rejected", "error": error}
            self._remember(report, error)
            raise TransactionError(error, report) from exc
        finally:
            panel.pid_transaction_active.clear()
            self.lock.release()

    def _remember(self, report, error=None):
        report["recorded_at_utc"] = datetime.now(timezone.utc).isoformat()
        report["map_path"] = str(self.panel.map_parser.map_path)
        if error:
            report["error"] = error
        self.last_transaction = report
        try:
            temp = self.report_path.with_suffix(".json.tmp")
            temp.write_text(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf-8")
            temp.replace(self.report_path)
        except (OSError, ValueError) as exc:
            report["report_save_error"] = str(exc)

    def readback(self):
        # Only read commands, serialized with manual Linker/PID exchanges.
        if not self.lock.acquire(blocking=False):
            raise TransactionError("Another PID transaction is in progress")
        self.panel.pid_transaction_active.set()
        try:
            socket = self.panel.thread_socket
            if (self.panel.is_com_reload or not socket.is_alive() or not socket.received_packets
                    or not getattr(self.panel.thread_publisher, "protocol_v2_verified", False)):
                raise TransactionError("Linker receiver unavailable")
            return PIDTransaction(socket.exchange_variable, self._map_addresses(), {}).readback()
        finally:
            self.panel.pid_transaction_active.clear()
            self.lock.release()

    def _handler_class(self):
        bridge = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, _format, *_args):
                pass

            def _send(self, code, data):
                body = json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if self.path == "/pid/readback":
                    try:
                        self._send(200, bridge.readback())
                    except Exception as exc:
                        self._send(409, {"verified": False, "error": str(exc)})
                    return
                if self.path != "/pid/status":
                    self._send(404, {"error": "Not found"})
                    return
                self._send(200, bridge.status())

            def do_POST(self):
                if self.path != "/pid/apply":
                    self._send(404, {"error": "Not found"})
                    return
                try:
                    if self.headers.get("Origin") or self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                        raise ValueError("Local JSON client required")
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 8192:
                        raise ValueError("Invalid request length")
                    request = json.loads(self.rfile.read(length).decode("utf-8"))
                    result = bridge.apply(request)
                except TransactionError as exc:
                    self._send(409, {"error": str(exc), "report": exc.report})
                except (ValueError, UnicodeDecodeError) as exc:
                    self._send(400, {"error": str(exc)})
                else:
                    self._send(200, result)

        return Handler
