"""Exercise the existing Linker UDP owner with a local synthetic responder."""

from pathlib import Path
import socket
import struct
import threading

import pytest


@pytest.fixture
def transport(monkeypatch):
    linker = Path(__file__).resolve().parents[1] / "source 1027.7z" / "Linker" / "recv"
    monkeypatch.syspath_prepend(str(linker))
    from udp_client import Thread_socket
    return Thread_socket


def test_linker_exchange_uses_existing_udp_socket_and_matches_ack(transport):
    responder = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    responder.bind(("127.0.0.1", 0))
    responder.settimeout(0.01)
    client = transport("127.0.0.1", 0, "127.0.0.1", responder.getsockname()[1],
                       1440, 1440, 32)
    client_port = client.socket.getsockname()[1]
    stop = threading.Event()
    commands = []

    def serve():
        while not stop.is_set():
            try:
                packet, _ = responder.recvfrom(256)
            except socket.timeout:
                responder.sendto(bytes(1472), ("127.0.0.1", client_port))
                continue
            msg_id = struct.unpack_from("<h", packet)[0]
            command = packet[2:]
            commands.append(command)
            address, size = struct.unpack_from("<IH", command)
            value = struct.unpack_from("<f", command, 10)[0] if size == 32 else 1.25
            reply = struct.pack("<hIHIfI", msg_id, address, size, 0xFFFFFFFF,
                                value, address).ljust(32, b"\0")
            responder.sendto(bytes(1440) + reply, ("127.0.0.1", client_port))

    server = threading.Thread(target=serve, daemon=True)
    server.start()
    client.start()
    address = 0xB800
    try:
        read = struct.pack("<IHIfI", address, 0xAA20, 0xFFFFFFFF, 0.0, address)
        first = client.exchange_variable(read, timeout=5)
        assert struct.unpack_from("<f", first, 12)[0] == 1.25
        write = struct.pack("<IHIfI", address, 32, 0xFFFFFFFF, 1.125, address)
        second = client.exchange_variable(write, timeout=5)
        assert struct.unpack_from("<f", second, 12)[0] == 1.125
        assert commands == [read, write]
    finally:
        stop.set()
        client.stop()
        server.join(timeout=1)
        responder.close()
