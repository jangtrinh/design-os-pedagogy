#!/usr/bin/env python3
"""Run the local Vietnamese teacher rehearsal without an external model."""

import argparse
import errno
import os
import socket
import sqlite3
from pathlib import Path

from rehearsal.catalog import Catalog
from rehearsal.http_server import create_server
from rehearsal.store import Store

ROOT = Path(__file__).resolve().parent


def port_answers(port):
    """A listener on 0.0.0.0 or :: does not make a loopback bind fail on macOS, so ask it."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1)
        return probe.connect_ex(("127.0.0.1", port)) == 0


def is_private(folder):
    """Inside the project only .data is ignored by Git; teachers' words must not end up in a published folder."""
    places = [folder, *folder.parents]
    for child, place in zip([None, *places], places):
        # samefile also recognises the project when its path is written in another letter case.
        if os.path.exists(place) and os.path.samefile(place, ROOT):
            return child is not None and child.name == ".data"
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8876)
    parser.add_argument("--data-dir", type=Path, default=ROOT / ".data")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535; 0 selects a free port")
    data_dir = args.data_dir.resolve()
    if not is_private(data_dir):
        parser.error("Session data inside this project must stay in .data, which Git ignores. "
                     "Use --data-dir .data/NAME or a folder outside the project")
    port_busy = (f"Cannot start rehearsal: port {args.port} is already in use on this computer. "
                 "Stop the program that holds it, or use --port 0 to pick a free port.\n")
    if args.port and port_answers(args.port):
        parser.exit(1, port_busy)
    try:
        catalog = Catalog()
        store = Store(data_dir / "rehearsal.sqlite3", catalog)
        server = create_server(store, catalog, ROOT / "rehearsal" / "static", args.port)
    except (ValueError, OSError, sqlite3.Error) as exc:
        if getattr(exc, "errno", None) == errno.EADDRINUSE:
            parser.exit(1, port_busy)
        parser.exit(1, f"Cannot start rehearsal: {exc}\n")
    print(f"Agent Teacher: http://127.0.0.1:{server.server_address[1]}", flush=True)
    print("Authored rehearsal; expert review and real-user learning evaluation pending.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
