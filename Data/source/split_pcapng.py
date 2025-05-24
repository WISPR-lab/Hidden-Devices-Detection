import os
from collections import defaultdict
from scapy.layers.dot11 import Dot11
from scapy.utils import PcapReader
import pandas as pd

def split_pcap_by_mac(pcap_path, out_dir="output_csv"):
    # 1) open pcap reader (streaming)
    reader = PcapReader(pcap_path)
    try:
        first_pkt = next(reader)
    except StopIteration:
        print("Empty pcap, aborting.")
        return

    first_ts = first_pkt.time

    # 2) prepare a mapping: mac → list of row‐dicts
    per_mac = defaultdict(list)

    # handle the first packet
    packets = [first_pkt]  # to reuse the same handling code
    packets.extend(reader)  # continue reading the rest

    for pkt in packets:
        if not pkt.haslayer(Dot11):
            continue

        dot11 = pkt[Dot11]
        # compute shared row values once
        rel_time = round(pkt.time - first_ts, 6)
        src = dot11.addr2
        dst = dot11.addr1
        length = len(pkt)
        row = {
            "Time":     rel_time,
            "Source":   src,
            "Destination": dst,
            "Length":   length,
            "Protocol": "802.11"
        }

        # for each non‐None address in the header, append the same row
        for addr in {dot11.addr1, dot11.addr2, dot11.addr3, dot11.addr4} - {None}:
            per_mac[addr].append(row)

    reader.close()

    # 3) write out one CSV per MAC
    os.makedirs(out_dir, exist_ok=True)
    for mac, rows in per_mac.items():
        if not rows:
            continue
        df = pd.DataFrame(rows)
        safe_mac = mac.replace(":", "").lower()
        out_path = os.path.join(out_dir, f"{safe_mac}.csv")
        df.to_csv(out_path, index=False)
        print(f" → {len(df)} packets for {mac} → {out_path}")
        
if __name__ == "__main__":
    # 1) Predefined path to your pcapng file:
    pcap_path = "../rawData/StreamingMode/smoke/SmokeSniffing118.pcapng"
    # 2) (Optionally) customize output folder:
    output_folder = "../processedData/streaming_csvs/smoke_118_1.83"

    split_pcap_by_mac(pcap_path, output_folder)
