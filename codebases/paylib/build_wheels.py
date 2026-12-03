"""Build the two pure-Python wheels locally with reproducible metadata."""

import base64
import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent


def build(major: int) -> Path:
    version = f"{major}.0.0"
    metadata = f"paylib-{version}.dist-info"
    files = {
        "paylib.py": (ROOT / f"v{major}" / "paylib.py").read_bytes(),
        f"{metadata}/METADATA": (
            f"Metadata-Version: 2.1\nName: paylib\nVersion: {version}\n"
            "Summary: Offline payment simulator\nRequires-Python: ==3.12.*\n"
        ).encode(),
        f"{metadata}/WHEEL": (
            b"Wheel-Version: 1.0\nGenerator: build_wheels.py\n"
            b"Root-Is-Purelib: true\nTag: py3-none-any\n"
        ),
    }
    record_path = f"{metadata}/RECORD"
    record = io.StringIO(newline="")
    writer = csv.writer(record, lineterminator="\n")
    for name, data in files.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest())
        writer.writerow((name, f"sha256={digest.decode().rstrip('=')}", len(data)))
    writer.writerow((record_path, "", ""))
    files[record_path] = record.getvalue().encode()

    wheelhouse = ROOT / "wheelhouse"
    wheelhouse.mkdir(exist_ok=True)
    wheel = wheelhouse / f"paylib-{version}-py3-none-any.whl"
    with ZipFile(wheel, "w") as archive:
        for name, data in files.items():
            archive.writestr(ZipInfo(name), data)
    return wheel


if __name__ == "__main__":
    for major in (1, 2):
        print(build(major))
