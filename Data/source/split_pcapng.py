import os
from scapy.all import rdpcap
from scapy.layers.dot11 import RadioTap, Dot11
import pandas as pd

import os
from scapy.all import rdpcap
from scapy.layers.dot11 import RadioTap, Dot11
import pandas as pd

def split_pcap_by_mac(pcap_path, out_dir="output_csv"):
    # 1) read packets
    packets = rdpcap(pcap_path)
    print(f"Loaded {len(packets)} packets from {pcap_path!r}\n")

    if not packets:
        print("No packets found, aborting.")
        return

    # anchor time to first packet
    first_ts = packets[0].time

    # DEBUG: show first few summaries
    print("=== Packet summaries (first 5) ===")
    for i, pkt in enumerate(packets[:5]):
        print(f"Pkt {i:>2}: {pkt.summary()}")
    print("==================================\n")

    # 2) collect all MACs seen in any Dot11.addr field
    macs = set()
    for pkt in packets:
        if pkt.haslayer(RadioTap) and pkt.haslayer(Dot11):
            dot11 = pkt[Dot11]
            for addr in (dot11.addr1, dot11.addr2, dot11.addr3, dot11.addr4):
                if addr:
                    macs.add(addr)
    print(f"Found {len(macs)} unique MAC addresses in 802.11 headers\n")

    # 3) prepare output directory
    os.makedirs(out_dir, exist_ok=True)

    # 4) for each MAC, collect packets where it appears in any addr field
    for mac in macs:
        rows = []
        for pkt in packets:
            if pkt.haslayer(RadioTap) and pkt.haslayer(Dot11):
                dot11 = pkt[Dot11]
                addrs = (dot11.addr1, dot11.addr2, dot11.addr3, dot11.addr4)
                if mac in addrs:
                    # compute relative time
                    rel_time = pkt.time - first_ts
                    rows.append({
                        "Time":        round(rel_time, 6),   # 6 dp like Wireshark
                        "Source":      dot11.addr2,
                        "Destination": dot11.addr1,
                        "Length":      len(pkt),
                        "Protocol":    "802.11"              # constant label
                    })

        if not rows:
            continue

        df = pd.DataFrame(rows)
        safe_mac = mac.replace(":", "").lower()
        out_path = os.path.join(out_dir, f"{safe_mac}.csv")
        df.to_csv(out_path, index=False)
        print(f"  → {len(df)} packets for {mac} → {out_path}")
        
if __name__ == "__main__":
    # 1) Predefined path to your pcapng file:
    pcap_path = "../rawData/StreamingMode/smoke/SmokeSniffing118.pcapng"
    # 2) (Optionally) customize output folder:
    output_folder = "../processedData/streaming_csvs/smoke_118_1.83"

    split_pcap_by_mac(pcap_path, output_folder)
