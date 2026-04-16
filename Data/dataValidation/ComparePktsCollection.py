"""Compare protocol counts between VPN-decoded and Wi-Fi sniffing captures."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BAR_WIDTH = 0.35
DEFAULT_TITLE = "Protocol Count Comparison Between Two Methods"


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line interface for packet collection comparison."""
    parser = argparse.ArgumentParser(
        description="Compare protocol counts between a VPN-decoded CSV and a Wi-Fi sniffing CSV."
    )
    parser.add_argument("vpn_csv", help="Path to the VPN-based CSV export.")
    parser.add_argument("sniffing_csv", help="Path to the Wi-Fi sniffing CSV export.")
    parser.add_argument("--title", default=DEFAULT_TITLE, help="Chart title.")
    parser.add_argument("--physical-tcp-retransmissions", type=int, default=29)
    parser.add_argument("--tcp-retransmissions", type=int, default=0)
    parser.add_argument("--physical-udp-retransmissions", type=int, default=144)
    parser.add_argument("--physical-dns-retransmissions", type=int, default=11)
    return parser


def load_capture_csv(file_path: str | Path) -> pd.DataFrame:
    """Load a capture CSV and drop raw 802.11 frames before comparison."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Capture CSV not found: {path}")

    dataframe = pd.read_csv(path)
    return dataframe[dataframe["Protocol"] != "802.11"].copy()


def count_protocols(dataframe: pd.DataFrame) -> dict[str, int]:
    """Count how many packets belong to each protocol."""
    return dataframe["Protocol"].value_counts().to_dict()


def compare_protocol_counts(
    vpn_counts: dict[str, int],
    sniffing_counts: dict[str, int],
) -> pd.DataFrame:
    """Build a side-by-side comparison table for all protocols present."""
    all_protocols = sorted(set(vpn_counts) | set(sniffing_counts))
    comparison_rows = []

    for protocol in all_protocols:
        vpn_total = vpn_counts.get(protocol, 0)
        sniffing_total = sniffing_counts.get(protocol, 0)
        comparison_rows.append(
            {
                "Protocol": protocol,
                "VPN_Count": vpn_total,
                "Sniffing_Count": sniffing_total,
                "Difference": abs(sniffing_total - vpn_total),
            }
        )

    return pd.DataFrame(comparison_rows)


def plot_protocol_comparison(
    comparison_df: pd.DataFrame,
    title: str,
    retransmission_counts: dict[str, dict[str, int]],
) -> None:
    """Plot protocol totals and highlight known retransmission components."""
    fig, ax = plt.subplots(figsize=(12, 6))
    x_positions = np.arange(len(comparison_df))

    ax.bar(
        x_positions - BAR_WIDTH / 2,
        comparison_df["VPN_Count"],
        width=BAR_WIDTH,
        label="VPN",
        color="#4c72b0",
    )

    _draw_sniffing_bars(ax, comparison_df, x_positions, retransmission_counts)
    _annotate_differences(ax, comparison_df, x_positions)

    ax.set_xlabel("Protocol")
    ax.set_ylabel("Count")
    ax.set_title(title)
    ax.set_xticks(x_positions)
    ax.set_xticklabels(comparison_df["Protocol"], rotation=45, ha="right")
    ax.legend()

    ymin, ymax = ax.get_ylim()
    ax.set_ylim(ymin, ymax * 1.1 if ymax else 1)
    plt.tight_layout()
    plt.show()


def _draw_sniffing_bars(
    ax: plt.Axes,
    comparison_df: pd.DataFrame,
    x_positions: np.ndarray,
    retransmission_counts: dict[str, dict[str, int]],
) -> None:
    """Draw the Wi-Fi sniffing bars, optionally stacked with retransmission counts."""
    labels_seen: set[str] = set()

    for index, row in comparison_df.iterrows():
        bar_x = x_positions[index] + BAR_WIDTH / 2
        total = int(row["Sniffing_Count"])
        breakdown = retransmission_counts.get(row["Protocol"], {})

        physical = min(breakdown.get("physical", 0), total)
        transport = min(breakdown.get("transport", 0), max(total - physical, 0))
        regular = max(total - physical - transport, 0)

        ax.bar(
            bar_x,
            regular if breakdown else total,
            width=BAR_WIDTH,
            color="#ff7f0e",
            label=_legend_label("Wi-Fi sniffing", labels_seen),
        )

        if physical:
            ax.bar(
                bar_x,
                physical,
                width=BAR_WIDTH,
                bottom=regular,
                color="red",
                label=_legend_label("Physical retransmission", labels_seen),
            )
            _annotate_stack_value(ax, bar_x, regular + physical / 2, physical)

        if transport:
            ax.bar(
                bar_x,
                transport,
                width=BAR_WIDTH,
                bottom=regular + physical,
                color="blue",
                label=_legend_label("TCP retransmission", labels_seen),
            )
            _annotate_stack_value(ax, bar_x, regular + physical + transport / 2, transport)


def _annotate_differences(
    ax: plt.Axes,
    comparison_df: pd.DataFrame,
    x_positions: np.ndarray,
) -> None:
    """Show the absolute count difference above each protocol group."""
    for index, row in comparison_df.iterrows():
        peak = max(row["VPN_Count"], row["Sniffing_Count"])
        ax.text(
            x_positions[index],
            peak + 2,
            str(int(row["Difference"])),
            ha="center",
            fontsize=10,
            fontweight="bold",
        )


def _annotate_stack_value(ax: plt.Axes, x_position: float, y_position: float, value: int) -> None:
    """Place a centered label inside a retransmission stack segment."""
    ax.text(
        x_position,
        y_position,
        str(value),
        ha="center",
        va="center",
        fontsize=7,
        fontweight="bold",
        color="white",
    )


def _legend_label(label: str, labels_seen: set[str]) -> str:
    """Return a legend label once so repeated stacked bars do not duplicate it."""
    if label in labels_seen:
        return "_nolegend_"
    labels_seen.add(label)
    return label


def main() -> None:
    """Load both CSV exports and display the protocol comparison chart."""
    args = build_parser().parse_args()
    retransmission_counts = {
        "TCP": {
            "physical": args.physical_tcp_retransmissions,
            "transport": args.tcp_retransmissions,
        },
        "UDP": {"physical": args.physical_udp_retransmissions},
        "DNS": {"physical": args.physical_dns_retransmissions},
    }

    try:
        vpn_df = load_capture_csv(args.vpn_csv)
        sniffing_df = load_capture_csv(args.sniffing_csv)
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc

    comparison_df = compare_protocol_counts(
        count_protocols(vpn_df),
        count_protocols(sniffing_df),
    )
    plot_protocol_comparison(comparison_df, args.title, retransmission_counts)


if __name__ == "__main__":
    main()
