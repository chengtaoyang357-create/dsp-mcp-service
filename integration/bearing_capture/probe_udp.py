"""One-shot read-only UDP probe for the DSP fast stream."""

import argparse
import socket

from .capture import decode_packet


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5530)
    parser.add_argument("--bind-ip", default="0.0.0.0")
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(args.timeout)
        sock.bind((args.bind_ip, args.port))
        print(f"listening on {args.bind_ip}:UDP {args.port}", flush=True)
        packet, address = sock.recvfrom(4096)
        print(f"udp_len={len(packet)} from={address} prefix={packet[:16].hex()}", flush=True)
        try:
            samples = decode_packet(packet)
        except ValueError as exc:
            print(f"capture v2 decode failed: {exc}", flush=True)
        else:
            first, last = samples[0], samples[-1]
            print(f"protocol_v={first.capture_protocol_version} ticks={first.pwm_cnt}..{last.pwm_cnt} "
                  f"capture_id={first.capture_id} active={first.capture_active} "
                  f"mask={first.amb_enable_mask} window={first.capture_window_samples}", flush=True)
            print("disp=" + repr(first.displacements), flush=True)


if __name__ == "__main__":
    main()
