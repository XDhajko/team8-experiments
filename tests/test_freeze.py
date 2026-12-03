"""WP12: the freeze manifest detects changed and added files; the secrets check finds tracked keys."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from freeze import MANIFEST, file_hashes, secrets, verify  # noqa: E402


def repo(tmp_path, files):
    for p, text in files.items():
        (tmp_path / p).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / p).write_text(text)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    return tmp_path


def test_manifest_verify_and_secrets(tmp_path):
    r = repo(tmp_path, {"a.py": "x = 1\n", "prereg/PROTOCOL.md": "p\n", MANIFEST: "{}"})
    manifest = {"files": file_hashes(r)}
    assert MANIFEST not in manifest["files"] and verify(r, manifest) == [] and secrets(r) == []
    (r / "a.py").write_text("x = 2\n")
    (r / "harness").mkdir()
    (r / "harness/.env").write_text("ANTHROPIC_API_KEY=sk-" + "ant-api03-" + "x" * 40 + "\n")
    subprocess.run(["git", "-C", str(r), "add", "-f", "-A"], check=True)
    assert verify(r, manifest) == ["changed: a.py", "added: harness/.env"]
    assert secrets(r) == ["harness/.env", "harness/.env"]  # by name and by content
