#!/usr/bin/env python3
"""Fabrique les installateurs directs de Gabarit à partir des fichiers listés dans version.json.
   dist/sortie/Gabarit-Mac.zip        (Gabarit.app à glisser dans Applications)
   dist/sortie/Gabarit-Linux.deb      (Ubuntu, Debian, Mint, OpenMediaVault)
   dist/sortie/Gabarit-Linux.tar.gz   (toutes distributions : script d'installation)
   dist/windows/src/                  (fichiers prêts pour l'installateur Windows, Python ajouté par GitHub Actions)
   dist/mac/Gabarit.app               (repris par le poste Mac de GitHub pour le .dmg)
Usage : python3 tools/fabriquer-installateurs.py   (sous Linux : dpkg-deb nécessaire pour le .deb)"""
import json, os, shutil, stat, subprocess, sys, tarfile, zipfile
from pathlib import Path

R = Path(__file__).resolve().parent.parent
I = R / "installateurs"
D = R / "dist"
doc = json.loads((R / "version.json").read_text("utf-8"))
V = doc["version"]
FICHIERS = [f["chemin"] for f in doc["fichiers"]] + ["version.json"]
EXEC = (".command", ".sh", ".py")


def copier_kit(dest: Path):
    for rel in FICHIERS:
        src, cible = R / rel, dest / rel
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, cible)
        mode = 0o755 if rel.endswith(EXEC) else 0o644
        os.chmod(cible, mode)


def zipper(dossier: Path, archive: Path):
    """Zip qui garde les droits d'exécution (indispensable pour Gabarit.app)."""
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(dossier.rglob("*")):
            arc = p.relative_to(dossier.parent).as_posix()
            info = zipfile.ZipInfo(arc + ("/" if p.is_dir() else ""), __import__("time").localtime(p.stat().st_mtime)[:6])
            info.create_system = 3
            mode = stat.S_IMODE(p.stat().st_mode)
            info.external_attr = ((stat.S_IFDIR if p.is_dir() else stat.S_IFREG) | mode) << 16
            if p.is_dir():
                info.external_attr |= 0x10
                z.writestr(info, b"")
            else:
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, p.read_bytes())


shutil.rmtree(D, ignore_errors=True)
sortie = D / "sortie"
sortie.mkdir(parents=True)

# ---------- Mac : Gabarit.app ----------
app = D / "mac" / "Gabarit.app"
(app / "Contents" / "MacOS").mkdir(parents=True)
res = app / "Contents" / "Resources"
copier_kit(res / "gabarit")
shutil.copy2(R / "gabarit.icns", res / "gabarit.icns")
shutil.copy2(I / "mac" / "Gabarit", app / "Contents" / "MacOS" / "Gabarit")
os.chmod(app / "Contents" / "MacOS" / "Gabarit", 0o755)
(app / "Contents" / "Info.plist").write_text((I / "mac" / "Info.plist").read_text("utf-8").replace("@VERSION@", V), "utf-8")
(app / "Contents" / "PkgInfo").write_text("APPL????", "ascii")
zipper(app, sortie / "Gabarit-Mac.zip")
print("Mac    : Gabarit-Mac.zip")

# ---------- Linux : paquet .deb ----------
deb = D / "deb"
copier_kit(deb / "opt" / "gabarit")
(deb / "usr" / "bin").mkdir(parents=True)
shutil.copy2(I / "linux" / "gabarit", deb / "usr" / "bin" / "gabarit")
os.chmod(deb / "usr" / "bin" / "gabarit", 0o755)
(deb / "usr" / "share" / "applications").mkdir(parents=True)
shutil.copy2(I / "linux" / "gabarit.desktop", deb / "usr" / "share" / "applications" / "gabarit.desktop")
(deb / "usr" / "share" / "pixmaps").mkdir(parents=True)
shutil.copy2(R / "gabarit.png", deb / "usr" / "share" / "pixmaps" / "gabarit.png")
(deb / "DEBIAN").mkdir()
taille = sum(p.stat().st_size for p in deb.rglob("*") if p.is_file()) // 1024 + 1
(deb / "DEBIAN" / "control").write_text((I / "linux" / "control").read_text("utf-8").replace("@VERSION@", V).rstrip("\n") + "\nInstalled-Size: %d\n" % taille, "utf-8")
for p in deb.rglob("*"):
    if p.is_dir():
        os.chmod(p, 0o755)
    elif p.parent.name == "DEBIAN":
        os.chmod(p, 0o644)
if shutil.which("dpkg-deb"):
    subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", str(deb), str(sortie / "Gabarit-Linux.deb")], check=True, stdout=subprocess.DEVNULL)
    print("Linux  : Gabarit-Linux.deb")
else:
    print("Linux  : dpkg-deb absent, .deb non fabriqué", file=sys.stderr)

# ---------- Linux : archive avec script d'installation ----------
lin = D / "linux" / ("Gabarit-%s-Linux" % V)
copier_kit(lin)
with tarfile.open(sortie / "Gabarit-Linux.tar.gz", "w:gz") as t:
    def proprietaire(ti):
        ti.uid = ti.gid = 0; ti.uname = ti.gname = ""
        return ti
    t.add(lin, arcname=lin.name, filter=proprietaire)
print("Linux  : Gabarit-Linux.tar.gz")

# ---------- Windows : fichiers à mettre dans l'installateur ----------
copier_kit(D / "windows" / "src")
print("Windows: dist/windows/src prêt (Python embarqué ajouté par GitHub Actions)")
