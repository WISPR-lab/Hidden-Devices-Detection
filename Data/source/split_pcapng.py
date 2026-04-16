"""Split a capture into one CSV per MAC address seen in each 802.11 header."""

from pcap_split_utils import build_parser, split_pcap_by_mac


def main() -> None:
    """Run the unfiltered export that copies a frame to every MAC in the header."""
    parser = build_parser(
        "Split a Wi-Fi capture into per-MAC CSV files using every 802.11 address present in each frame."
    )
    args = parser.parse_args()
    split_pcap_by_mac(args.pcap_path, args.output_folder, mode="all_addresses")


if __name__ == "__main__":
    main()
