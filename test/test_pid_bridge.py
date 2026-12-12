"""Local Linker bridge checks with a fake DSP; never opens UDP 5530."""

import json
from pathlib import Path
import struct
import threading
from types import SimpleNamespace

import pytest


@pytest.fixture
def modules(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    linker = root / "source 1027.7z" / "Linker" / "recv"
    scope = root / "source 1027.7z" / "Scope" / "show"
    monkeypatch.syspath_prepend(str(linker))
    monkeypatch.syspath_prepend(str(scope))
    import pid_bridge
    import pid_bridge_client
    import pid_transaction
    from map_parser import Map_parser
    return root, pid_bridge, pid_bridge_client, pid_transaction, Map_parser


def policy(tx):
    return {
        "max_delta_per_round": {a: {t: 2.0 for t in ("Kp", "Ki", "Kd")} for a in ("x1", "y1", "x2", "y2")},
        "bounds": {axis: {f"K{term.lower()}": {"min": 0.5, "max": 1.5}
                         for term in ("P", "I")} for axis in tx.AXES},
    }


def test_bridge_http_roundtrip_and_blank_policy_gate(modules, tmp_path):
    root, bridge_module, client, tx, Map_parser = modules
    map_path = root / "test_dual_double_ADC/test_dual_double_ADC/dual_cpu1_719_28388/RAM/cpu1.map"
    parser = Map_parser()
    parser.set_map_path(str(map_path))
    parser.parse_map()
    addresses = {name: parser.dict_map[name] for name in tx.PID_NAMES + ("control_flag",)}
    by_address = {address: name for name, address in addresses.items()}

    class FakeSocket:
        received_packets = 1

        def __init__(self):
            self.memory = {name: 1.0 for name in tx.PID_NAMES}
            self.calls = 0
            self.writes = []

        def is_alive(self):
            return True

        def exchange_variable(self, command):
            self.calls += 1
            address, flag = struct.unpack_from("<IH", command)
            name = by_address[address]
            if name == "control_flag":
                return struct.pack("<hIHHHI", 10, address, flag, 0xFFFF, 0, address).ljust(32, b"\0")
            if flag == 32:
                self.memory[name] = struct.unpack_from("<f", command, 10)[0]
                self.writes.append(name)
            return struct.pack("<hIHIfI", 10, address, flag, 0xFFFFFFFF,
                               self.memory[name], address).ljust(32, b"\0")

    socket = FakeSocket()
    panel = SimpleNamespace(
        thread_socket=socket, thread_publisher=SimpleNamespace(protocol_v2_verified=True),
        map_parser=SimpleNamespace(map_path=str(map_path)),
        variable_parser=SimpleNamespace(get_variables=lambda: [
            SimpleNamespace(show_name=name) for name in tx.PID_NAMES + ("control_flag.all",)
        ]),
        is_com_reload=False, pid_transaction_active=threading.Event(),
    )
    policy_path = tmp_path / "policy.json"
    # An unfilled policy must not send commands. Keep this fixture independent
    # of the operator's live policy, which may already contain bounds.
    unfilled = policy(tx)
    unfilled["bounds"]["x1"]["Kp"]["min"] = None
    policy_path.write_text(json.dumps(unfilled), encoding="utf-8")
    bridge = bridge_module.LinkerPidBridge(panel, port=0, policy_path=policy_path)
    assert bridge.error is None
    base_url = f"http://127.0.0.1:{bridge.httpd.server_address[1]}"
    requested = {axis: {f"K{term.lower()}": 1.1 for term in tx.TERMS}
                 for axis in tx.AXES}
    try:
        assert client._request("/pid/status", base_url=base_url)["ready"] is False
        with pytest.raises(client.BridgeError, match="min/max"):
            client._request("/pid/apply", {"operator_confirmed": True,
                                           "suggested_pid": requested}, base_url=base_url)
        assert socket.calls == 0
        policy_path.write_text(json.dumps(policy(tx)), encoding="utf-8")
        assert client._request("/pid/status", base_url=base_url)["ready"] is True
        report = client._request("/pid/apply", {"operator_confirmed": True,
                                                "suggested_pid": requested},
                                 timeout=20, base_url=base_url)
        assert report["status"] == "verified"
        assert len(report["readback"]) == 12
        assert socket.writes == list(tx.PID_NAMES)
        assert panel.pid_transaction_active.is_set() is False
        saved = json.loads(policy_path.with_name("last_pid_write.json").read_text(encoding="utf-8"))
        assert saved["status"] == "verified" and len(saved["checks"]) == 12
        assert client._request("/pid/status", base_url=base_url)["last_transaction"] == saved
        snapshot = client._request("/pid/readback", base_url=base_url)
        assert snapshot["verified"] is True and len(snapshot["pid"]) == 12
        assert socket.writes == list(tx.PID_NAMES)  # readback issues no writes

        # Production policy is deliberately blocked until bench limits exist.
        current = json.loads((root / "integration/dsh/pid_proposal_policy.json").read_text(encoding="utf-8"))
        policy_path.write_text(json.dumps(current), encoding="utf-8")
        assert client._request("/pid/status", base_url=base_url)["ready"] is False
        socket.writes.clear()
        with pytest.raises(client.BridgeError, match="待确认"):
            client._request("/pid/apply", {"operator_confirmed": True,
                "suggested_pid": requested}, timeout=20, base_url=base_url)
        assert not socket.writes

        socket.received_packets = 0
        assert client._request("/pid/status", base_url=base_url)["ready"] is False
        socket.writes.clear()
        with pytest.raises(client.BridgeError, match="stream"):
            client._request("/pid/apply", {"operator_confirmed": True,
                                           "suggested_pid": requested}, base_url=base_url)
        assert socket.writes == []
    finally:
        bridge.close()
