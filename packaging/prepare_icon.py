"""Decode the committed Base64 Windows icon into a build-only asset."""
from base64 import b64decode
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "assets" / "m-alloy-cal.ico.b64"
target = ROOT / "build-assets" / "m-alloy-cal.ico"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(b64decode(source.read_text(encoding="ascii")))
print("Prepared application icon:", target)
