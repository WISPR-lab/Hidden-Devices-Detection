"""Admission and retry handling for decoded station-to-AP frame tables."""
import csv
import numpy as np


def number(value):
    if value is None or str(value).strip()=='':return None
    return int(value)


def unicast(mac):
    try:
        parts=mac.split(':')
        return len(parts)==6 and all(len(p)==2 for p in parts) and not int(parts[0],16)&1 and int(''.join(parts),16)!=0
    except (ValueError,AttributeError):return False


class RetryDeduplicator:
    def __init__(self,lifetime_ns=500_000_000):
        self.lifetime_ns=lifetime_ns;self.seen={}

    def duplicate(self,key,now,retry):
        if key is None:return False
        previous=self.seen.get(key)
        if retry is True and previous is not None and 0<=now-previous<=self.lifetime_ns:return True
        self.seen[key]=now
        if len(self.seen)>100000:
            self.seen={k:v for k,v in self.seen.items() if now-v<=self.lifetime_ns}
        return False


def admitted_packets(path,interfaces):
    """The export retains resolved uplink headers, including null/retry frames.

    Other frames are represented only in the complete interface inventory and
    capture-support table. Admission below is unchanged; parseable bad FCS is
    retained, as in the source evaluation. Packet lengths exclude radiotap and
    include any reported FCS. No packet payloads or AP-forwarded copies are used.
    """
    times={m:[] for m in interfaces};lengths={m:[] for m in interfaces};dedup={}
    with path.open(newline='',encoding='utf-8') as f:
        for row in csv.DictReader(f):
            ta,ra,ap=row['transmitter'],row['receiver'],row['bssid']
            if not (number(row['type'])==2 and number(row['to_ds'])==1 and number(row['from_ds'])==0):continue
            if not all(unicast(v) for v in (ta,ra,ap)) or ta==ra or ra!=ap:continue
            subtype=number(row['subtype'])
            if subtype is None or not 0<=subtype<=15 or subtype&4:continue
            wire,cap,encap,radio=(number(row[k]) for k in ('wire_bytes','captured_bytes','encap','radiotap_bytes'))
            if encap==20:radio=0
            if wire is None or cap is None or radio is None or encap not in (20,23) or wire<=radio or cap!=wire or radio<0:continue
            length=wire-radio;now=int(row['time_ns'])
            seq,frag,tid=(number(row[k]) for k in ('sequence','fragment','qos_tid'))
            retry=number(row['retry']);retry=None if retry is None else bool(retry);qos=bool(subtype&8)
            valid=seq is not None and 0<=seq<4096 and frag is not None and 0<=frag<16 and (not qos or tid is not None and 0<=tid<16)
            key=(ta,ra,'qos' if qos else 'nonqos',tid if qos else None,seq,frag,length) if valid else None
            if ta not in dedup:dedup[ta]=RetryDeduplicator()
            if dedup[ta].duplicate(key,now,retry):continue
            if ta not in times:raise ValueError('Admitted transmitter absent from complete inventory')
            times[ta].append(now);lengths[ta].append(length)
    output={}
    for mac in interfaces:
        order=np.argsort(times[mac],kind='stable')
        output[mac]=(np.asarray(times[mac],dtype=np.int64)[order],np.asarray(lengths[mac],dtype=np.int64)[order])
    return output


def role(station_evidence,ap_evidence):
    if station_evidence and ap_evidence:return 'mixed_unsupported'
    if station_evidence:return 'station'
    if ap_evidence:return 'ap'
    return 'unknown'


def bin_trace(times,lengths,duration_ns,hazards):
    step=1_000_000_000;n=duration_ns//step+1
    index=times//step
    values=np.bincount(index,weights=lengths,minlength=n).astype(float)
    supported=np.ones(n,dtype=bool);supported[(np.arange(n)+1)*step>duration_ns]=False
    for a,z in hazards:
        first=max(0,a//step);last=min(n,(z+step-1)//step)
        supported[first:last]=False
    values[~supported]=np.nan
    unknown=[(i,min(i+1,duration_ns/step)) for i in np.flatnonzero(~supported) if min(i+1,duration_ns/step)>i]
    return values,unknown
