#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gabarit — lanceur de la version installée (Mac, Windows, Linux).

Sert l'application sur http://127.0.0.1, enregistre les données sur le disque
(dossier configurable, NAS possible), partage le fichier des lieux avec les autres
logiciels, puis ouvre une fenêtre d'application dans Chrome ou Edge.

Utilisation :
  python3 gabarit.py              lance Gabarit
  python3 gabarit.py --install    installe Gabarit et crée les raccourcis
  python3 gabarit.py --manifest   régénère version.json (pour Relais)
  python3 gabarit.py --no-browser lance le serveur sans ouvrir de fenêtre
Aucune dépendance : Python 3.8 ou plus récent suffit.
"""
import base64, datetime, hashlib, json, os, platform, shutil, socket, subprocess, sys, threading, time, urllib.request, webbrowser
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

VERSION = "2.5.1"
APP_NAME = "Gabarit"
ROOT = Path(__file__).resolve().parent
APP_DIR = ROOT / "app"
PORT = 47361
SYSTEM = platform.system()
PROXY_URLS = {
    "bison": [
        "https://www.data.gouv.fr/api/1/datasets/r/5f814261-10d8-4b46-bcc1-e847b28a473f",
        "http://tipi.bison-fute.gouv.fr/bison-fute-ouvert/publicationsDIR/Evenementiel-DIR/grt/RRN/content.xml",
    ],
    # Base nationale consolidée des zones à faibles émissions (deux fichiers GeoJSON)
    "zfe1": ["https://www.data.gouv.fr/api/1/datasets/r/673a16bf-49ec-4645-9da2-cf975d0aa0ea"],
    "zfe2": ["https://www.data.gouv.fr/api/1/datasets/r/3a5d0c66-aef9-4d68-841f-4fe81c9de980"],
}
# Fonds de carte : chaque tuile affichée est gardée sur le disque pour fonctionner sans réseau
TILE_SRC = {
    "plan": "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}.png",
    "sombre": "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png",
    "osm": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    "sat": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
}
TILE_MAX_AGE = 30 * 86400
PREFETCH_MAX = 6000


def user_dir() -> Path:
    if SYSTEM == "Darwin":
        p = Path.home() / "Library" / "Application Support" / APP_NAME
    elif SYSTEM == "Windows":
        p = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / APP_NAME
    else:
        p = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "gabarit"
    p.mkdir(parents=True, exist_ok=True)
    return p


CONFIG_FILE = user_dir() / "config.json"
LOCK = threading.Lock()
STATE = {"last_beat": time.time(), "got_beat": False, "server": None,
         "prefetch": {"running": False, "total": 0, "done": 0, "failed": 0}}
TILE_DIR = user_dir() / "tuiles"


def tile_path(base, z, x, y):
    return TILE_DIR / base / str(z) / str(x) / ("%d.img" % y)


def fetch_tile(base, z, x, y, force=False):
    """Renvoie les octets de la tuile (cache disque, sinon téléchargement), ou None."""
    p = tile_path(base, z, x, y)
    fresh = p.exists() and time.time() - p.stat().st_mtime < TILE_MAX_AGE
    if fresh and not force:
        return p.read_bytes()
    url = TILE_SRC[base].replace("{s}", "abcd"[(x + y) % 4]).format(z=z, x=x, y=y)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Gabarit/%s (logiciel de chantier ; itineraires poids lourds)" % VERSION})
        with urllib.request.urlopen(req, timeout=12) as r:
            data = r.read()
        if len(data) > 100:
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_name(p.name + ".tmp")
            tmp.write_bytes(data)
            os.replace(tmp, p)
            return data
    except Exception:
        pass
    return p.read_bytes() if p.exists() else None


def tile_stats():
    n = size = 0
    if TILE_DIR.exists():
        for root, _dirs, files in os.walk(TILE_DIR):
            for f in files:
                if f.endswith(".img"):
                    n += 1
                    try:
                        size += os.path.getsize(os.path.join(root, f))
                    except OSError:
                        pass
    return n, size


def prefetch(tiles):
    st = STATE["prefetch"]
    st.update(running=True, total=len(tiles), done=0, failed=0)
    for base, z, x, y in tiles:
        if not st["running"]:
            break
        p = tile_path(base, z, x, y)
        if not (p.exists() and time.time() - p.stat().st_mtime < TILE_MAX_AGE):
            if fetch_tile(base, z, x, y) is None:
                st["failed"] += 1
            time.sleep(0.15)  # politesse envers les serveurs de cartes
        st["done"] += 1
    st["running"] = False


def load_config() -> dict:
    cfg = {"dataDir": str(user_dir() / "donnees"), "sharedDir": ""}
    try:
        cfg.update(json.loads(CONFIG_FILE.read_text("utf-8")))
    except Exception:
        pass
    return cfg


def save_config(cfg: dict) -> None:
    write_atomic(CONFIG_FILE, json.dumps(cfg, ensure_ascii=False, indent=1))


def write_atomic(path: Path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp-" + str(os.getpid()))
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def data_file(cfg=None) -> Path:
    return Path((cfg or load_config())["dataDir"]) / "gabarit-donnees.json"


def read_data(cfg=None) -> dict:
    p = data_file(cfg)
    if not p.exists():
        return {"rev": 0, "data": None}
    try:
        j = json.loads(p.read_text("utf-8"))
        return {"rev": int(j.get("rev", 0)), "data": j.get("data")}
    except Exception:
        # fichier abîmé : on le met de côté plutôt que de l'écraser
        bad = p.with_name(p.stem + "-illisible-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + ".json")
        try:
            shutil.copy2(p, bad)
        except Exception:
            pass
        return {"rev": 0, "data": None}


def backup(cfg: dict) -> None:
    p = data_file(cfg)
    if not p.exists():
        return
    bdir = p.parent / "sauvegardes"
    bdir.mkdir(exist_ok=True)
    today = bdir / ("gabarit-" + datetime.date.today().isoformat() + ".json")
    if not today.exists():
        shutil.copy2(p, today)
    olds = sorted(bdir.glob("gabarit-*.json"))
    for old in olds[:-14]:
        try:
            old.unlink()
        except Exception:
            pass


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(APP_DIR), **k)

    def log_message(self, fmt, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    # ---------- utilitaires ----------
    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        return json.loads(raw.decode("utf-8")) if raw else {}

    def _local_only(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            self._json(403, {"error": "Accès refusé"})
            return False
        return True

    def info(self, cfg=None):
        cfg = cfg or load_config()
        return {"app": "gabarit", "version": VERSION, "dataDir": cfg["dataDir"], "sharedDir": cfg.get("sharedDir", "")}

    # ---------- routes ----------
    def do_GET(self):
        if not self._local_only():
            return
        path = urlparse(self.path).path
        if path == "/api/ping":
            return self._json(200, self.info())
        if path == "/api/data":
            with LOCK:
                return self._json(200, read_data())
        if path == "/api/rev":
            with LOCK:
                return self._json(200, {"rev": read_data()["rev"]})
        if path == "/api/shared/lieux":
            cfg = load_config()
            if not cfg.get("sharedDir"):
                return self._json(404, {"error": "Aucun dossier commun"})
            p = Path(cfg["sharedDir"]) / "lieux-chantiers.json"
            if not p.exists():
                return self._json(200, {"format": "lieux-chantiers", "version": 1, "lieux": [], "supprimes": {}})
            try:
                return self._json(200, json.loads(p.read_text("utf-8")))
            except Exception as e:
                return self._json(500, {"error": "Fichier des lieux illisible : %s" % e})
        if path.startswith("/api/proxy/"):
            key = path.rsplit("/", 1)[-1]
            for url in PROXY_URLS.get(key, []):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "Gabarit/" + VERSION})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        data = r.read()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json; charset=utf-8" if key.startswith("zfe") else "application/xml; charset=utf-8")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                except Exception:
                    continue
            return self._json(502, {"error": "Source injoignable"})
        if path == "/api/tiles/status":
            n, size = tile_stats()
            return self._json(200, dict(STATE["prefetch"], count=n, sizeMB=round(size / 1048576, 1)))
        if path.startswith("/tiles/"):
            parts = path.strip("/").split("/")
            try:
                _, base, z, x, y = parts
                z, x, y = int(z), int(x), int(y.split(".")[0])
                assert base in TILE_SRC and 0 <= z <= 20 and 0 <= x < 2 ** z and 0 <= y < 2 ** z
            except Exception:
                return self._json(400, {"error": "Tuile invalide"})
            data = fetch_tile(base, z, x, y)
            if data is None:
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg" if data[:2] == b"\xff\xd8" else "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if path.startswith("/api/"):
            return self._json(404, {"error": "Inconnu"})
        return super().do_GET()

    def do_PUT(self):
        if not self._local_only():
            return
        path = urlparse(self.path).path
        try:
            body = self._body()
        except Exception:
            return self._json(400, {"error": "Requête illisible"})
        if path == "/api/data":
            with LOCK:
                cfg = load_config()
                cur = read_data(cfg)
                if int(body.get("rev", -1)) != cur["rev"] and cur["data"] is not None:
                    return self._json(409, cur)
                rev = cur["rev"] + 1
                try:
                    backup(cfg)
                    write_atomic(data_file(cfg), json.dumps({"rev": rev, "app": "gabarit", "version": VERSION,
                                                             "maj": datetime.datetime.now().isoformat(timespec="seconds"),
                                                             "data": body.get("data")}, ensure_ascii=False))
                except Exception as e:
                    return self._json(500, {"error": "Écriture impossible : %s" % e})
                return self._json(200, {"rev": rev})
        if path == "/api/shared/lieux":
            cfg = load_config()
            if not cfg.get("sharedDir"):
                return self._json(404, {"error": "Aucun dossier commun"})
            try:
                write_atomic(Path(cfg["sharedDir"]) / "lieux-chantiers.json", json.dumps(body, ensure_ascii=False, indent=1))
            except Exception as e:
                return self._json(500, {"error": "Écriture impossible : %s" % e})
            return self._json(200, {"ok": True})
        return self._json(404, {"error": "Inconnu"})

    def do_POST(self):
        if not self._local_only():
            return
        path = urlparse(self.path).path
        if path == "/api/heartbeat":
            STATE["last_beat"] = time.time()
            STATE["got_beat"] = True
            return self._json(200, {"ok": True})
        if path == "/api/quit":
            self._json(200, {"ok": True})
            threading.Thread(target=lambda: (time.sleep(0.5), STATE["server"].shutdown()), daemon=True).start()
            return
        if path == "/api/tiles/prefetch":
            try:
                body = self._body()
                tiles = [(str(b), int(z), int(x), int(y)) for b, z, x, y in body.get("tiles", [])][:PREFETCH_MAX]
                tiles = [t for t in tiles if t[0] in TILE_SRC and 0 <= t[1] <= 19]
            except Exception:
                return self._json(400, {"error": "Requête illisible"})
            if STATE["prefetch"]["running"]:
                return self._json(409, {"error": "Un téléchargement est déjà en cours"})
            STATE["prefetch"].update(running=True, total=len(tiles), done=0, failed=0)
            threading.Thread(target=prefetch, args=(tiles,), daemon=True).start()
            return self._json(200, {"ok": True, "total": len(tiles)})
        if path == "/api/tiles/stop":
            STATE["prefetch"]["running"] = False
            return self._json(200, {"ok": True})
        if path == "/api/tiles/clear":
            STATE["prefetch"]["running"] = False
            shutil.rmtree(TILE_DIR, ignore_errors=True)
            return self._json(200, {"ok": True})
        if path == "/api/config":
            try:
                body = self._body()
            except Exception:
                return self._json(400, {"error": "Requête illisible"})
            cfg = load_config()
            new_data = (body.get("dataDir") or "").strip() or cfg["dataDir"]
            new_shared = (body.get("sharedDir") or "").strip()
            for label, d in (("données", new_data), ("dossier commun", new_shared)):
                if not d:
                    continue
                try:
                    Path(d).mkdir(parents=True, exist_ok=True)
                    probe = Path(d) / ".gabarit-test"
                    probe.write_text("ok", "utf-8")
                    probe.unlink()
                except Exception as e:
                    return self._json(400, {"error": "Le dossier %s n'est pas accessible en écriture : %s" % (label, d)})
            changed = os.path.normcase(os.path.abspath(new_data)) != os.path.normcase(os.path.abspath(cfg["dataDir"]))
            cfg["dataDir"], cfg["sharedDir"] = new_data, new_shared
            save_config(cfg)
            out = self.info(cfg)
            out["dataChanged"] = changed
            out["hasData"] = data_file(cfg).exists()
            return self._json(200, out)
        return self._json(404, {"error": "Inconnu"})


# ---------- fenêtre d'application ----------
def browser_candidates():
    if SYSTEM == "Windows":
        roots = [os.environ.get(k, "") for k in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")]
        rel = [r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"]
        return [str(Path(r) / x) for x in rel for r in roots if r]
    if SYSTEM == "Darwin":
        return ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
                str(Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
    return [shutil.which(x) or "" for x in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge")]


def open_window(url):
    for exe in browser_candidates():
        if exe and Path(exe).exists():
            try:
                subprocess.Popen([exe, "--app=" + url, "--new-window"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except Exception:
                pass
    webbrowser.open(url)


def running_instance(port):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/api/ping" % port, timeout=1.5) as r:
            return json.loads(r.read().decode("utf-8")).get("app") == "gabarit"
    except Exception:
        return False


def watchdog():
    start = time.time()
    while True:
        time.sleep(10)
        idle = time.time() - STATE["last_beat"]
        if STATE["got_beat"] and idle > 75:
            break  # toutes les fenêtres sont fermées
        if not STATE["got_beat"] and time.time() - start > 900:
            break  # aucune fenêtre ouverte depuis 15 min
    STATE["server"].shutdown()


def serve(open_browser=True, port=PORT):
    if not (APP_DIR / "index.html").exists():
        print("Fichier app/index.html introuvable à côté de gabarit.py.")
        sys.exit(1)
    if running_instance(port):
        print("Gabarit est déjà ouvert : nouvelle fenêtre.")
        if open_browser:
            open_window("http://127.0.0.1:%d/" % port)
        return
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError:
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    STATE["server"] = srv
    url = "http://127.0.0.1:%d/" % srv.server_address[1]
    cfg = load_config()
    Path(cfg["dataDir"]).mkdir(parents=True, exist_ok=True)
    print("Gabarit %s — %s" % (VERSION, url))
    print("Données : %s" % cfg["dataDir"])
    print("Fermez la fenêtre Gabarit (ou le bouton Quitter) pour arrêter.")
    threading.Thread(target=watchdog, daemon=True).start()
    if open_browser:
        threading.Timer(0.6, open_window, args=(url,)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    srv.server_close()


# ---------- manifeste pour Relais ----------
def manifest():
    files = []
    try:   # seuls les fichiers enregistrés dans le dépôt (pas les rapports de banc ni les données locales)
        suivis = set(subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n"))
    except Exception:
        suivis = None
    for p in sorted(ROOT.rglob("*")):
        rel_parts = p.relative_to(ROOT).parts
        if p.name.startswith("controle-") or rel_parts[0] in ("donnees", "dist") or (suivis is not None and p.is_file() and p.relative_to(ROOT).as_posix() not in suivis):
            continue
        if p.is_dir() or p.name in ("version.json", "CAHIER.md") or any(x.startswith(".") for x in rel_parts) or "__pycache__" in rel_parts:
            continue
        if rel_parts[0] in ("tests", "tools", "installateurs") or (rel_parts[0] == "app" and rel_parts[-1] != "index.html"):  # outils du dépôt, socle déjà recopié dans la page
            continue
        rel = p.relative_to(ROOT).as_posix()
        files.append({"chemin": rel, "taille": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    doc = {"logiciel": "gabarit", "nom": APP_NAME, "version": VERSION, "date": datetime.date.today().isoformat(),
           "depot": "didail84/gabarit-pl", "lancement": "gabarit.py", "python_min": "3.8", "fichiers": files}
    (ROOT / "version.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), "utf-8")
    print("version.json : %d fichiers" % len(files))


# ---------- installation ----------
def install():
    if SYSTEM == "Windows":
        dest = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / APP_NAME
    elif SYSTEM == "Darwin":
        dest = Path.home() / "Applications" / "Gabarit (fichiers)"
    else:
        dest = Path.home() / ".local" / "share" / "gabarit-app"
    if dest.resolve() != ROOT:
        if dest.exists():
            shutil.rmtree(dest / "app", ignore_errors=True)
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copytree(APP_DIR, dest / "app")
        for name in os.listdir(ROOT):
            src = ROOT / name
            if src.is_file():
                shutil.copy2(src, dest / name)
    target = dest / "gabarit.py"
    py = sys.executable
    if SYSTEM == "Windows":
        pyw = Path(py).with_name("pythonw.exe")
        exe = str(pyw if pyw.exists() else py)
        ico = str(dest / "gabarit.ico")

        def ps_str(s):
            return "'" + str(s).replace("'", "''") + "'"
        script = ""
        for folder in ("Desktop", "Programs"):
            script += ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut([IO.Path]::Combine([Environment]::GetFolderPath('%s'),'Gabarit.lnk'));"
                       "$s.TargetPath=%s;$s.Arguments=%s;$s.WorkingDirectory=%s;$s.IconLocation=%s;$s.Description='Itinéraires poids lourds';$s.Save();"
                       % (folder, ps_str(exe), ps_str('"%s"' % target), ps_str(dest), ps_str(ico)))
        enc = base64.b64encode(script.encode("utf-16-le")).decode()
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc], check=False)
        print("Raccourcis créés sur le Bureau et dans le menu Démarrer.")
        subprocess.Popen([exe, str(target)], cwd=str(dest))
    elif SYSTEM == "Darwin":
        app = Path.home() / "Applications" / "Gabarit.app"
        shutil.rmtree(app, ignore_errors=True)
        (app / "Contents" / "MacOS").mkdir(parents=True)
        (app / "Contents" / "Resources").mkdir(parents=True)
        launcher = app / "Contents" / "MacOS" / "Gabarit"
        launcher.write_text('#!/bin/bash\nexec "%s" "%s"\n' % (py, target), "utf-8")
        launcher.chmod(0o755)
        if (dest / "gabarit.icns").exists():
            shutil.copy2(dest / "gabarit.icns", app / "Contents" / "Resources" / "gabarit.icns")
        (app / "Contents" / "Info.plist").write_text("""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Gabarit</string><key>CFBundleDisplayName</key><string>Gabarit</string>
<key>CFBundleIdentifier</key><string>fr.didail84.gabarit</string><key>CFBundleVersion</key><string>%s</string>
<key>CFBundleShortVersionString</key><string>%s</string><key>CFBundleExecutable</key><string>Gabarit</string>
<key>CFBundleIconFile</key><string>gabarit.icns</string><key>CFBundlePackageType</key><string>APPL</string>
<key>LSMinimumSystemVersion</key><string>10.13</string><key>NSHighResolutionCapable</key><true/>
</dict></plist>
""" % (VERSION, VERSION), "utf-8")
        link = Path.home() / "Desktop" / "Gabarit"
        try:
            if link.is_symlink() or link.exists():
                link.unlink()
            link.symlink_to(app)
        except Exception:
            pass
        print("Gabarit installé dans Applications (dossier personnel), raccourci sur le Bureau.")
        subprocess.Popen(["open", str(app)])
    else:
        desk = Path.home() / ".local" / "share" / "applications"
        desk.mkdir(parents=True, exist_ok=True)
        (desk / "gabarit.desktop").write_text("[Desktop Entry]\nType=Application\nName=Gabarit\nComment=Itinéraires poids lourds\nExec=\"%s\" \"%s\"\nIcon=%s\nTerminal=false\nCategories=Utility;\n" % (py, target, dest / "gabarit.png"), "utf-8")
        print("Gabarit installé (menu des applications).")
        subprocess.Popen([py, str(target)])


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--manifest" in args:
        manifest()
    elif "--install" in args:
        install()
    else:
        p = PORT
        if "--port" in args:
            p = int(args[args.index("--port") + 1])
        serve(open_browser="--no-browser" not in args, port=p)
