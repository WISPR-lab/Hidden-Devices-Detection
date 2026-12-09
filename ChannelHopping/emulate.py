"""Run the fixed Fig. 22 grid using the existing notebook definitions."""
import ast
import contextlib
import csv
import io
import json
from pathlib import Path
import sys
import warnings

sys.dont_write_bytecode = True
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CAMERAS = [
    ("Geeni", "geeni", "48a4fd38e623", "2.08", "2.08"),
    ("Nest", "nest", "64166686d6f0", "1.73", "1.73"),
    ("Wyze", "wyze", "2caa8ee23dcb", "1.97", "1.97"),
    ("Smoke", "smoke", "c88ad8607cee", "3.85", "3.85"),
    ("Smart Security", "smartsecurity", "7822884583c9", "1.36", "1.36"),
    ("Nanny", "nanny", "f0a882a7ad7a", "4.84", "4.84"),
    ("Blink", "blink", "b08ba8aa0ecc", "1.22", "1.22"),
    ("BVVY", "bvvy", "c8478c287584", "3.23", "3.23"),
    ("HDQ", "hdq", "021234dfcfad", "1.36", "5.68"),
    ("Plug", "plug", "c88ad8930653", "1.23", "1.23"),
    ("Clock", "clock", "9803cf8e85c9", "3.31", "4.31"),
    ("Tuya", "tuya", "145d3447bfc0", "1.32", "1.32"),
    ("Flat Square", "flatsquare", "18ef3a85c50e", "1.39", "1.39"),
]
EXPECTED = {
    (3, 10): (13, 7), (3, 50): (13, 8),
    (6, 10): (7, 4), (6, 50): (13, 6),
    (11, 10): (3, 5), (11, 50): (13, 7),
}


def definitions(classifier):
    """Execute definition cells only; no camera, plot, or other-cohort cells."""
    path = ROOT / "Data/source" / (classifier + ".ipynb")
    notebook = json.loads(path.read_text(encoding="utf-8"))
    namespace = {"pd": pd}
    indices = (1, 2, 4) if classifier == "ClfPhase" else (1, 2, 4, 5)
    for index in indices:
        tree = ast.parse("".join(notebook["cells"][index]["source"]))
        # Plotting is never requested. Avoid importing its cache-writing backend.
        tree.body = [node for node in tree.body
                     if not (isinstance(node, ast.Import) and
                             any(a.name.startswith("matplotlib") for a in node.names))]
        exec(compile(tree, path.relative_to(ROOT).as_posix(), "exec"), namespace)
    namespace["debug_mode"] = False
    namespace["enable_channel_hopping"] = True
    return namespace


def initial_path(camera, classifier):
    _, stem, mac, phase_delay, spike_delay = camera
    filtered = classifier == "ClfSpike"
    folder = "detection_csvs_withfilter" if filtered else "detection_csvs"
    delay = spike_delay if filtered else phase_delay
    return ROOT / "Data/processedData" / folder / f"{stem}_34_{delay}" / f"{mac}.csv"


def phase_camera(ns, camera, initial):
    """Same adaptive round loop as the ordinary camera notebook cells."""
    _, stem, mac, _, _ = camera
    interval, candidate = ns["INIT_INTERVAL"], initial
    rounds = []
    while True:
        delay = float(candidate.parent.name.split("_")[2])
        signal = ns["collect_network_traffic"](
            loading_from_disk=True, input_from_user=False,
            csv_filepath=str(candidate), start_delay=delay,
            interval=interval, num_actions=ns["NUM_ACTIONS"])
        action, ends = ns["generate_action"](interval, ns["NUM_ACTIONS"])
        action, ends = ns["add_startpadding_action_signal"](action, ends)
        status, cooldown = ns["evaluate_single_test_round"](action, signal)
        rounds.append(interval)
        if status != "Potentially Monitoring":
            return status, "detector_rule", rounds, ""
        interval = cooldown if cooldown is not None else (
            (ns["NUM_ACTIONS"] - 1) * interval +
            (ns["NUM_ACTIONS"] - 2) * ns["ACTION_DURATION"])
        matches = [p for p in sorted(initial.parent.parent.iterdir())
                   if p.is_dir() and len(p.name.split("_")) == 3
                   and p.name.split("_")[:2] == [stem, str(interval)]]
        if len(matches) > 1:
            raise RuntimeError(f"Ambiguous follow-up: {stem}, interval {interval}")
        if not matches:
            return "Not Monitoring", "missing_followup_folder_legacy_rule", rounds, interval
        candidate = matches[0] / f"{mac}.csv"
        if not candidate.is_file():
            return "Not Monitoring", "missing_followup_csv_legacy_rule", rounds, interval
        if interval in rounds:
            raise RuntimeError(f"Repeated adaptive interval: {stem}, {interval}")


def spike_camera(ns, camera, initial):
    mac = camera[2]
    result = ns["aggregate_rounds_for_camera"](
        root_path=str(initial.parent.parent), initial_glob=str(initial),
        init_interval_sec=ns["INIT_INTERVAL"], num_actions=ns["NUM_ACTIONS"],
        debug_mac=None)[mac]
    reason = "detector_rule" if "eval_details" in result else "missing_followup_csv_legacy_rule"
    return result["status"], reason, [r[1] for r in result["rounds_used"]], ""


def write_csv(name, rows):
    path = ROOT / "ChannelHopping" / name
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    missing = [initial_path(c, branch).relative_to(ROOT).as_posix()
               for c in CAMERAS for branch in ("ClfPhase", "ClfSpike")
               if not initial_path(c, branch).is_file()]
    if missing:
        raise SystemExit("Missing initial traces; grid not run: " + ", ".join(missing))
    definitions_by_branch = {b: definitions(b) for b in ("ClfPhase", "ClfSpike")}
    rows, summary = [], []
    for (channels, dwell_ms), expected_pair in EXPECTED.items():
        for index, branch in enumerate(("ClfPhase", "ClfSpike")):
            ns = definitions_by_branch[branch]
            ns["TIME_SCAN_PERCHANNEL"] = dwell_ms / 1000.0
            ns["NUM_TOTAL_CHANNEL"] = channels
            subset = []
            for camera in CAMERAS:
                initial = initial_path(camera, branch)
                with contextlib.redirect_stdout(io.StringIO()), warnings.catch_warnings():
                    warnings.simplefilter("ignore", FutureWarning)
                    function = phase_camera if branch == "ClfPhase" else spike_camera
                    status, reason, rounds, required = function(ns, camera, initial)
                row = dict(channels=channels, dwell_ms=dwell_ms, classifier=branch,
                           camera=camera[0], status=status, detected=int(status == "Monitoring"),
                           reason=reason, intervals_used=";".join(map(str, rounds)),
                           missing_interval=required, initial_input=initial.relative_to(ROOT).as_posix())
                rows.append(row)
                subset.append(row)
            observed = sum(r["detected"] for r in subset)
            expected = expected_pair[index]
            summary.append(dict(channels=channels, dwell_ms=dwell_ms, classifier=branch,
                                detected=observed, cameras=len(subset), expected=expected,
                                difference=observed - expected,
                                missing_followup=sum(r["reason"] != "detector_rule" for r in subset)))
            print(f"{branch}: N={channels}, dwell={dwell_ms} ms: {observed}/13; expected {expected}/13", flush=True)
    assert len(rows) == 156 and len(summary) == 12
    write_csv("emulation_per_camera.csv", rows)
    write_csv("emulation_results.csv", summary)


if __name__ == "__main__":
    main()
