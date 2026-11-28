"""Read-only spot check of Linker's v2 ZeroMQ publication."""

import argparse
import time

from .capture import decode_linker_rows, tick_delta


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=11037)
    parser.add_argument("--messages", type=int, default=3)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()

    import zmq

    context = zmq.Context()
    socket = context.socket(zmq.SUB)
    socket.setsockopt(zmq.SUBSCRIBE, b"")
    socket.setsockopt(zmq.RCVTIMEO, 3000)
    socket.connect(f"tcp://localhost:{args.port}")
    previous_tick = None
    first_tick = last_tick = None
    first_received = last_received = None
    rows_seen = 0
    discontinuities = 0
    try:
        for index in range(args.messages):
            columns = socket.recv_pyobj()
            received = time.monotonic()
            tags = list(columns)
            samples = list(decode_linker_rows(tags, zip(*(columns[tag] for tag in tags))))
            first, last = samples[0], samples[-1]
            gap = None if previous_tick is None else tick_delta(first.pwm_cnt, previous_tick)
            if first_tick is None:
                first_tick, first_received = first.pwm_cnt, received
            for sample in samples:
                if previous_tick is not None and tick_delta(sample.pwm_cnt, previous_tick) != 1:
                    discontinuities += 1
                previous_tick = sample.pwm_cnt
            rows_seen += len(samples)
            last_tick, last_received = last.pwm_cnt, received
            if not args.summary:
                print(f"message={index + 1} rows={len(samples)} ticks={first.pwm_cnt}..{last.pwm_cnt} "
                      f"gap={gap} capture_id={last.capture_id} active={last.capture_active} "
                      f"mask={last.amb_enable_mask} disp={last.displacements}", flush=True)
        if args.summary:
            elapsed = last_received - first_received
            print(f"messages={args.messages} rows={rows_seen} first_tick={first_tick} "
                  f"last_tick={last_tick} discontinuities={discontinuities} "
                  f"host_elapsed_s={elapsed:.6f} observed_tick_rate_hz="
                  f"{tick_delta(last_tick, first_tick) / elapsed:.1f} "
                  f"capture_id={last.capture_id} active={last.capture_active} "
                  f"mask={last.amb_enable_mask}", flush=True)
    finally:
        socket.close(0)
        context.term()


if __name__ == "__main__":
    main()
