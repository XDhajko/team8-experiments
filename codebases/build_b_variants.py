"""Generate each Experiment B variant by applying its debt patches to C0."""

import argparse
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
VARIANTS = {
    "b_d1only": ("D1",),
    "b_d2only": ("D2",),
    "b_d3only": ("D3",),
    "b_cdebt": ("D1", "D2", "D3"),
}
IGNORE = shutil.ignore_patterns(
    ".git", ".venv", ".pytest_cache", "__pycache__", "data", "run",
)


def copy_baseline(destination: Path) -> None:
    shutil.copytree(ROOT / "b_c0", destination, ignore=IGNORE)


def build_variants(output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="team8-b-") as directory:
        staging = Path(directory)
        for variant, debts in VARIANTS.items():
            shop = staging / variant
            copy_baseline(shop)
            patches = [ROOT / "b_patches" / f"{debt}.patch" for debt in debts]
            subprocess.run(["git", "apply", "--whitespace=error", *patches], cwd=shop, check=True)

        for variant in VARIANTS:
            target = output / variant
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(staging / variant, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT,
        help="directory in which to replace the four generated variant trees",
    )
    build_variants(parser.parse_args().output.resolve())
