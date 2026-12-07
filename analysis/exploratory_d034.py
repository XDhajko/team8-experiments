"""D-034 EXPLORATORY (post hoc, not pre-registered): Experiment A input tokens attributable to reading docs/.

Each read_file result for a path under docs/ enters the prompt of every later request of its session until the
harness's tool-result clearing (D-017) removes it (oldest tool results first; context_edits records how many tool
uses were cleared before each request). Its size in tokens is its character count times a characters-to-tokens
coefficient fitted on the run logs: across consecutive requests with no new clearing, the growth of the counted
prompt is regressed (least squares, no intercept) on the characters added as tool results, as visible assistant
output (text and tool inputs) and as thinking blocks (signature length, a proxy for thinking size, whose
text the transcript does not store). Attributed input = estimated size x number of later requests in
which the result was present. Shares are of the session's input (uncached + cache read + cache write).
"""
import argparse
import ast
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np

from analysis.analysis import SEED, write_csv

N_BOOT = 10_000


def _input(block):
    value = block.get("input")
    if isinstance(value, str):
        try:
            value = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            return {}
    return value if isinstance(value, dict) else {}


def _text(content):
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content if isinstance(part, dict))


def session_parts(transcript):
    """Per request k: prompt tokens, cleared tool uses, and the characters its reply adds to request k+1."""
    edits = transcript["context_edits"]
    replies, order, docs = [], {}, []  # docs: (tool-use position, reply index, chars, path)
    results = {}
    for message in transcript["messages"]:
        if message["role"] == "user" and isinstance(message["content"], list):
            for block in message["content"]:
                if block.get("type") == "tool_result":
                    results[block["tool_use_id"]] = len(_text(block.get("content", "")))
    for message in transcript["messages"]:
        if message["role"] != "assistant":
            continue
        k = len(replies)
        visible = thinking = tool_chars = 0
        for block in message["content"] if isinstance(message["content"], list) else []:
            kind = block.get("type")
            if kind == "text":
                visible += len(block.get("text", ""))
            elif kind == "thinking":
                thinking += len(block.get("signature", ""))
            elif kind == "tool_use":
                visible += len(str(block.get("input", "")))
                order[block["id"]] = len(order)
                chars = results.get(block["id"], 0)
                tool_chars += chars
                path = str(_input(block).get("path", ""))
                if block.get("name") == "read_file" and path.startswith("docs/"):
                    docs.append((order[block["id"]], k, chars, path))
        replies.append((tool_chars, visible, thinking))
    return edits, replies, docs


def fit_coefficients(transcripts):
    rows, growth = [], []
    for transcript in transcripts:
        edits, replies, _ = session_parts(transcript)
        for k in range(min(len(edits), len(replies)) - 1):
            if edits[k + 1]["cleared_tool_uses"] == edits[k]["cleared_tool_uses"]:
                rows.append(replies[k])
                growth.append(edits[k + 1]["prompt_tokens"] - edits[k]["prompt_tokens"])
    x, y = np.asarray(rows, float), np.asarray(growth, float)
    coef, *_ = np.linalg.lstsq(x, y, rcond=None)
    r2 = 1 - ((y - x @ coef) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return coef, r2, len(y)


def docs_overhead(transcript, per_char):
    edits, _, docs = session_parts(transcript)
    attributed, size = 0.0, 0.0
    for position, k, chars, _ in docs:
        tokens = chars * per_char
        size += tokens
        present = sum(1 for edit in edits[k + 1:] if position >= edit["cleared_tool_uses"])
        attributed += tokens * present
    return len(docs), size, attributed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("results"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sessions = []
    for log in sorted(args.results.glob("A-*.jsonl")):
        for line in log.read_text().splitlines():
            entry = json.loads(line)
            if entry["identity"]["step_kind"] == "baseline" or not entry["transcript_path"]:
                continue
            sessions.append((entry, json.loads(Path(entry["transcript_path"]).read_text())))
    coef, r2, n = fit_coefficients([t for _, t in sessions])
    per_char = coef[0]
    session_rows, per_run = [], defaultdict(lambda: defaultdict(float))
    for entry, transcript in sessions:
        i, u = entry["identity"], entry["usage"]
        reads, size, attributed = docs_overhead(transcript, per_char)
        session_input = u["uncached_input"] + u["cache_read"] + u["cache_write"]
        session_rows.append({"run_id": i["run_id"], "group": i["group"], "scenario": i["scenario"],
                             "step_index": i["step_index"], "cr_id": i["cr_id"] or "phase0",
                             "docs_reads": reads, "docs_result_tokens_est": round(size),
                             "docs_attributed_input": round(attributed), "session_input": session_input,
                             "session_total": u["total_tokens"],
                             "docs_share_of_input": attributed / session_input if session_input else None})
        run = per_run[i["run_id"]]
        run["group"], run["scenario"] = i["group"], i["scenario"]
        run["docs_reads"] += reads
        run["docs_attributed_input"] += attributed
        run["input"] += session_input
        run["cum10"] += u["total_tokens"]
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "d034_docs_reads_sessions.csv", session_rows)
    runs = [{"run_id": rid, **run, "docs_share_of_input": run["docs_attributed_input"] / run["input"]}
            for rid, run in sorted(per_run.items())]
    write_csv(args.out / "d034_docs_reads_runs.csv", runs)

    groups = defaultdict(list)
    for run in runs:
        groups[(run["scenario"], run["group"])].append(run)
    summary = []
    for (scenario, group), members in sorted(groups.items()):
        summary.append({"scenario": scenario, "group": group, "runs": len(members),
                        "median_docs_reads": median(r["docs_reads"] for r in members),
                        "median_docs_attributed_input": median(r["docs_attributed_input"] for r in members),
                        "median_input": median(r["input"] for r in members),
                        "median_share_of_input": median(r["docs_share_of_input"] for r in members),
                        "median_cum10": median(r["cum10"] for r in members)})
    write_csv(args.out / "d034_docs_reads_groups.csv", summary)

    rng = np.random.default_rng(SEED)
    gaps = []
    for scenario in ("stable", "volatile"):
        agile = groups[(scenario, "agile")]
        for other in ("lean", "bduf"):
            left = groups[(scenario, other)]
            cum = lambda rs: np.asarray([r["cum10"] for r in rs])
            over = lambda rs: np.asarray([r["docs_attributed_input"] for r in rs])
            gap = median(cum(left)) - median(cum(agile))
            over_gap = median(over(left)) - median(over(agile))
            li = rng.integers(len(left), size=(N_BOOT, len(left)))
            ai = rng.integers(len(agile), size=(N_BOOT, len(agile)))
            gap_d = np.median(cum(left)[li], 1) - np.median(cum(agile)[ai], 1)
            over_d = np.median(over(left)[li], 1) - np.median(over(agile)[ai], 1)
            share_d = np.where(gap_d != 0, over_d / gap_d, np.nan)
            lo, hi = np.percentile(share_d[np.isfinite(share_d)], [2.5, 97.5])
            gaps.append({"scenario": scenario, "comparison": f"{other}_vs_agile", "cum10_gap": gap,
                         "docs_overhead_gap": over_gap, "share_of_gap": over_gap / gap if gap else None,
                         "share_lo": lo, "share_hi": hi})
    write_csv(args.out / "d034_docs_reads_gaps.csv", gaps)
    (args.out / "d034_calibration.json").write_text(json.dumps(
        {"tokens_per_char_tool_result": coef[0], "tokens_per_char_visible": coef[1],
         "tokens_per_signature_char_thinking": coef[2], "r2": r2, "transitions": n}, indent=1))


if __name__ == "__main__":
    main()
