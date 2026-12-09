"""Run the compact SnoopDog-inspired baseline from the repository root."""
from pathlib import Path
import csv,json,sys
sys.dont_write_bytecode=True
import numpy as np
from model import extract,decide
from packets import admitted_packets,bin_trace,role,unicast

HERE=Path(__file__).resolve().parent


def read_csv(path):
    with path.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))


def save_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def binary(original,reason):
    if original=='Monitoring':
        if reason!='recurrence_pass':raise ValueError('Invalid positive outcome')
        return 'Monitoring'
    if original in ('Not Monitoring','Insufficient observation','Unavailable extraction','Not evaluated'):return 'Not Monitoring'
    raise ValueError('Unexpected outcome is an execution failure')


def main():
    cfg=json.loads((HERE/'config.json').read_text(encoding='utf-8'))
    recordings=read_csv(HERE/'data/recordings.csv');inventory=read_csv(HERE/'data/interfaces.csv')
    support=read_csv(HERE/'data/support.csv')
    if len(recordings)!=14 or len({r['camera'] for r in recordings})!=14:raise ValueError('Expected one ordinary acquisition per camera')
    targets={r['camera_mac'] for r in recordings};all_environment=set();station_environment=set()
    results=[];camera_results=[];environmental_alerts=[];role_counts={};original_counts={};env_rows=0;station_rows=0
    for recording in recordings:
        camera=recording['camera'];duration=int(recording['duration_ns'])
        candidates=[r for r in inventory if r['recording']==camera]
        if len({r['mac'] for r in candidates})!=len(candidates):raise ValueError('Duplicate interface inventory')
        streams=admitted_packets(HERE/'data/frames'/(camera+'.csv'),[r['mac'] for r in candidates])
        hazards=[(int(r['start_ns']),int(r['end_ns'])) for r in support if r['recording']==camera]
        for candidate in candidates:
            mac=candidate['mac'];kind=role(int(candidate['station_evidence']),int(candidate['ap_evidence']))
            if not unicast(mac):raise ValueError('Invalid inventory transmitter')
            is_target=mac==recording['camera_mac'];environmental=mac not in targets
            if not is_target and not environmental:raise ValueError('Unexpected incidental camera; review accounting')
            if environmental:
                all_environment.add(mac);env_rows+=1
                if kind=='station':station_environment.add(mac);station_rows+=1
            role_counts[kind]=role_counts.get(kind,0)+1
            if kind!='station':
                original='Not evaluated';reason='unsupported_role';status='not_applicable_unsupported_role'
                events=[];r={k:None for k in ('t1','t2','t3','tau','next_interval','observation_time_required')}
                meta={'T_seed':None,'T_expand':None}
            else:
                values,unknown=bin_trace(*streams[mac],duration,hazards)
                events,meta=extract(values,cfg['rho'],cfg['k'],cfg['merge_gap_seconds'],cfg['bin_seconds'])
                unknown.extend((e['onset'],e['end']) for e in events if e['boundary_candidate'] and not e['onset_uncertain'])
                status=meta['extraction_status']
                if status in ('baseline_unavailable','no_supported_complete_bins'):
                    original='Unavailable extraction' if status=='baseline_unavailable' else 'Insufficient observation'
                    reason=status;r={k:None for k in ('t1','t2','t3','tau','next_interval','observation_time_required')}
                else:
                    r=decide(events,duration/1e9,unknown,cfg['tolerance_fraction'],cfg['wait_seconds'],cfg['tolerance_floor_seconds'])
                    original=r['decision'];reason=r['reason']
            final=binary(original,reason);original_counts[original]=original_counts.get(original,0)+1
            result=dict(recording=camera,mac=mac,role=kind,is_target=is_target,final_decision=final,
                original_decision=original,reason=reason,extraction_status=status,
                admitted_packets=len(streams[mac][0]),candidate_events=len(events),eligible_events=sum(e['eligible'] for e in events),
                T_seed=meta['T_seed'],T_expand=meta['T_expand'],
                **{k:r[k] for k in ('t1','t2','t3','tau','next_interval','observation_time_required')})
            results.append(result)
            if is_target:camera_results.append(result)
            if environmental and final=='Monitoring':environmental_alerts.append(result)
    actual=dict(cameras_monitoring=sum(r['final_decision']=='Monitoring' for r in camera_results),cameras=len(camera_results),
        environmental_alerts=len(environmental_alerts),unique_environmental_interfaces=len(all_environment),
        unique_environmental_station_interfaces=len(station_environment))
    summary=dict(actual=actual,expected=cfg['expected'],matches_expected=actual==cfg['expected'],
        environmental_interface_recording_rows=env_rows,environmental_station_recording_rows=station_rows,
        roles_interface_recording_rows=role_counts,original_outcomes=original_counts,
        verified_nonmonitoring_denominator=0,false_positive_rate=None,
        note='Environmental alerts are unlabeled, not verified false positives. Interfaces are not necessarily physical devices.')
    output=HERE/'results';output.mkdir(exist_ok=True)
    save_csv(output/'cameras.csv',camera_results)
    # Only alert rows are needed in the compact release; the full interface
    # inventory remains input, and every interface is evaluated above.
    if environmental_alerts:save_csv(output/'environmental_alerts.csv',environmental_alerts)
    (output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))
    if not summary['matches_expected']:raise SystemExit('MISMATCH: actual results differ; no values were adjusted')


if __name__=='__main__':main()
