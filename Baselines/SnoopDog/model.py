"""Frozen two-pass extraction and timeout/recurrence adaptation."""
import numpy as np
from scipy.signal import find_peaks

def runs(mask):
    edges = np.diff(np.r_[False, np.asarray(mask, dtype=bool), False].astype(int))
    return list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)))

def decide(events, observation_end, unknown_intervals=(), tolerance_fraction=.1,
           wait_seconds=300., tolerance_floor=2.):
    """Rule time is an offline temporal requirement, never online latency.

    A missing earlier event cannot be ruled out across unsupported time. Decision
    support therefore starts at capture zero, including all inter-event gaps.
    Events at either waiting boundary are inclusive. A later t3 is retained as
    diagnostic evidence but does not undo recurrence_missing at its deadline.
    """
    eligible = [e for e in events if e.get('eligible', True)]
    eligible.sort(key=lambda e: e['onset'])
    out = dict(t1=None, t2=None, t3=None, tau=None, next_interval=None,
               recurrence_error=None, absolute_recurrence_error=None, epsilon=None,
               first_deadline=wait_seconds, second_deadline=None, recurrence_deadline=None,
               observation_time_required=None, estimation_status='not_estimated',
               decision='Insufficient observation', reason=None,
               selected_event_ids=[], observation_end=observation_end)

    def supported(until):
        if until > observation_end+1e-9:
            return False, 'recording_ends_before_required_time'
        # A point at a deadline is supported only if it is not inside unknown time.
        if any(a <= until and z > 0 and z > a for a,z in unknown_intervals):
            return False, 'unknown_capture_coverage_before_required_time'
        return True, ''

    def finish(decision, reason, at):
        out['observation_time_required'] = at
        valid, support_reason = supported(at)
        out['decision'] = decision if valid else 'Insufficient observation'
        out['reason'] = reason if valid else support_reason
        return out

    if not eligible or eligible[0]['onset'] > wait_seconds:
        return finish('Not Monitoring', 'no_first_event_within_300s', wait_seconds)
    e1 = eligible[0]; t1 = e1['onset']
    out.update(t1=t1, second_deadline=t1+wait_seconds,
               selected_event_ids=[e1.get('event_id', 1)])
    if not supported(t1)[0]:
        return finish('Insufficient observation', '', t1)
    if len(eligible) < 2 or eligible[1]['onset'] > t1+wait_seconds:
        return finish('Not Monitoring', 'no_second_event_within_300s', t1+wait_seconds)
    e2 = eligible[1]; t2=e2['onset']
    out.update(t2=t2); out['selected_event_ids'].append(e2.get('event_id', 2))
    if not supported(t2)[0]:
        return finish('Insufficient observation', '', t2)
    tau=t2-t1; epsilon=max(tolerance_floor, tolerance_fraction*tau)
    deadline=t2+min(wait_seconds, tau+epsilon)
    out.update(tau=tau, epsilon=epsilon, estimation_status='estimated', recurrence_deadline=deadline)
    if len(eligible) >= 3:
        e3=eligible[2]; t3=e3['onset']; delta=t3-t2
        out.update(t3=t3, next_interval=delta, recurrence_error=delta-tau,
                   absolute_recurrence_error=abs(delta-tau))
        out['selected_event_ids'].append(e3.get('event_id',3))
        if t3 <= deadline+1e-9:
            passed=abs(delta-tau) <= epsilon+1e-9 and delta <= wait_seconds+1e-9
            return finish('Monitoring' if passed else 'Not Monitoring',
                          'recurrence_pass' if passed else 'recurrence_mismatch', t3)
    return finish('Not Monitoring', 'recurrence_missing', deadline)

def extract(values, rho=.10, k=3., merge_gap_seconds=1., bin_seconds=1.):
    x = np.asarray(values, dtype=float)
    if x.ndim != 1 or np.any(x[np.isfinite(x)] < 0):
        raise ValueError('Expected nonnegative 1-D MAC bytes or NaN unknown bins')
    if not (0 < rho <= 1 and k >= 0 and merge_gap_seconds >= 0 and bin_seconds > 0):
        raise ValueError('Invalid extraction parameters')
    valid = np.isfinite(x)
    meta = dict(extraction_status='ok', supported_bins=int(valid.sum()),
                maximum_bytes=None, T_seed=None, baseline_count=0, mu_base=None,
                sigma_base=None, T_expand=None, expand_exceeds_seed=False,
                seed_segments=0, seed_bins=0, candidate_events=0, eligible_events=0)
    if not valid.any():
        meta['extraction_status'] = 'no_supported_complete_bins'
        return [], meta
    maximum = float(x[valid].max())
    seed_threshold = rho * maximum
    meta.update(maximum_bytes=maximum, T_seed=seed_threshold)
    if maximum == 0:
        meta['extraction_status'] = 'all_zero_supported_trace'
        return [], meta
    seed = valid & (x > 0) & (x >= seed_threshold)
    segments = runs(seed)
    meta.update(seed_segments=len(segments), seed_bins=int(seed.sum()))
    baseline = x[valid & (x < seed_threshold)]
    meta['baseline_count'] = len(baseline)
    if not len(baseline):
        meta['extraction_status'] = 'baseline_unavailable'
        return [], meta
    mu, sigma = float(baseline.mean()), float(baseline.std(ddof=0))
    expand_threshold = mu + k*sigma
    meta.update(mu_base=mu, sigma_base=sigma, T_expand=expand_threshold,
                expand_exceeds_seed=expand_threshold > seed_threshold)
    expansion = valid & (x > 0) & (x >= expand_threshold)
    expanded = []
    for a, z in segments:
        a, z = int(a), int(z)
        while a > 0 and expansion[a-1]:
            a -= 1
        while z < len(x) and expansion[z]:
            z += 1
        expanded.append((a, z))
    merged = []
    for a, z in sorted(expanded):
        if merged:
            last = merged[-1][1]
            overlap = a <= last
            bridge = (a-last)*bin_seconds <= merge_gap_seconds+1e-12 and \
                     valid[last:a].all() and (~expansion[last:a]).all()
            if overlap or bridge:
                merged[-1][1] = max(last, z)
                continue
        merged.append([a, z])
    # Only boundary qualification uses peak topology. No height/prominence gate
    # is imposed in addition to seed/expand rules. Flat tops must be enclosed by
    # observed lower values; scipy supplies no synthetic boundary samples.
    interior_seed_peaks = []
    for a, z in runs(valid):
        peaks, _ = find_peaks(x[a:z], plateau_size=True)
        interior_seed_peaks.extend(int(a+p) for p in peaks if seed[a+p])
    events = []
    for a, z in merged:
        onset_uncertain = a == 0 or not valid[a-1]
        end_uncertain = z == len(x) or not valid[z]
        enclosed = [p for p in interior_seed_peaks if a <= p < z]
        boundary_candidate = (onset_uncertain or end_uncertain) and not enclosed
        eligible = not onset_uncertain and not boundary_candidate
        reason = 'unobserved_onset' if onset_uncertain else \
                 'boundary_peak_not_confirmed' if boundary_candidate else ''
        peak = a + int(np.argmax(x[a:z]))
        events.append(dict(event_id=len(events)+1, onset=a*bin_seconds,
            end=z*bin_seconds, bin_start=a, bin_stop=z,
            bin_span_seconds=(z-a)*bin_seconds, bytes=float(x[a:z].sum()),
            peak_time=peak*bin_seconds, peak_height=float(x[peak]),
            seed_bin_indices=[int(i) for i in range(a,z) if seed[i]],
            enclosed_seed_peak_indices=enclosed, onset_uncertain=bool(onset_uncertain),
            end_uncertain=bool(end_uncertain), boundary_candidate=bool(boundary_candidate),
            eligible=bool(eligible), exclusion_reason=reason,
            onset_resolution_seconds=bin_seconds))
    meta.update(candidate_events=len(events), eligible_events=sum(e['eligible'] for e in events))
    return events, meta
