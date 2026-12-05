#!/usr/bin/env python3
"""ZerxOS <-> laptop köprüsü.

Karttan gelen olayları laptopta sabit işlere çevirir (Spotify, ses, mikrofon, kısayollar), karta çalan şarkıyı,
laptop durumunu ve Claude Code durumunu/limitini gönderir. Ek kütüphane gerekmez (pyserial yok).

- Kart çıkarılıp takılınca kendiliğinden yeniden bağlanır.
- Claude Code hook'ları tools/zerxos_send.py ile yerel sokete STATUS:WORKING|DONE|WAITING yazar.
- Claude limiti tools/claude_statusline.py'nin yazdığı ~/.cache/zerxos/claude.json dosyasından okunur.
- Bildirimler yalnız masaüstüne gider (notify-send); internete hiçbir şey gönderilmez. Telefona aktarmak için
  GSConnect (GNOME) aynı Wi-Fi üzerinden masaüstü bildirimlerini telefona yansıtabilir.

Kullanım:
    python3 tools/bridge.py              # kartı kendisi bulur (/dev/ttyUSB*, /dev/ttyACM*)
    python3 tools/bridge.py /dev/ttyUSB1
    python3 tools/bridge.py --selftest
Çalışırken yaz:  CMD:RGB:RED  |  CMD:LCD:Merhaba|dunya  ...  (Ctrl+C: çıkış)
"""
import glob
import json
import os
import re
import select
import socket
import subprocess
import sys
import termios
import time
import unicodedata

HOME = os.path.expanduser("~")
CLAUDE_FILE = os.path.join(HOME, ".cache/zerxos/claude.json")
# Yalnız kullanıcıya özel çalışma klasörü (0700); paylaşılan /tmp'ye asla düşülmez
RUNTIME = os.environ.get("XDG_RUNTIME_DIR")
SOCKET = os.path.join(RUNTIME, "zerxos.sock") if RUNTIME else None
BOARD_IDS = {("1a86", "7523")}  # CH340 (ZerxOS kartı). Başka bir kart için port adını argüman olarak ver
SCREENSHOTS = os.path.join(HOME, "Pictures/Screenshots")

MPRIS = ["dbus-send", "--session", "--type=method_call", "--dest=org.mpris.MediaPlayer2.spotify",
         "/org/mpris/MediaPlayer2"]
SINK, SOURCE = "@DEFAULT_AUDIO_SINK@", "@DEFAULT_AUDIO_SOURCE@"
# Karttan gelen olay -> (çalıştırılacak sabit komut, sonuç türü). Kart başka bir şey isteyemez (komut uydurulamaz).
ACTIONS = {
    "EVT:MEDIA:PREV": (MPRIS + ["org.mpris.MediaPlayer2.Player.Previous"], "spotify"),
    "EVT:MEDIA:PLAY": (MPRIS + ["org.mpris.MediaPlayer2.Player.PlayPause"], "spotify"),
    "EVT:MEDIA:NEXT": (MPRIS + ["org.mpris.MediaPlayer2.Player.Next"], "spotify"),
    "EVT:MEDIA:VOLUP": (["wpctl", "set-volume", "-l", "1.0", SINK, "10%+"], "volume"),
    "EVT:MEDIA:VOLDOWN": (["wpctl", "set-volume", SINK, "10%-"], "volume"),
    "EVT:MIC:TOGGLE": (["wpctl", "set-mute", SOURCE, "toggle"], "mic"),
    "EVT:APP:FIREFOX": (["firefox"], "firefox"),
    "EVT:APP:TERMINAL": (["ptyxis", "--new-window"], "terminal"),
    "EVT:SYS:LOCK": (["loginctl", "lock-session"], "lock"),
    "EVT:SYS:SHOT": (["flameshot", "full", "-p", SCREENSHOTS], "shot"),
    "EVT:SYS:BRIUP": (None, "bright+"),
    "EVT:SYS:BRIDOWN": (None, "bright-"),
}
DETACHED = {"EVT:APP:FIREFOX", "EVT:APP:TERMINAL", "EVT:SYS:SHOT"}  # köprüden bağımsız açık kalır
STATUS_TEXT = {"WORKING": "working", "DONE": "done", "WAITING": "waiting"}  # TEXT anahtarları
PING_EVERY = 3     # sn; kart 10 sn ses duymazsa "Laptop: yok" gösterir
NOW_EVERY = 2      # sn; çalan şarkı kontrolü
MAX_LINE = 64
QUIET = ("EVT:MENU:", "SENS:", "ACK:NOW", "ACK:INFO", "ACK:TOAST", "ACK:STATUS")
# Karttan gelen güvenlik olayları: kayda geçer ve masaüstü bildirimi olur
NOTICES = {
    "EVT:ALARM": "Alarm tetiklendi!",
    "EVT:ALARM:CLEARED": "Alarm susturuldu.",
    "EVT:ALARM:NOSENSOR": "Alarm: mesafe sensörü ölçüm vermiyor (sökülmüş ya da önü kapalı olabilir).",
    "EVT:ESTOP": "Acil durdurma yapıldı.",
}


# ---------- yardımcılar ----------
def lcd_text(s, n):
    """LCD yalnız ASCII gösterir: Türkçe harfleri sadeleştirir, protokol ayırıcılarını atar, n karaktere kırpar."""
    s = s.translate(str.maketrans("ıİşŞğĞçÇöÖüÜ", "iIsSgGcCoOuU"))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[|\r\n]", " ", s)[:n]


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=5)


def notify(text):
    """Masaüstü bildirimi (yerel; GSConnect kuruluysa telefona da aynı ağ üzerinden yansır)."""
    try:
        sh(["notify-send", "-a", "ZerxOS", "ZerxOS", text])
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"  bildirim hatası: {e}")


# ---------- dil ----------
# Kart açılışta ve dil değişince EVT:LANG:EN|TR yollar; LCD'ye giden metinler o dilde üretilir (varsayılan İngilizce).
LANG = "EN"
TEXT = {  # anahtar: (English, Türkçe) — her satır LCD'nin 16 karakterine sığar, selftest denetler
    "firefox": ("Firefox|opening", "Firefox|aciliyor"),
    "terminal": ("Terminal|opening", "Terminal|aciliyor"),
    "lock": ("Screen|locked", "Ekran|kilitlendi"),
    "shot": ("Screenshot|in Pictures", "Ekran goruntusu|Resimler'de"),
    "spotify": ("Spotify|done", "Spotify|tamam"),
    "volume": ("Volume|{}%", "Ses|%{}"),
    "muted": (" (muted)", " (sessiz)"),
    "mic": ("Microphone|{}", "Mikrofon|{}"),
    "mic_off": ("muted", "kapali"), "mic_on": ("on", "acik"),
    "bright": ("Brightness|{}%", "Parlaklik|%{}"),
    "error": ("Error|{}", "Hata|{}"),
    "spotify_err": ("Spotify closed?", "Spotify kapali?"),
    "batt": ("Batt {}% {}", "Pil %{} {}"),
    "charging": ("charge", "sarjda"), "discharging": ("drain", "pilde"), "full": ("full", "dolu"),
    "no_batt": ("No battery", "Pil yok"),
    "working": ("working", "calisiyor"), "done": ("done", "bitirdi"), "waiting": ("waiting", "bekliyor"), "idle": ("idle", "bosta"),
    "no_usage": ("no usage data", "limit verisi yok"),
    "five": ("5h: {}% left", "5 saatlik: %{}"),
    "week": ("Week: {}% left", "Haftalik: %{}"),
    "resets": ("Resets {}", "Yenilenir {}"),
}


def t(key, *args):
    return TEXT[key][LANG == "TR"].format(*args)


# ---------- laptop bilgileri ----------
def volume_of(target):
    out = sh(["wpctl", "get-volume", target]).stdout  # "Volume: 0.31" ya da "Volume: 0.24 [MUTED]"
    return round(float(out.split()[1]) * 100), "[MUTED]" in out


def brightness(step):
    """logind ile şifresiz parlaklık (GNOME 51'de adım komutu yok). Döndürür: yeni yüzde."""
    dev = next(iter(glob.glob("/sys/class/backlight/*")), None)
    if not dev:
        raise OSError("ekran ışığı bulunamadı")
    cur, top = (int(open(f"{dev}/{f}").read()) for f in ("brightness", "max_brightness"))
    new = max(top // 20, min(top, cur + step * top // 10))  # en az %5: ekran kararmasın
    r = sh(["busctl", "call", "org.freedesktop.login1", "/org/freedesktop/login1/session/auto",
            "org.freedesktop.login1.Session", "SetBrightness", "ssu", "backlight", os.path.basename(dev), str(new)])
    if r.returncode:
        raise OSError(r.stderr.strip())
    return round(new * 100 / top)


def guarded(fn, *args):
    """Bilgi toplama hatası (bozuk claude.json, eksik sysfs, gdbus yok) köprüyü düşürmesin."""
    try:
        return fn(*args)
    except (OSError, ValueError, TypeError, AttributeError, KeyError, subprocess.TimeoutExpired) as e:
        print(f"  {fn.__name__} hatası: {e!r}")
        return None


def now_playing():
    """Spotify'da çalan 'Sanatçı - Şarkı', yoksa ''."""
    r = sh(["gdbus", "call", "--session", "--dest", "org.mpris.MediaPlayer2.spotify", "--object-path",
            "/org/mpris/MediaPlayer2", "--method", "org.freedesktop.DBus.Properties.Get",
            "org.mpris.MediaPlayer2.Player", "Metadata"])
    if r.returncode:
        return ""
    title = re.search(r"""'xesam:title': <(['"])(.*?)\1>""", r.stdout)
    artist = re.search(r"""'xesam:artist': <\[(['"])(.*?)\1""", r.stdout)
    parts = [m.group(2) for m in (artist, title) if m and m.group(2)]
    return " - ".join(parts)


def laptop_info():
    bat = next(iter(glob.glob("/sys/class/power_supply/BAT*")), None)
    if bat:
        cap = open(f"{bat}/capacity").read().strip()
        status = open(f"{bat}/status").read().strip()
        top = t("batt", cap, t({"Charging": "charging", "Discharging": "discharging"}.get(status, "full")))
    else:
        top = t("no_batt")
    temp = "?"
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        if open(f"{h}/name").read().strip() in ("k10temp", "coretemp"):
            temp = str(round(int(open(f"{h}/temp1_input").read()) / 1000))
    return f"{top}|CPU {temp}C  {time.strftime('%H:%M')}"


def claude_info(state, page):
    """Üst satır: Claude'un durumu; alt satır sırayla 5 saatlik kalan, haftalık kalan, sıfırlanma saati."""
    top = "Claude " + t(STATUS_TEXT.get(state, "idle"))
    try:
        with open(CLAUDE_FILE) as f:
            lim = json.load(f).get("rate_limits") or {}
    except (OSError, ValueError):
        lim = {}
    five, week = lim.get("five_hour") or {}, lim.get("seven_day") or {}
    if not five and not week:
        return f"{top}|{t('no_usage')}"
    left = lambda w: 100 - round(w["used_percentage"]) if "used_percentage" in w else "?"
    pages = [t("five", left(five)), t("week", left(week))]
    if "resets_at" in five:
        pages.append(t("resets", time.strftime("%H:%M", time.localtime(five["resets_at"]))))
    return f"{top}|{pages[page % len(pages)]}"


# ---------- karttan gelen satırlar ----------
def handle_line(line):
    """(eylem anahtarı ya da None, ekrana yazılacak metin ya da None)."""
    if line.startswith(QUIET):
        return None, None
    return (line if line in ACTIONS else None), f"[kart] {line}"


def run_action(key):
    """Eylemi çalıştırır; LCD'ye 2 sn yazılacak 'üst|alt' döndürür."""
    cmd, kind = ACTIONS[key]
    try:
        if kind.startswith("bright"):
            return t("bright", brightness(1 if kind.endswith("+") else -1))
        if key == "EVT:SYS:SHOT":
            os.makedirs(SCREENSHOTS, exist_ok=True)
        if key in DETACHED:
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
            return t(kind)
        r = sh(cmd)
        if r.returncode:
            print(f"  hata: {r.stderr.strip()[:120]}")
            return t("error", t("spotify_err") if kind == "spotify" else kind[:16])
        if kind == "volume":
            level, muted = volume_of(SINK)
            return t("volume", level) + (t("muted") if muted else "")
        if kind == "mic":
            return t("mic", t("mic_off" if volume_of(SOURCE)[1] else "mic_on"))
        return t(kind) if kind in TEXT else t("spotify")
    except (OSError, subprocess.TimeoutExpired, ValueError, IndexError) as e:
        print(f"  hata: {e}")
        return t("error", lcd_text(str(e), 16))


# ---------- seri port ----------
def usb_ids(port):
    """Seri portun USB (vendor, product) kimliği; sysfs'te USB aygıtına kadar yukarı çıkar."""
    d = os.path.realpath(f"/sys/class/tty/{os.path.basename(port)}/device")
    while d != "/":
        if os.path.exists(f"{d}/idVendor"):
            return tuple(open(f"{d}/{f}").read().strip() for f in ("idVendor", "idProduct"))
        d = os.path.dirname(d)
    return None


def find_port(wanted):
    """Elle verilen port ya da yalnız ZerxOS kartının çipi; takılı başka USB-seri cihaza güvenilmez."""
    if wanted:
        return wanted if os.path.exists(wanted) else None
    for port in sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")):
        if usb_ids(port) in BOARD_IDS:
            return port
    return None


def open_serial(port):
    fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    a = termios.tcgetattr(fd)
    a[0] = a[1] = a[3] = 0                                      # ham giriş/çıkış
    a[2] = termios.CS8 | termios.CREAD | termios.CLOCAL         # 8N1, HUPCL yok
    a[4] = a[5] = termios.B115200
    termios.tcsetattr(fd, termios.TCSANOW, a)
    return fd


def open_socket():
    """Yalnız bu kullanıcının yazabildiği yerel soket (Claude Code hook'ları için)."""
    if os.path.exists(SOCKET):
        os.unlink(SOCKET)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    old = os.umask(0o177)  # soket baştan 0600 doğar; bind ile chmod arasında açık pencere kalmaz
    try:
        s.bind(SOCKET)
    finally:
        os.umask(old)
    return s


def selftest():
    assert handle_line("EVT:MEDIA:NEXT") == ("EVT:MEDIA:NEXT", "[kart] EVT:MEDIA:NEXT")
    assert handle_line("EVT:MEDIA:rm -rf")[0] is None  # tanımsız olay hiçbir şey çalıştırmaz
    for q in ("EVT:MENU:x", "SENS:DIST=-", "ACK:NOW", "ACK:INFO"):
        assert handle_line(q) == (None, None)
    assert lcd_text("Barış Manço | Gülpembe", 40) == "Baris Manco   Gulpembe"
    assert usb_ids("/dev/ttyNOPE") is None and find_port("/dev/ttyNOPE") is None  # olmayan port kart sayılmaz
    assert "EVT:ESTOP" in NOTICES and "EVT:ALARM" in NOTICES
    global LANG
    for LANG in ("TR", "EN"):  # her dilde her LCD satırı 16 karakteri aşmamalı
        for pair in TEXT.values():
            text = pair[LANG == "TR"].format(*["100", "19:00"][:pair[0].count("{}")])
            assert all(len(x) <= 16 for x in text.split("|")), text
        for st in ("WORKING", "DONE", "WAITING", ""):
            for page in range(3):
                assert all(len(x) <= 16 for x in claude_info(st, page).split("|")), claude_info(st, page)
        top, bottom = laptop_info().split("|")
        assert len(top) <= 16 and len(bottom) <= 16, (top, bottom)
    assert claude_info("WORKING", 0).startswith("Claude working|")
    global CLAUDE_FILE  # bozuk limit verisi köprüyü düşürmemeli
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"rate_limits": {"five_hour": {"used_percentage": "x"}}}, f)
    CLAUDE_FILE, saved = f.name, CLAUDE_FILE
    assert guarded(claude_info, "DONE", 0) is None
    os.unlink(f.name)
    CLAUDE_FILE = saved  # döngü EN'de biter, varsayılan
    for _, kind in ACTIONS.values():  # her eylemin LCD yazısı tanımlı
        assert kind in TEXT or kind in ("volume", "mic", "bright+", "bright-"), kind
    print("selftest: tamam")


def main():
    global LANG
    if "--selftest" in sys.argv:
        return selftest()
    wanted = next((a for a in sys.argv[1:] if not a.startswith("-")), None)
    if not SOCKET:
        sys.exit("XDG_RUNTIME_DIR tanımlı değil; güvenli soket klasörü yok. Masaüstü oturumundan çalıştır.")
    sock = open_socket()
    print(f"ZerxOS köprüsü hazır. Kart bekleniyor... (Claude soketi: {SOCKET})")
    fd, buf = None, b""
    last_ping = last_now = 0.0
    playing, claude_state, claude_page = None, "", 0
    inputs_stdin = [sys.stdin] if sys.stdin and sys.stdin.isatty() else []

    def send(line):
        if fd is not None:
            os.write(fd, line.encode() + b"\n")

    try:
        while True:
            ready = []
            if fd is None:  # kartı bul / yeniden bağlan
                port = find_port(wanted)
                if port:
                    try:
                        fd, buf = open_serial(port), b""
                        print(f"Kart bağlandı: {port}")
                        playing = None
                    except OSError as e:
                        print(f"{port} açılamadı: {e}")
                        time.sleep(2)
                        continue
                else:
                    ready, _, _ = select.select([sock] + inputs_stdin, [], [], 2)
            now = time.monotonic()
            if fd is not None:
                if now - last_ping >= PING_EVERY:
                    send("PING")
                    last_ping = now
                if now - last_now >= NOW_EVERY:
                    last_now = now
                    np = lcd_text(guarded(now_playing) or "", 40)
                    if np != playing:
                        playing = np
                        send(f"CMD:NOW:{np}")
                ready, _, _ = select.select([fd, sock] + inputs_stdin, [], [], 0.5)

            if sock in ready:  # Claude Code hook'u
                msg = sock.recv(64).decode(errors="replace").strip()
                if msg.startswith("STATUS:") and msg[7:] in STATUS_TEXT:
                    claude_state = msg[7:]
                    send(f"CMD:{msg}")
                    print(f"[claude] {claude_state}")
                    if claude_state == "DONE":
                        notify("Claude Code işini bitirdi.")

            if fd is not None and fd in ready:
                try:
                    chunk = os.read(fd, 256)
                    if not chunk:
                        raise OSError("bağlantı kapandı")
                    buf += chunk
                except BlockingIOError:
                    pass
                except OSError:
                    print("Kart bağlantısı koptu, yeniden bekleniyor...")
                    os.close(fd)
                    fd = None
                    continue
                *lines, buf = buf.split(b"\n")
                for raw in lines:
                    line = raw.decode(errors="replace").strip()
                    if line == "EVT:INFO:LAPTOP":
                        send("CMD:INFO:" + (guarded(laptop_info) or t("error", "?")))
                        continue
                    if line == "EVT:INFO:CLAUDE":
                        send("CMD:INFO:" + (guarded(claude_info, claude_state, claude_page) or t("error", "?")))
                        claude_page += 1
                        continue
                    if line in ("EVT:LANG:EN", "EVT:LANG:TR"):
                        LANG = line[-2:]
                        print(f"[kart] dil: {LANG}")
                        continue
                    if line in NOTICES:
                        print(f"[kart] {line}")
                        notify(NOTICES[line])
                        continue
                    key, text = handle_line(line)
                    if text:
                        print(text)
                    if key:
                        toast = run_action(key)
                        print(f"  -> {toast}")
                        send(f"CMD:TOAST:{toast}")

            if inputs_stdin and sys.stdin in ready:
                typed = sys.stdin.readline().strip()
                if typed and len(typed) <= MAX_LINE:
                    send(typed)
                elif typed:
                    print(f"  çok uzun (en çok {MAX_LINE} karakter)")
    except KeyboardInterrupt:
        pass
    finally:
        if fd is not None:
            os.close(fd)
        sock.close()
        if os.path.exists(SOCKET):
            os.unlink(SOCKET)


if __name__ == "__main__":
    main()
