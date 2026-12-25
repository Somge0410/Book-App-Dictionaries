"""Packt die fertigen Wörterbücher als ZIP nach ../dictionaries und nennt Größe und Prüfsumme für die App.

Aufruf:  python pack.py <Ordner mit den .dictionary-Dateien>
"""
import hashlib
import os
import sys
import zipfile

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dictionaries")

for language in ["de", "en", "es", "fr", "it"]:
    name = language + ".dictionary"
    # Ein festes Datum, damit gleicher Inhalt dieselbe Datei ergibt.
    info = zipfile.ZipInfo(name, (2026, 12, 25, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    path = os.path.join(OUT, name + ".zip")
    with open(os.path.join(sys.argv[1], name), "rb") as file, zipfile.ZipFile(path, "w") as archive:
        archive.writestr(info, file.read(), compresslevel=9)
    with open(path, "rb") as file:
        data = file.read()
    print(language, len(data), hashlib.sha256(data).hexdigest())
