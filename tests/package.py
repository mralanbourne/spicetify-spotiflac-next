"""Bundle only the helper, its source, and documentation."""
from pathlib import Path
from platform import machine, system
from zipfile import ZipFile, ZIP_DEFLATED

os_name = {"Darwin": "macOS", "Linux": "Linux", "Windows": "Windows"}[system()]
arch = {"AMD64": "x64", "x86_64": "x64", "arm64": "arm64"}[machine()]
exe = "SpotiFLAC-Bridge" + (".exe" if os_name == "Windows" else "")
with ZipFile(f"dist/SpotiFLAC-Bridge-{os_name}-{arch}.zip", "w", ZIP_DEFLATED) as z:
    z.write(Path("dist") / exe, exe)
    for name in ("bridge.py", "README.md", "preview.png"):
        z.write(name)
