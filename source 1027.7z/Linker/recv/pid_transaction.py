"""Four-axis PID transaction over Linker's existing CPU1 variable protocol.

No socket is opened here. ``exchange`` belongs to the single Linker UDP owner.
All addresses must come from the map loaded by that Linker instance.
"""

import math
import struct
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from integration.bearing_capture.pid_policy import phase_from_readback, validate_phase, validate_step, validate_step_limits, phase_bounds


AXES = ("x1", "y1", "x2", "y2")
TERMS = ("P", "I", "D")
PID_NAMES = tuple(f"pid_k{term}_{axis}" for axis in AXES for term in TERMS)
MASK32 = 0xFFFFFFFF
READ_FLAG = 0xAA00


class TransactionError(RuntimeError):
    def __init__(self, message, report=None):
        super().__init__(message)
        self.report = report or {}


def as_float32(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("PID must be a finite number")
    try:
        return struct.unpack("<f", struct.pack("<f", value))[0]
    except (OverflowError, struct.error) as exc:
        raise ValueError("PID is outside float32 range") from exc


def parse_requested_pid(document):
    if not isinstance(document, dict) or set(document) != set(AXES):
        raise ValueError("Exactly x1/y1/x2/y2 are required")
    values = {}
    for axis in AXES:
        row = document[axis]
        if not isinstance(row, dict) or set(row) != {f"K{term.lower()}" for term in TERMS}:
            raise ValueError(f"{axis}: exactly Kp/Ki/Kd are required")
        for term in TERMS:
            values[f"pid_k{term}_{axis}"] = as_float32(row[f"K{term.lower()}"])
    return values


def validate_policy(policy, proposed=None):
    """Require only finite Kp/Ki lower and upper limits for real writes."""
    if not isinstance(policy, dict) or policy.get("mode") == "offline_demo":
        raise ValueError("PID bounds are missing or are an offline demo")
    bounds = policy.get("bounds")
    if not isinstance(bounds, dict):
        raise ValueError("PID bounds are missing")
    for axis in AXES:
        row = bounds.get(axis)
        for term in ("P", "I"):
            name = f"pid_k{term}_{axis}"
            limit = row.get(f"K{term.lower()}") if isinstance(row, dict) else None
            if not isinstance(limit, dict):
                raise ValueError(f"PID bounds lack {axis}.K{term.lower()}")
            numbers = [limit.get(key) for key in ("min", "max")]
            if any(isinstance(v, bool) or not isinstance(v, (int, float))
                   or not math.isfinite(v) for v in numbers):
                raise ValueError(f"PID bounds have invalid {axis}.K{term.lower()} min/max")
            low, high = numbers
            if low > high:
                raise ValueError(f"Invalid {name} bounds")
            if proposed is not None and not low <= proposed[name] <= high:
                raise ValueError(f"Proposed {name} exceeds configured min/max")
    if policy.get("require_kd_bounds"):
        phase_bounds(policy, "adjustment")
    validate_step_limits(policy)


def encode_variable(address, *, value=None, bits=32):
    if not isinstance(address, int) or not 0 < address <= MASK32:
        raise ValueError("Invalid CPU1 map address")
    if bits == 32:
        return struct.pack("<IHIfI", address, bits | (READ_FLAG if value is None else 0),
                           MASK32, 0.0 if value is None else as_float32(value), address)
    if bits == 16 and value is None:
        return struct.pack("<IHHHI", address, bits | READ_FLAG, 0xFFFF, 0, address)
    raise ValueError("Unsupported variable command")


def decode_reply(reply, address, *, bits=32):
    if not isinstance(reply, bytes) or len(reply) < (20 if bits == 32 else 16):
        raise ValueError("Short Linker reply")
    if bits == 32:
        _msg_id, got_addr, got_bits, mask, value, echo = struct.unpack_from("<hIHIfI", reply)
        if got_addr != address or echo != address or got_bits & 0xFF != 32 or mask != MASK32:
            raise ValueError("Linker reply address/type/mask mismatch")
        return value
    _msg_id, got_addr, got_bits, mask, value, echo = struct.unpack_from("<hIHHHI", reply)
    if got_addr != address or echo != address or got_bits & 0xFF != 16 or mask != 0xFFFF:
        raise ValueError("Linker reply address/type/mask mismatch")
    return value


class PIDTransaction:
    def __init__(self, exchange, addresses, policy):
        self.exchange = exchange
        self.addresses = addresses
        self.policy = policy
        if set(PID_NAMES + ("control_flag",)) - set(addresses):
            raise ValueError("Current CPU1 map lacks PID or control_flag symbols")

    def _read(self, name, *, bits=32):
        address = self.addresses[name]
        value = decode_reply(self.exchange(encode_variable(address, bits=bits)), address, bits=bits)
        return as_float32(value) if bits == 32 else value

    def _write(self, name, value):
        address = self.addresses[name]
        echoed = decode_reply(self.exchange(encode_variable(address, value=value)), address)
        if struct.pack("<f", echoed) != struct.pack("<f", value):
            raise ValueError(f"Write acknowledgement mismatch: {name}")

    def _require_disabled(self):
        if self._read("control_flag", bits=16) & 0b11:
            raise ValueError("Radial position loops are enabled; PID write is blocked")

    def readback(self):
        self._require_disabled()
        values = {name: self._read(name) for name in PID_NAMES}
        repeated = {name: self._read(name) for name in PID_NAMES}
        self._require_disabled()
        if any(struct.pack("<f", values[k]) != struct.pack("<f", repeated[k]) for k in PID_NAMES):
            raise ValueError("PID changed while reading the 12-field snapshot")
        return {"verified": True, "pid": values, "phase": phase_from_readback(values)}

    def apply(self, document):
        proposed = parse_requested_pid(document)
        report = {"status": "preflight", "attempted": [], "written": [],
                  "requested": proposed, "checks": {}, "readback": {}, "rollback": {}}
        try:
            validate_policy(self.policy)
            self._require_disabled()
            baseline = self.readback()["pid"]
            report["before"] = baseline
            report["phase"] = phase_from_readback(baseline)
            report["changes"] = validate_step(self.policy, proposed, baseline)
        except (ValueError, TimeoutError, OSError) as exc:
            raise TransactionError(f"PID preflight failed: {exc}", report) from exc
        try:
            for name in PID_NAMES:
                self._require_disabled()
                report["attempted"].append(name)
                self._write(name, proposed[name])
                report["written"].append(name)
                actual = self._read(name)
                report.setdefault("checks", {})[name] = {"requested": proposed[name], "actual": actual,
                    "matched": struct.pack("<f", actual) == struct.pack("<f", proposed[name])}
                report["readback"][name] = actual
                if struct.pack("<f", actual) != struct.pack("<f", proposed[name]):
                    raise ValueError(f"Independent readback mismatch: {name}")
            self._require_disabled()
            report["status"] = "verified"
            return report
        except (ValueError, TimeoutError, OSError) as exc:
            report["status"] = "incomplete"
            report["error"] = str(exc)
            if report["attempted"]:
                failed = report["attempted"][-1]
                report["checks"].setdefault(failed, {"requested": proposed[failed], "matched": False})["error"] = str(exc)
            try:
                self._require_disabled()
            except (ValueError, TimeoutError, OSError) as state_exc:
                report["rollback_error"] = f"State not verified disabled: {state_exc}"
            else:
                for name in reversed(report["attempted"]):
                    try:
                        self._write(name, baseline[name])
                        actual = self._read(name)
                        report["rollback"][name] = struct.pack("<f", actual) == struct.pack("<f", baseline[name])
                    except (ValueError, TimeoutError, OSError) as rollback_exc:
                        report["rollback"][name] = False
                        report["rollback_error"] = str(rollback_exc)
            raise TransactionError(f"PID batch incomplete: {exc}", report) from exc
