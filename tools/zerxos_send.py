#!/usr/bin/env python3
"""Claude Code hook'larından köprüye durum gönderir: zerxos_send.py STATUS:WORKING|DONE|WAITING

Köprü çalışmıyorsa sessizce çıkar; Claude Code'u asla bekletmez ya da hata vermez.
"""
import os
import socket
import sys

RUNTIME = os.environ.get("XDG_RUNTIME_DIR")  # paylaşılan /tmp'ye asla düşülmez

if RUNTIME and len(sys.argv) == 2 and sys.argv[1] in ("STATUS:WORKING", "STATUS:DONE", "STATUS:WAITING"):
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        s.settimeout(0.3)
        s.sendto(sys.argv[1].encode(), os.path.join(RUNTIME, "zerxos.sock"))
    except OSError:
        pass
