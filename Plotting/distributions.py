"""
Distribution plots (histograms) of rider and driver metrics from snapshot DataFrames.
Used for visualising waiting times and net earning rates at the end of a run.
"""
import matplotlib.pyplot as plt

def hist_waiting_times(riders_df):
    """
    Plot a histogram of rider waiting times.

    Args:
        riders_df (pd.DataFrame): Must have a "waiting_time" column (NaN dropped).
    """
    plt.figure()
    plt.hist(riders_df["waiting_time"].dropna(), bins=30)
    plt.xlabel("Waiting time (hours)")
    plt.ylabel("Frequency")
    plt.title("Rider Waiting Time Distribution")
    plt.show()

def hist_net_earning_rates(drivers_df):
    """
    Plot a histogram of driver earning rates.

    Args:
        drivers_df (pd.DataFrame): Must have a "net_earning_rate" column (NaN dropped).
    """
    plt.figure()
    plt.hist(drivers_df["net_earning_rate"].dropna(), bins=30)
    plt.xlabel("Earning rate (£/hour or $/hour)")
    plt.ylabel("Frequency")
    plt.title("Driver Earning Rate Distribution")
    plt.show()