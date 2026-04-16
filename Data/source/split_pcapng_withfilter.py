"""Split a capture into one CSV per sender MAC for payload-carrying data frames."""

from pcap_split_utils import build_parser, split_pcap_by_mac


def main() -> None:
    """Run the filtered export that keeps only payload-carrying 802.11 data frames."""
    parser = build_parser(
        "Split a Wi-Fi capture into per-sender CSV files using only payload-carrying 802.11 data frames."
    )
    args = parser.parse_args()
    split_pcap_by_mac(args.pcap_path, args.output_folder, mode="sender_data")


if __name__ == "__main__":
    main()
