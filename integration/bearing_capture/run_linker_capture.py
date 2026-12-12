"""Receive the existing Linker ZeroMQ broadcast; never bind UDP 5530.

Start this before the operator's experiment. Linker must load the v2 format
and DSP must use the matching v2 patch. No commands are sent to the board.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
from queue import Full, Queue
import threading
import time

from .analysis import CaptureSettings, save_capture
from .capture import CaptureCollector, decode_linker_rows, tick_delta
from .experiment import start_experiment


class ExportWorker:
    def __init__(self, settings, output_dir):
        self.settings = settings
        self.output_dir = Path(output_dir)
        self.queue = Queue(maxsize=8)
        self.pending_events = Counter()
        self.errors = []
        self.thread = threading.Thread(target=self._run, daemon=True, name="bearing-capture-export")
        self.thread.start()

    def submit(self, record):
        try:
            self.queue.put_nowait(record)
        except Full as exc:
            raise RuntimeError("export queue full; capture could not be saved") from exc

    def submit_progress(self, data):
        data = {**data, "host_updated_unix": time.time()}
        try:
            self.queue.put_nowait(("progress", data))
        except Full:
            pass  # Progress can be dropped; waveform records cannot.

    def submit_event(self, event):
        self.pending_events[event] += 1
        self.flush_events()

    def flush_events(self):
        if not self.pending_events:
            return
        try:
            self.queue.put_nowait(("events", dict(self.pending_events)))
        except Full:
            # Keep counts in memory and retry on the next received packet.
            # Event bursts must not terminate the capture receiver.
            return
        self.pending_events.clear()

    def _run(self):
        while True:
            record = self.queue.get()
            try:
                if record is None:
                    return
                if isinstance(record, tuple) and record[0] == "progress":
                    self.output_dir.mkdir(parents=True, exist_ok=True)
                    temp = self.output_dir / "capture_progress.json.tmp"
                    temp.write_text(json.dumps(record[1]), encoding="utf-8")
                    temp.replace(self.output_dir / "capture_progress.json")
                elif isinstance(record, tuple) and record[0] == "events":
                    self.output_dir.mkdir(parents=True, exist_ok=True)
                    with (self.output_dir / "capture_events.jsonl").open("a", encoding="utf-8") as f:
                        for event, count in record[1].items():
                            f.write(json.dumps({"host_detected_utc": datetime.now(timezone.utc).isoformat(),
                                                "event": event, "count": count}, ensure_ascii=False) + "\n")
                else:
                    save_capture(record, self.settings, self.output_dir)
            except Exception as exc:
                message = f"capture export failed: {exc}"
                self.errors.append(message)
                print(message)
            finally:
                self.queue.task_done()

    def close(self):
        if self.pending_events:
            self.queue.put(("events", dict(self.pending_events)))
            self.pending_events.clear()
        self.queue.join()
        self.queue.put(None)
        self.thread.join()
        if self.errors:
            raise RuntimeError("; ".join(self.errors))


def run(port, output_dir, settings, *, resume=False):
    import zmq  # Existing Linker dependency; no second UDP receiver.

    output_dir = start_experiment(output_dir, resume=resume)
    print(f"current experiment: {output_dir}", flush=True)
    context = zmq.Context()
    socket = context.socket(zmq.SUB)
    socket.setsockopt(zmq.SUBSCRIBE, b"")
    socket.setsockopt(zmq.RCVTIMEO, 1500)
    socket.connect(f"tcp://localhost:{port}")
    collector = CaptureCollector(settings.sample_rate_hz)
    worker = ExportWorker(settings, output_dir)
    valid_stream_seen = False
    reported_capture = None
    last_progress_time = 0.0
    last_status_time = time.monotonic()
    linker_messages_seen = 0
    last_enable_mask = None
    print(f"waiting for Linker protocol-v2 samples on tcp://localhost:{port}", flush=True)

    def drain():
        while (record := collector.get_completed_capture()) is not None:
            if record.window_samples != round(settings.sample_rate_hz * settings.window_seconds):
                record.add_issue("host_dsp_window_mismatch")
                record.complete = False
            worker.submit(record)
            worker.submit_progress({"capture_id": record.capture_id, "status": record.end_reason,
                "complete": record.complete, "issues": record.issues, "received": len(record.samples),
                "expected": record.window_samples, "host_epoch": record.host_epoch,
                "amb_enable_mask": last_enable_mask,
                "missing": max(0, record.window_samples - len(record.samples))})
            print(f"capture {record.capture_id}: {record.end_reason}, complete={record.complete}, issues={record.issues}")
        while collector.events:
            worker.submit_event(collector.events.pop(0))

    try:
        while True:
            try:
                columns = socket.recv_pyobj()
            except zmq.Again:
                collector.flush("linker_data_timeout")
                drain()
                now = time.monotonic()
                if now - last_status_time >= 5.0:
                    worker.submit_progress({"capture_id": collector.last_id, "status": "linker_data_timeout",
                                            "amb_enable_mask": None, "issues": ["linker_data_timeout"]})
                    if linker_messages_seen == 0:
                        print('No Linker broadcast received; check Linker UDP status, '
                              'port 11037, and whether Linker is running', flush=True)
                    else:
                        print('Linker broadcast stopped; check board, CM, UDP and Linker status',
                              flush=True)
                    last_status_time = now
                continue
            if not isinstance(columns, dict) or not columns:
                continue
            linker_messages_seen += 1
            tags = list(columns)
            try:
                collector.ingest(decode_linker_rows(tags, zip(*(columns[tag] for tag in tags))))
            except (TypeError, ValueError) as exc:
                now = time.monotonic()
                if now - last_status_time >= 5.0:
                    print(f"invalid Linker data: {exc}", flush=True)
                    last_status_time = now
                collector.flush("invalid_linker_data")
            else:
                if 'amb_enable_mask' in columns and len(columns['amb_enable_mask']):
                    last_enable_mask = int(columns['amb_enable_mask'][-1])
                if not valid_stream_seen and collector.last_tick is not None:
                    valid_stream_seen = True
                    print(f"valid protocol-v2 samples received; pwm_cnt={collector.last_tick}, "
                          f"capture_id={collector.last_id}", flush=True)
                now = time.monotonic()
                record = collector.current
                if record is not None and record.samples:
                    if reported_capture != (record.host_epoch, record.capture_id):
                        reported_capture = (record.host_epoch, record.capture_id)
                        print(f"capture {record.capture_id} started at tick {record.start_tick}; "
                              f"phase={record.phase}, issues={record.issues}", flush=True)
                    now = time.monotonic()
                    if now - last_progress_time >= 0.5:
                        elapsed_ticks = tick_delta(record.samples[-1].pwm_cnt, record.start_tick) + 1
                        missing_observed = max(0, elapsed_ticks - len(record.samples))
                        print(f"capture {record.capture_id}: {elapsed_ticks}/{record.window_samples} ticks, "
                              f"{len(record.samples)} samples received, "
                              f"{missing_observed} missing samples in observed interval", flush=True)
                        worker.submit_progress({"capture_id": record.capture_id, "status": "capturing",
                            "received": len(record.samples), "expected": record.window_samples,
                            "missing": missing_observed, "tick": collector.last_tick,
                            "amb_enable_mask": last_enable_mask, "host_epoch": record.host_epoch,
                            "elapsed_seconds": elapsed_ticks / settings.sample_rate_hz})
                        last_progress_time = now
                elif now - last_status_time >= 5.0:
                    worker.submit_progress({"capture_id": collector.last_id, "status": "stream_idle",
                        "amb_enable_mask": last_enable_mask, "tick": collector.last_tick,
                        "host_epoch": collector.host_epoch})
                    print(f"v2 stream alive: pwm_cnt={collector.last_tick}, "
                          f"capture_id={collector.last_id}, amb_enable_mask={last_enable_mask}; "
                          'waiting for both radial loops enabled', flush=True)
                    last_status_time = now
            drain()
    except KeyboardInterrupt:
        collector.flush("operator_stopped_receiver")
        drain()
    finally:
        worker.close()
        socket.close(0)
        context.term()


def main():
    parser = argparse.ArgumentParser(description="Read-only bearing startup capture from Linker")
    parser.add_argument("--port", type=int, default=11037, help="existing Linker broadcast_port")
    parser.add_argument("--output", default=str(Path(__file__).resolve().parent / "live_runs"))
    parser.add_argument("--sample-rate-hz", type=float, default=20_000)
    parser.add_argument("--window-seconds", type=float, default=2.0)
    parser.add_argument("--error-band-um", type=float, default=5.0)
    parser.add_argument("--tail-fraction", type=float, default=0.25)
    parser.add_argument("--feedback-points", type=int, default=501)
    parser.add_argument("--resume-experiment", action="store_true", help="explicitly resume the current experiment instead of starting a new one")
    args = parser.parse_args()
    settings = CaptureSettings(
        sample_rate_hz=args.sample_rate_hz, window_seconds=args.window_seconds,
        error_band_um=args.error_band_um, tail_fraction=args.tail_fraction,
        feedback_points=args.feedback_points,
    )
    run(args.port, args.output, settings, resume=args.resume_experiment)


if __name__ == "__main__":
    main()
