from collections import Counter
from queue import Queue

from integration.bearing_capture.run_linker_capture import ExportWorker


def test_event_burst_does_not_stop_receiver_when_export_queue_is_full():
    worker = object.__new__(ExportWorker)
    worker.queue = Queue(maxsize=1)
    worker.pending_events = Counter()
    worker.queue.put_nowait("busy")

    for _ in range(100):
        worker.submit_event("out_of_order_sample")
    assert worker.pending_events == {"out_of_order_sample": 100}

    assert worker.queue.get_nowait() == "busy"
    worker.flush_events()
    assert worker.queue.get_nowait() == ("events", {"out_of_order_sample": 100})
    assert not worker.pending_events
