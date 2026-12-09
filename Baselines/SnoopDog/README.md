# SnoopDog-inspired timeout baseline

This offline adaptation tests SnoopDog's timeout-estimation step, **not its full
interactive protocol**: 14 ordinary continuous-motion recordings, one per camera,
plus every observed unicast environmental interface. Longer repeats are excluded.

| Step | Attribution |
|---|---|
| Estimate an interval from two traffic events during continuous movement | Specified by SnoopDog (§6.2.2) |
| Validate movement/inactivity and post-motion response; unavailable here | Specified by SnoopDog (§6.2.2) |
| Use continuous-motion-only recordings and outgoing MAC bytes in supported 1-second bins | Our choice |
| Two-pass extraction: rho=0.10 seeds; baseline mean+3 population standard deviations for expansion; merge supported gaps <=1 s | Our choice |
| Limit each initial wait to 300 s | Our choice |
| Check the next consecutive interval with tolerance max(2 s, 0.1*tau); no restart | Our choice |
| Map only supported recurrence passes to Monitoring; other expected outcomes to Not Monitoring | Our choice |

Run from the repository root with the root dependencies installed:

```text
python Baselines/SnoopDog/run.py
```

Expected: **3/14 cameras Monitoring (Clock, Nanny, Smart Security), 11 missed;
1 unidentified environmental alert in Nest; 1,973 unique environmental interfaces,
including 1,341 station interfaces tested.** Interfaces are not necessarily physical
devices. No verified non-monitoring labels exist; false-positive rate is unavailable.

`data/frames/` retains payload-free uplink headers for admission/retry handling.
`interfaces.csv` includes management-only transmitters and role evidence;
`recordings.csv` supplies bounds/camera identities; `support.csv` retains unknown
coverage. Times are capture-relative integer nanoseconds (optional digit separators).
Non-camera addresses are consistently randomized; no mapping is included.
`results/` holds the camera table, environmental alert and summary.

Statistics use the full recording offline. Unknown/incomplete bins stay unknown;
unobserved onsets are ineligible; empty baselines are unavailable. AP/unsupported
roles are inventoried but not station-tested. Original reasons accompany binary
outputs; errors remain errors. Not Monitoring means this criterion was not met,
not verified non-monitoring. Intervals are traffic-derived, not hardware cooldowns.
