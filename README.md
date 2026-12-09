# Hidden Devices Detection

## Overview
This repository presents a subset of our experiments to illustrate how our two algorithms, ClfPhase and ClfSpike, apply to different scenarios and devices. The project combines:

- raw packet captures collected from different devices and scenarios
- processed per-device CSV exports
- exploratory notebooks for detection and streaming analysis
- utility scripts for packet splitting, validation, and test video generation

The repo is closer to a research workspace than a packaged library, so most workflows start from the scripts in `Data/source`, `Data/dataValidation`, and `createTestVideo`.

## Repository Layout
```text
Hidden-Devices-Detection/
|-- Baselines/SnoopDog/           # Offline timeout-estimation adaptation and compact inputs
|-- ChannelHopping/              # Trace-based emulation and live pilot analysis
|-- Data/
|   |-- rawData/
|   |   `-- DetectionMode/          # Raw pcapng captures grouped by device
|   |-- processedData/
|   |   |-- detection_csvs/         # Per-device CSV exports without frame filtering
|   |   |-- detection_csvs_withfilter/
|   |   `-- streaming_csvs/
|   |-- dataValidation/
|   |   `-- ComparePktsCollection.py
|   `-- source/
|       |-- split_pcapng.py
|       |-- split_pcapng_withfilter.py
|       |-- ClfPhase.ipynb
|       |-- ClfSpike.ipynb
|       |-- ClfPhase(Streaming).ipynb
|       |-- RealUnseenCamUnseenEnvClfPhase.ipynb
|       `-- RealUnseenCamUnseenEnvClfSpike.ipynb
|-- createTestVideo/
|   |-- rawVideos/
|   `-- generateRegularVideo.py
|-- requirements.txt
`-- README.md
```

## Setup
1. Clone the repository.
2. Create and activate a virtual environment.
3. Install the Python dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

If you want to run the notebooks, also install either `notebook` or `jupyterlab`.

## Main Workflows
- **SnoopDog baseline:** `python Baselines/SnoopDog/run.py` reproduces the 14-camera and environmental-interface comparison.
- **Channel hopping:** `python ChannelHopping/emulate.py` runs the Fig. 22 grid; `python ChannelHopping/run.py` recomputes the live-pilot yields. See its README for observed results and mismatches.

### 1. Generate a Test Video
`createTestVideo/generateRegularVideo.py` builds a synthetic video by alternating an 8-second action clip and a 1-second no-action clip.

Example:

```bash
python createTestVideo/generateRegularVideo.py --preset 118s --output createTestVideo/Video_118s.mp4
```

Available presets include `34s`, `76s`, `100s`, `118s`, `244s`, and `300s`.

### 2. Split a Capture into Per-MAC CSV Files(already done, just for reference)
Use the scripts in `Data/source` to convert a `.pcap` or `.pcapng` file into one CSV per MAC address.

Unfiltered export:
- `split_pcapng.py` writes a copy of each 802.11 frame to every MAC address found in that frame header.

Filtered export:
- `split_pcapng_withfilter.py` keeps only payload-carrying 802.11 data frames and attributes each packet to the sender MAC address (`addr2`).

Examples:

```bash
python Data/source/split_pcapng.py Data/rawData/DetectionMode/smoke/SmokeSniffing118.pcapng --output-folder Data/processedData/detection_csvs/smoke_118
python Data/source/split_pcapng_withfilter.py Data/rawData/DetectionMode/smoke/SmokeSniffing118.pcapng --output-folder Data/processedData/detection_csvs_withfilter/smoke_118
```

### 3. Validate Wi-Fi Sniffing Against VPN-Decoded Traffic(already done, just for reference)
`Data/dataValidation/ComparePktsCollection.py` compares protocol counts between two CSV exports and visualizes the difference. This is useful for checking whether Wi-Fi sniffing missed a meaningful number of packets after WPA2 decoding.

Example:

```bash
python Data/dataValidation/ComparePktsCollection.py path/to/VpnDecoded.csv path/to/WifiSniffing.csv --title "Smoke 118s Comparison"
```

You can also override retransmission counts:

```bash
python Data/dataValidation/ComparePktsCollection.py path/to/VpnDecoded.csv path/to/WifiSniffing.csv --physical-tcp-retransmissions 29 --tcp-retransmissions 0 --physical-udp-retransmissions 144 --physical-dns-retransmissions 11
```

### 4. Run the Analysis Notebooks
The notebooks in `Data/source` contain the exploratory detection logic used in the experiments:

- `ClfPhase.ipynb`: sequence-based hidden-device detection analysis
- `ClfSpike.ipynb`: spike-based hidden-device detection analysis
- `ClfPhase(Streaming).ipynb`: sequence-based streaming-mode analysis
- `RealUnseenCamUnseenEnvClfPhase.ipynb`: sequence-based algorithm evaluated on unseen cameras in an unseen environment
- `RealUnseenCamUnseenEnvClfSpike.ipynb`: spike-based algorithm evaluated on unseen cameras in an unseen environment

Open them with Jupyter and update the dataset paths inside the notebook cells as needed.

## Notes About the Data
- `Data/rawData/DetectionMode` contains the partial raw capture folders grouped by device name.
- `Data/processedData` contains generated CSV exports used by the notebooks and validation scripts.
- Some scripts can also be used with additional captures that are not checked into the repo, as long as they follow the same capture or CSV structure.

## Dependencies
The current Python dependencies are listed in `requirements.txt`:

- `scapy`
- `pandas`
- `statsmodels`
- `numpy`
- `scipy`
- `matplotlib`
- `opencv-python`

## Release Information
After acceptance, we will add the public repository and dataset links, a permanent archive (DOI), and author and contact information.

- Public repository: <added after acceptance>
- Dataset: <added after acceptance>
- Permanent archive (DOI): <added after acceptance>
- Author and contact information: <added after acceptance>
