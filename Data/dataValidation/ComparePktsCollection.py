import pandas as pd
import matplotlib.pyplot as plt

# settings
physical_retransmissions_tcp = 29
tcp_retransmissions = 0 # pure tcp_retransmissions
physical_retransmissions_udp = 144
physical_retransmissions_dns = 11
# Replace with target file paths
file1_path = "./smoke/csvs/SmokeIP118.csv"
file2_path = "./smoke/csvs/SmokeSniffing118.csv"

def load_and_group_by_protocol(file_path):
    """Loads a CSV file and processes 'Time' column."""
    try:
        df = pd.read_csv(file_path)
    except FileNotFoundError:
        print(f"Error: The file {file_path} does not exist.")
        exit()

    # Filter out all packets from 802.11 protocol
    df = df[df["Protocol"] != "802.11"]

    df['Second'] = df['Time'].round().astype(int)
    protocol_counts = df["Protocol"].value_counts().to_dict()
    return df, protocol_counts

def compare_protocol_counts(file1_counts, file2_counts):
    """Compares protocol occurrences between two files."""
    all_protocols = set(file1_counts.keys()).union(set(file2_counts.keys()))
    comparison_results = []

    for protocol in all_protocols:
        count_file1 = file1_counts.get(protocol, 0)
        count_file2 = file2_counts.get(protocol, 0)
        difference = abs(count_file2 - count_file1)  # Absolute difference

        comparison_results.append({
            "Protocol": protocol,
            "File1_Count": count_file1,
            "File2_Count": count_file2,
            "Difference": difference
        })

    return pd.DataFrame(comparison_results)

def preprocess_and_group_by_time(df):
    """Groups data by protocol and timestamp (seconds)."""
    grouped = df.groupby(["Protocol", "Second"]).size().reset_index(name="Packet_Count")
    return grouped

def plot_protocol_time_series(df1, df2, protocol):
    """Plots a bar chart comparing packet counts over time for a specific protocol."""
    df1_protocol = df1[df1["Protocol"] == protocol]
    df2_protocol = df2[df2["Protocol"] == protocol]

    df1_grouped = preprocess_and_group_by_time(df1_protocol)
    df2_grouped = preprocess_and_group_by_time(df2_protocol)

    merged_df = pd.merge(df1_grouped, df2_grouped, on="Second", how="outer", suffixes=("_File1", "_File2")).fillna(0)

    plt.figure(figsize=(12, 6))
    plt.bar(merged_df["Second"], merged_df["Packet_Count_File1"], width=0.4, label="File 1", align="center")
    plt.bar(merged_df["Second"], merged_df["Packet_Count_File2"], width=0.4, label="File 2", align="edge")

    plt.xlabel("Timestamp (Seconds)")
    plt.ylabel("Packet Count")
    plt.title(f"Time Series Packet Count Comparison for Protocol: {protocol}")
    plt.legend()
    plt.xticks(rotation=45)
    plt.grid()

    plt.show()

def plot_protocol_comparison(comparison_df):
    """Plots protocol counts comparison with absolute differences labeled."""
    fig, ax = plt.subplots(figsize=(12, 6))
    x_labels = comparison_df["Protocol"]
    x = range(len(x_labels))

    bars1 = ax.bar(x, comparison_df["File1_Count"], width=0.4, label="vpn", align="center")
    bars2 = ax.bar(x, comparison_df["File2_Count"], width=0.4, label="Wifi sniffing", align="edge")

    # Display absolute count differences on top of bars
    for i, (bar1, bar2) in enumerate(zip(bars1, bars2)):
        height1 = bar1.get_height()
        height2 = bar2.get_height()
        abs_diff = comparison_df.iloc[i]["Difference"]

        ax.text(bar1.get_x() + bar1.get_width()/2, max(height1, height2) + 2,
                f"{abs_diff}", ha='center', fontsize=10, fontweight='bold')

    text_offset = 0.2  # Shift the text slightly to the right
    # Modify TCP column by splitting it into three layers
    for i, protocol in enumerate(x_labels):
        if protocol == "TCP":
            total_tcp = comparison_df.iloc[i]["File2_Count"]
            print("total tcp: " + str(total_tcp) )
            remaining_tcp = total_tcp - (physical_retransmissions_tcp + tcp_retransmissions)

            # Stack the different layers
            bar_regular = ax.bar(x[i], remaining_tcp, width=0.4, color='#ff7f0e', align="edge")
            bar_phys = ax.bar(x[i], physical_retransmissions_tcp, width=0.4, bottom=remaining_tcp, color="red", label="Physical Retransmission tcp", align="edge")
            bar_tcp_retx = ax.bar(x[i], tcp_retransmissions, width=0.4, bottom= remaining_tcp + physical_retransmissions_tcp, color="blue", label="TCP Retransmission", align="edge")

            # Display numbers on each section
            ax.text(x[i] + text_offset, remaining_tcp + physical_retransmissions_tcp / 2, f"{physical_retransmissions_tcp}", ha='center', va='center', fontsize=6, fontweight='bold', color="white")
            ax.text(x[i] + text_offset, remaining_tcp + physical_retransmissions_tcp + (tcp_retransmissions / 2), f"{tcp_retransmissions}", ha='center', va='center', fontsize=6, fontweight='bold', color="white")
            # ax.text(x[i], physical_retransmissions + tcp_retransmissions + (remaining_tcp / 2), f"{remaining_tcp}", ha='center', va='center', fontsize=10, fontweight='bold', color="white")

    for i, protocol in enumerate(x_labels):
        if protocol == "UDP":
            total_udp = comparison_df.iloc[i]["File2_Count"]

            print("total udp: " + str(total_udp) )
            remaining_udp = total_udp - physical_retransmissions_udp

            # Stack the different layers
            bar_regular_udp = ax.bar(x[i], remaining_udp, width=0.4, color='#ff7f0e', align="edge")
            bar_phys_udp = ax.bar(x[i], physical_retransmissions_udp, width=0.4, bottom=remaining_udp, color="red", label="Physical Retransmission udp", align="edge")
    

            # Display numbers on each section
            ax.text(x[i] + text_offset, remaining_udp + physical_retransmissions_udp / 2, f"{physical_retransmissions_udp}", ha='center', va='center', fontsize=6, fontweight='bold', color="white")

        if protocol == "DNS":
            total_dns = comparison_df.iloc[i]["File2_Count"]

            print("total dns: " + str(total_dns) )
            remaining_dns = total_dns - physical_retransmissions_dns

            # Stack the different layers
            bar_regular_dns = ax.bar(x[i], remaining_dns, width=0.4, color='#ff7f0e', align="edge")
            bar_phys_dns = ax.bar(x[i], physical_retransmissions_dns, width=0.4, bottom=remaining_dns, color="red", label="Physical Retransmission dns", align="edge")
    

            # Display numbers on each section
            ax.text(x[i] + text_offset, remaining_dns + physical_retransmissions_dns / 2, f"{physical_retransmissions_dns}", ha='center', va='center', fontsize=6, fontweight='bold', color="white")

    ax.set_xlabel("Protocol")
    ax.set_ylabel("Count")
    ax.set_title("smoke118s Experiment Protocol Count Comparison Between Two Methods")
    ax.set_xticks(x)
    ax.set_xticklabels(x_labels, rotation=45, ha="right")
    ax.legend()

    ymin, ymax = ax.get_ylim()
    ax.set_ylim(ymin, ymax * 1.1)

    plt.show()



# Load and process the CSV files
df1, file1_counts = load_and_group_by_protocol(file1_path)
df2, file2_counts = load_and_group_by_protocol(file2_path)

# Compare protocol occurrences
comparison_df = compare_protocol_counts(file1_counts, file2_counts)

# Plot protocol counts comparison with absolute differences labeled
plot_protocol_comparison(comparison_df)

# # Example: Compare a specific protocol by time (replace with actual protocol name)
# selected_protocol = "HTTP"  # Change this to the protocol you want to compare
# plot_protocol_time_series(df1, df2, selected_protocol)
