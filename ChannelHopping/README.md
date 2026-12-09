# Channel hopping

## Fig. 22 trace-based emulation

From the repository root, run `python ChannelHopping/emulate.py` after installing
`requirements.txt`. It writes `emulation_results.csv` (observed versus expected)
and `emulation_per_camera.csv` (156 camera/classifier/grid outcomes and round
availability). The fixed grid uses 13 detection-mode cameras; 3MP and Square are
excluded, while Flat Square is included. All initial inputs are now present,
including the supplied unfiltered Nest CSV.

The runner executes only definition cells of the existing `ClfPhase.ipynb` and
`ClfSpike.ipynb`, then applies their ordinary camera workflows. It does not execute
other-cohort cells. ClfPhase uses unfiltered CSVs and adaptive follow-up rounds;
ClfSpike uses filtered CSVs and the existing ascending-round aggregation. Both
retain their original window origins, modulo hopping mask, rounded one-second
byte bins, thresholds and stopping rules. Actual folder delays are used (including
filtered Clock's 4.31 s and HDQ's 5.68 s). Nest uses the same generic ClfPhase
workflow because it has no dedicated notebook cell. Only debug plots are disabled.

Observed detections out of 13; expected values are in parentheses:

| Channels | ClfPhase, 10 ms | ClfPhase, 50 ms | ClfSpike, 10 ms | ClfSpike, 50 ms |
|---|---:|---:|---:|---:|
| 3 | 5 (13) | 5 (13) | 7 (7) | 6 (8) |
| 6 | 7 (7) | 2 (13) | 4 (4) | 4 (6) |
| 11 | 0 (3) | 1 (13) | 5 (5) | 3 (7) |

Four of twelve totals match; eight differ. No parameters or data were adjusted to
force agreement. All 156 cases ran. In 21 of 78 ClfPhase cases, the existing
workflow requests an absent follow-up and returns `Not Monitoring`; the CSV marks
these separately from detector-rule decisions. Counts for (3,10), (3,50), (6,10),
(6,50), (11,10), (11,50) are respectively 4, 5, 1, 3, 5, 3. Missing camera/gap
combinations are: BVVY 370; Blink 370; Flat Square 370; Geeni 160; Nanny 160/244/370;
Nest 118; Plug 244; Smoke 244/370; Tuya 76 (all seconds). No additional captures are
substituted. Missing-round negatives are limitations of the saved replay inputs,
not observed absence of a camera response. ClfSpike has no missing follow-ups.
These gaps explain some, but not all, disagreement with the expected table; the
remaining discrepancy is unresolved. This run does not validate the paper table.

This is deterministic trace masking, not a physical hopping capture. The notebook
fills unoccupied time bins with zeros and does not audit capture outages; the
runner preserves that limitation. Run environment: Python 3.11.9, NumPy 2.4.4,
pandas 3.0.2, SciPy 1.17.1, statsmodels 0.14.6. Numerical routines are reused
unchanged; independent checks compare representative notebook calls and arrays.

## Live pilot

From the repository root, run `python ChannelHopping/run.py`.
This live pilot uses a PC Wi-Fi adapter and one camera in detection mode,
with one replay per hopping setting and an earlier fixed-channel recording of
that replay. Packet yields are descriptive, not exact packet-loss measurements.
The common playback window is [0, 462 s); timing uses the existing host-clock
mapping and player-start estimate, not measured optical onset.

Camera-only CSVs retain accepted packet times and MAC-frame bytes. The original
filter kept non-null camera data frames on the monitored channel, excluded
indicated bad FCS, and collapsed retry duplicates within one second. No other
devices' frames or raw captures are included. The script writes `results.csv`
and the single figure `yield.png`.

| Dwell | Channels 1-13 | Channels 1/6/11 |
|---|---:|---:|
| 50 ms | 136/1769 = 7.69% | 541/1769 = 30.58% |
| 10 ms | 109/1769 = 6.16% | 302/1769 = 17.07% |
