# camera-detection

## Description

## Dependencies
clone the repo
create a virtual environment: 
python -m venv "Your/Virtual/Environment"

activate your environemnt

install dependencies:
pip install -r requirements.txt

Install jupyter notebook or whatever notebook

## Create a test video
cd createTestVideo

modify the 'video_segments' in generateRegularVideo.py to create a test action video. 

python generateRegularVideo.py

## Data Explaination and Algorithms Tryout

### rawData
raw data contains pkts collected from vpn method and wifi sniffing method

### data validation
The router we connected our devices to is encrpyted with WPA2. We use wifi ssid and pw to decode the pkts collected by wifi sniffing method. Then we compare the pkts collected between sniffing method and vpn method to verify there are not a lot of miss pkts by wifi sniffing.

cd Data/dataValidation

modify the settings in ComparePktsCollection.py(e.g. file path, retransmission counts...)

python ComparePktsCollection.py

### Split raw Sniffing packts by unique MAC address

cd Data/source

modify the settings in split_pcapng.py(e.g. pcap path, output folder name)

python split_pcapng.py

### Detection and analysis algorithms

cd Data/source

all the algorithm and analysis methods are here
