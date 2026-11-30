"""Copy the committed Windows icon into a build-only asset."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "m-alloy-cal.ico"
target = ROOT / "build-assets" / "m-alloy-cal.ico"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(source.read_bytes())
print("Prepared application icon:", target)
