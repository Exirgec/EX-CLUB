"""Local supervisor for registered Phoenix handlers; no external actions."""
import argparse
import logging
import signal
import threading
from phoenix.engine import Queue
from phoenix.worker import run_once
from runtime.recovery import recover

def serve(path, stop, poll=1.0, max_backoff=30):
    if poll <= 0 or max_backoff < poll:
        raise ValueError("Invalid polling interval")
    delay=poll
    while not stop.is_set():
        queue=None
        try:
            queue=Queue(path)
            while not stop.is_set():
                recover(queue)
                worked=run_once(queue)
                delay=poll
                if not worked:
                    stop.wait(poll)
        except Exception:
            logging.exception("Runtime failure; retrying supervisor")
        finally:
            if queue is not None:
                queue.close()
        if not stop.is_set():
            stop.wait(delay)
            delay=min(delay*2,max_backoff)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--db",required=True)
    args=parser.parse_args()
    stop=threading.Event()
    for sig in (signal.SIGINT,signal.SIGTERM):
        signal.signal(sig,lambda *_: stop.set())
    serve(args.db,stop)

if __name__=="__main__":
    main()
