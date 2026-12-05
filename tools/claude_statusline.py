#!/usr/bin/env python3
"""Claude Code durum satırı: kalan limiti gösterir ve ZerxOS köprüsü için ~/.cache/zerxos/claude.json'a yazar.

Claude Code bu betiğe stdin'den JSON verir; rate_limits alanı (Pro/Max) ilk yanıttan sonra gelir.
Varsa ponytail rozeti de satırın başına eklenir.
"""
import json
import os
import subprocess
import sys
import time

OUT = os.path.expanduser("~/.cache/zerxos/claude.json")
PONYTAIL = os.path.expanduser("~/.claude/ponytail-statusline.sh")

raw = sys.stdin.read()
try:
    data = json.loads(raw)
except ValueError:
    data = {}
limits = (data.get("rate_limits") if isinstance(data, dict) else None) or {}
if not isinstance(limits, dict):
    limits = {}

if limits:  # yalnız limitler (kişisel veri yok); yarım yazılmış dosya okunmasın diye önce geçici dosyaya
    tmp = f"{OUT}.{os.getpid()}.tmp"  # aynı anda çalışan iki Claude oturumu birbirinin dosyasını ezmesin
    try:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(tmp, "w") as f:
            json.dump({"rate_limits": limits, "updated": int(time.time())}, f)
        os.replace(tmp, OUT)
    except OSError:
        pass  # durum satırı asla hata vermemeli; önbellek bir sonraki seferde yazılır

def safe_script(path):
    """Yalnız bu kullanıcıya ait ve başkalarının yazamadığı betik çalıştırılır."""
    try:  # klasörü de denetle: başkası klasöre yazabiliyorsa betiği değiştirebilir
        return all(st.st_uid == os.getuid() and not st.st_mode & 0o022
                   for st in (os.stat(path), os.stat(os.path.dirname(path))))
    except OSError:
        return False


parts = []
if safe_script(PONYTAIL):
    try:
        badge = subprocess.run(["bash", PONYTAIL], input=raw, capture_output=True, text=True, timeout=2).stdout.strip()
        if badge:
            parts.append(badge)
    except (OSError, subprocess.TimeoutExpired):
        pass
for name, key in (("5s", "five_hour"), ("7g", "seven_day")):
    try:
        parts.append(f"{name} %{100 - round(float(limits[key]['used_percentage']))} kaldı")
    except (KeyError, TypeError, ValueError):
        pass  # pencere yok ya da bozuk değer
print(" · ".join(parts) or "limit verisi yok")
