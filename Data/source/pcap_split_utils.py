"""Shared helpers for exporting per-device CSV files from Wi-Fi captures."""

from __future__ import annotations

import argparse
import os
from collections import defaultdict
from itertools import chain
from pathlib import Path
from typing import Dict, Iterable, Iterator, Literal

import pandas as pd

_DATA_PAYLOAD_SUBTYPES = {0, 1, 2, 3, 8, 9, 10, 11}
OutputMode = Literal["all_addresses", "sender_data"]


def build_parser(description: str) -> argparse.ArgumentParser:
    """Create a shared CLI parser for the packet-splitting scripts."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "pcap_path",
        help="Path to the source .pcap or .pcapng file.",
    )
    parser.add_argument(
        "--output-folder",
        default="output_csv",
        help="Directory where the per-MAC CSV files should be written.",
    )
    return parser


def split_pcap_by_mac(
    pcap_path: str | os.PathLike[str],
    out_dir: str | os.PathLike[str] = "output_csv",
    mode: OutputMode = "all_addresses",
) -> list[Path]:
    """Write one CSV per MAC address based on the selected export mode."""
    dot11_type, _ = _load_scapy_types()
    per_mac_rows: Dict[str, list[dict[str, object]]] = defaultdict(list)
    saw_packets = False

    for packet, first_timestamp in _iter_capture_packets(pcap_path):
        saw_packets = True
        if not packet.haslayer(dot11_type):
            continue

        dot11 = packet[dot11_type]
        output_macs = _addresses_for_mode(dot11, mode)
        if not output_macs:
            continue

        row = _build_row(packet, dot11, first_timestamp)
        for mac in output_macs:
            per_mac_rows[mac].append(row)

    if not saw_packets:
        print(f"Capture {pcap_path} is empty, nothing was written.")
        return []

    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    written_files: list[Path] = []
    for mac in sorted(per_mac_rows):
        rows = per_mac_rows[mac]
        if not rows:
            continue

        output_path = output_dir / f"{mac.replace(':', '').lower()}.csv"
        pd.DataFrame(rows).to_csv(output_path, index=False)
        print(f"Wrote {len(rows)} packets for {mac} -> {output_path}")
        written_files.append(output_path)

    return written_files


def _iter_capture_packets(
    pcap_path: str | os.PathLike[str],
) -> Iterator[tuple[object, float]]:
    """Yield packets together with the first packet timestamp for relative timing."""
    _, pcap_reader = _load_scapy_types()
    reader = pcap_reader(str(pcap_path))
    try:
        first_packet = next(reader)
    except StopIteration:
        reader.close()
        return

    first_timestamp = float(first_packet.time)
    try:
        for packet in chain([first_packet], reader):
            yield packet, first_timestamp
    finally:
        reader.close()


def _build_row(packet: object, dot11: object, first_timestamp: float) -> dict[str, object]:
    """Convert a packet into the row format shared by both export scripts."""
    return {
        "Time": round(float(packet.time) - first_timestamp, 6),
        "Source": dot11.addr2,
        "Destination": dot11.addr1,
        "Length": len(packet),
        "Protocol": "802.11",
    }


def _addresses_for_mode(dot11: object, mode: OutputMode) -> tuple[str, ...]:
    """Return the MAC addresses that should receive a copy of this packet row."""
    if mode == "sender_data":
        if dot11.type == 2 and dot11.subtype in _DATA_PAYLOAD_SUBTYPES and dot11.addr2:
            return (dot11.addr2,)
        return ()

    if mode == "all_addresses":
        return tuple(_unique_non_null_addresses(dot11.addr1, dot11.addr2, dot11.addr3, dot11.addr4))

    raise ValueError(f"Unsupported split mode: {mode}")


def _unique_non_null_addresses(*addresses: str | None) -> Iterable[str]:
    """Preserve header order while removing repeated or missing MAC addresses."""
    seen: set[str] = set()
    for address in addresses:
        if address is None or address in seen:
            continue
        seen.add(address)
        yield address


def _load_scapy_types() -> tuple[object, object]:
    """Import Scapy lazily so CLI help still works before dependencies are installed."""
    try:
        from scapy.layers.dot11 import Dot11
        from scapy.utils import PcapReader
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            "scapy is required for packet splitting. Install dependencies with `pip install -r requirements.txt`."
        ) from exc

    return Dot11, PcapReader
