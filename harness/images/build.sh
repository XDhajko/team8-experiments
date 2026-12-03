#!/usr/bin/env bash
set -euo pipefail

images_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
repo=$(cd "$images_dir/../.." && pwd)
context=$(mktemp -d)
trap 'rm -rf "$context"' EXIT
mkdir "$context/wheelhouse" "$context/variants"
cp "$images_dir/Dockerfile" "$images_dir/requirements.txt" "$context/"
shopt -s nullglob
for wheel in "$repo"/codebases/paylib/wheelhouse/paylib-*.whl; do
    cp "$wheel" "$context/wheelhouse/"
done

build() {
    local target=$1 tag=$2
    shift 2
    docker build --target "$target" --tag "$tag" "$@" "$context"
    docker image inspect --format '{{index .RepoTags 0}} {{.Id}}' "$tag"
}

prepare_postgres() {
    local image
    image=$(PYTHONPATH="$repo" uv run --project "$repo" --no-sync python -c         'from harness.evaluate import POSTGRES_IMAGE; print(POSTGRES_IMAGE)')
    docker image inspect "$image" >/dev/null 2>&1 || docker pull "$image"
    docker image inspect --format '{{index .RepoDigests 0}} {{.Id}}' "$image"
}

if [[ ${1:-} == --shared-only && $# == 1 ]]; then
    build base team8/base
    build eval team8/eval
    prepare_postgres
    exit
fi
if (( $# )); then
    echo "Usage: $0 [--shared-only]" >&2
    exit 2
fi

variants=(a_skeleton b_c0 b_d1only b_d2only b_d3only b_cdebt)
for variant in "${variants[@]}"; do
    mkdir -p "$context/variants/$variant/project"
    touch "$context/variants/$variant/paylib.txt"
    # D-016: the project's dependency files, only to fill the image's uv cache (removed after the build step)
    cp "$repo/codebases/$variant/pyproject.toml" "$repo/codebases/$variant/uv.lock" "$context/variants/$variant/project/"
    if [[ -d $repo/codebases/$variant/wheelhouse ]]; then
        cp -r "$repo/codebases/$variant/wheelhouse" "$context/variants/$variant/project/"
    fi
    lock="$repo/codebases/$variant/uv.lock"
    if [[ ! -f $lock ]]; then
        echo "Missing $lock. Finish generating the codebases before building images." >&2
        exit 1
    fi
    if [[ $variant == b_* ]]; then
        PYTHONPATH="$repo" uv run --project "$repo" --no-sync python - "$lock" \
            > "$context/variants/$variant/paylib.txt" <<'PY'
from pathlib import Path
import sys
from harness.evaluate import _paylib_requirement

requirement = _paylib_requirement(Path(sys.argv[1]))
if requirement is None:
    raise SystemExit(f"No pinned paylib in {sys.argv[1]}")
print(requirement)
PY
    fi
done
build base team8/base
build eval team8/eval
for variant in "${variants[@]}"; do
    build variant "team8/$variant" --build-arg "CODEBASE=$variant"
done
prepare_postgres
