"""Compile the production AppleScript with Apple's scripting dictionary."""
import runpy
import subprocess
from pathlib import Path

source = runpy.run_path("bridge.py")["MAC"]
subprocess.run(["osacompile", "-o", "receiver.scpt", "-e", source], check=True)
Path("receiver.scpt").unlink()
