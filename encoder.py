"""Read the encoder's progress without blocking the window's event loop."""

import subprocess
from queue import Empty, Full, Queue
from threading import Event, Thread


class Encoder:
    def __init__(self, command, **options):
        self.process = subprocess.Popen(
            command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            text=True, errors='replace', **options
        )
        self._lines = Queue(maxsize=512)
        self._cancelled = Event()
        self._reader = Thread(target=self._read_output, daemon=True)
        self._reader.start()

    def _read_output(self):
        try:
            with self.process.stderr as output:
                for line in output:
                    while not self._cancelled.is_set():
                        try:
                            self._lines.put(line, timeout=0.1)
                            break
                        except Full:
                            continue
                    else:
                        return
        finally:
            self.process.wait()

    def poll(self):
        """Return available output and, once the last line is delivered, the exit code."""
        lines = []
        # Give the window a turn even when the encoder writes continuously.
        for _ in range(100):
            try:
                lines.append(self._lines.get_nowait())
            except Empty:
                break
        finished = not self._reader.is_alive() and self._lines.empty()
        return ''.join(lines), self.process.returncode if finished else None

    def cancel(self):
        self._cancelled.set()
        self.process.kill()
