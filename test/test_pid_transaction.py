"""Offline protocol and batch-write checks; no real UDP socket is opened."""

import json
from pathlib import Path
import struct

import pytest


@pytest.fixture
def tx(monkeypatch):
    source = Path(__file__).resolve().parents[1] / "source 1027.7z" / "Linker" / "recv"
    monkeypatch.syspath_prepend(str(source))
    import pid_transaction
    return pid_transaction


def make_policy(tx):
    return {
        "max_delta_per_round": {a: {t: 2.0 for t in ("Kp", "Ki", "Kd")} for a in ("x1", "y1", "x2", "y2")},
        "bounds": {
            axis: {f"K{term.lower()}": {"min": 0.5, "max": 1.5}
                   for term in ("P", "I")}
            for axis in tx.AXES
        },
    }


def proposal(tx, value=1.1):
    return {axis: {f"K{term.lower()}": value for term in tx.TERMS}
            for axis in tx.AXES}


class FakeDSP:
    def __init__(self, tx, *, fail_write=None):
        self.tx = tx
        self.addresses = {name: 0xB800 + index * 2
                          for index, name in enumerate(tx.PID_NAMES)}
        self.addresses["control_flag"] = 0xBB80
        self.memory = {address: 1.0 for name, address in self.addresses.items()
                       if name != "control_flag"}
        self.enable_mask = 0
        self.writes = []
        self.calls = 0
        self.fail_write = fail_write

    def exchange(self, command):
        self.calls += 1
        address, flag = struct.unpack_from("<IH", command)
        if address == self.addresses["control_flag"]:
            assert flag == 0xAA10
            return struct.pack("<hIHHHI", 10, address, flag, 0xFFFF,
                               self.enable_mask, address).ljust(32, b"\0")
        assert flag & 0xFF == 32
        name = next(name for name, addr in self.addresses.items() if addr == address)
        if flag & 0xAA00 != 0xAA00:
            if name == self.fail_write:
                raise TimeoutError("simulated lost acknowledgement")
            self.memory[address] = struct.unpack_from("<f", command, 10)[0]
            self.writes.append(name)
        return struct.pack("<hIHIfI", 10, address, flag, 0xFFFFFFFF,
                           self.memory[address], address).ljust(32, b"\0")


def test_batch_writes_and_independently_reads_all_twelve(tx):
    dsp = FakeDSP(tx)
    report = tx.PIDTransaction(dsp.exchange, dsp.addresses, make_policy(tx)).apply(proposal(tx))
    assert report["status"] == "verified"
    assert len(report["written"]) == len(report["readback"]) == 12
    assert dsp.writes == list(tx.PID_NAMES)
    assert all(abs(value - 1.1) < 1e-6 for value in report["readback"].values())


def test_operator_policy_offline_batch_write_and_readback(tx):
    """Exercise the operator-filled bounds against fake memory, never UDP."""
    path = Path(__file__).resolve().parents[1] / "integration/dsh/pid_proposal_policy.json"
    policy = json.loads(path.read_text(encoding="utf-8"))
    # Numeric bench step limits and Kd bounds have not been supplied.
    dsp = FakeDSP(tx)
    with pytest.raises(tx.TransactionError, match="待确认"):
        tx.PIDTransaction(dsp.exchange, dsp.addresses, policy).apply(proposal(tx))
    assert not dsp.writes


def test_real_policy_is_required_before_any_device_exchange(tx):
    dsp = FakeDSP(tx)
    with pytest.raises(tx.TransactionError, match="bounds"):
        tx.PIDTransaction(dsp.exchange, dsp.addresses, {}).apply(proposal(tx))
    assert dsp.calls == 0
    demo = make_policy(tx)
    demo["mode"] = "offline_demo"
    with pytest.raises(ValueError, match="offline demo"):
        tx.validate_policy(demo)


def test_enabled_or_out_of_bounds_prevents_writes(tx):
    dsp = FakeDSP(tx)
    dsp.enable_mask = 1
    with pytest.raises(tx.TransactionError, match="enabled"):
        tx.PIDTransaction(dsp.exchange, dsp.addresses, make_policy(tx)).apply(proposal(tx))
    assert not dsp.writes
    dsp.enable_mask = 0
    with pytest.raises(tx.TransactionError, match="超出范围"):
        tx.PIDTransaction(dsp.exchange, dsp.addresses, make_policy(tx)).apply(proposal(tx, 1.6))
    assert not dsp.writes


def test_kd_has_no_configured_bounds_but_is_read_back(tx):
    dsp = FakeDSP(tx)
    requested = proposal(tx)
    requested["y2"]["Kd"] = 1.6
    report = tx.PIDTransaction(dsp.exchange, dsp.addresses, make_policy(tx)).apply(requested)
    assert report["status"] == "verified"
    assert report["readback"]["pid_kD_y2"] == tx.as_float32(1.6)


def test_lost_write_ack_is_included_in_rollback_attempt(tx):
    dsp = FakeDSP(tx, fail_write="pid_kI_x1")
    with pytest.raises(tx.TransactionError, match="incomplete") as error:
        tx.PIDTransaction(dsp.exchange, dsp.addresses, make_policy(tx)).apply(proposal(tx))
    report = error.value.report
    assert report["attempted"] == ["pid_kP_x1", "pid_kI_x1"]
    assert report["written"] == ["pid_kP_x1"]
    assert report["rollback"]["pid_kP_x1"] is True
    assert report["rollback"]["pid_kI_x1"] is False


def test_cpu1_reply_checks_address_type_and_mask(tx):
    dsp = FakeDSP(tx)
    addr = dsp.addresses["pid_kP_x1"]
    reply = dsp.exchange(tx.encode_variable(addr))
    assert tx.decode_reply(reply, addr) == 1.0
    with pytest.raises(ValueError, match="mismatch"):
        tx.decode_reply(reply, addr + 2)


def test_all_zero_baseline_uses_initial_bounds_and_checks_kd(tx):
    dsp = FakeDSP(tx)
    dsp.memory = dict.fromkeys(dsp.memory, 0.0)
    policy = make_policy(tx)
    with pytest.raises(tx.TransactionError, match="initialization"):
        tx.PIDTransaction(dsp.exchange, dsp.addresses, policy).apply(proposal(tx))
    assert not dsp.writes
    policy["initial_bounds"] = {axis: {term: {"min": 0, "max": 0.2}
        for term in ("Kp", "Ki", "Kd")} for axis in tx.AXES}
    with pytest.raises(tx.TransactionError, match="超出范围"):
        tx.PIDTransaction(dsp.exchange, dsp.addresses, policy).apply(proposal(tx, 0.3))
    assert not dsp.writes
    report = tx.PIDTransaction(dsp.exchange, dsp.addresses, policy).apply(proposal(tx, 0.1))
    assert report["phase"] == "initialization"
    assert len(report["checks"]) == 12 and all(c["matched"] for c in report["checks"].values())
