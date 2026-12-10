"""A local, stateful stand-in for the QA Touch API, with demo data.

    python -m pyqatouch.fake            # serve it on http://127.0.0.1:8080
    pyqatouch demo                      # start it in-process and take a tour

It speaks the endpoints the client uses, keeps what you write in memory, and
starts seeded with projects, cases and runs. It never talks to QA Touch.
"""

from pyqatouch.fake.seed import build as build_demo_store
from pyqatouch.fake.server import FakeServer
from pyqatouch.fake.store import Store

__all__ = ["FakeServer", "Store", "build_demo_store"]
