"""
rider_abandon.py

This module analyses the rider abandonment assumption used in the simulation.

The historical dataset does not contain the exact time when riders cancel their
requests. Therefore, the patience time of riders cannot be directly observed
and the exponential(5/hour) abandonment assumption cannot be empirically
estimated from the data.

Instead, the module analyses the waiting times of riders who were successfully
served (time between request and pickup). These waiting times provide a lower
bound for rider patience and can be used as an indirect check to assess whether
the assumed abandonment distribution is reasonable.

"""

import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import expon


# --- Load and preprocess rider arrival data --- #
riders = pd.read_csv("riders.csv")

# Abandonment rate 
abandon_rate = (riders["status"] == "abandoned").mean()
print("Abandonment proportion:", abandon_rate)

# Assumed abandonment distribution
abandonment_dist = expon(scale=1/5)
print("Assumed average of abandonment time:", abandonment_dist.mean()*60, "minutes")


# --- Analyse wait times for served riders --- #
served = riders[riders["status"] == "dropped-off"]
served["wait_time"] = served["pickup_time"] - served["request_time"]
print(f"Average wait time for served riders: {served['wait_time'].describe()['mean'] * 60:.2f} minutes")
print(f"Median wait time for served riders: {served['wait_time'].describe()['50%'] * 60:.2f} minutes")


# --- Visualise wait times for served riders --- #
wait_min = served["wait_time"] * 60
plt.hist(wait_min, bins=40, density=True, alpha=0.6, label="Wait times of served riders (min)")
plt.axvline(12, linestyle="--", label="Assumed mean patience (12 min)", linewidth=2)

plt.title("Waiting Time of Served Riders", fontsize=18)
plt.xlabel("Waiting time until pickup (minutes)", fontsize=14)
plt.ylabel("Density", fontsize=14)
plt.tick_params(axis="both", labelsize=12)
plt.legend(fontsize=12)
plt.tight_layout()
plt.savefig("assumptions/plots/rider_wait_time_histogram.png", dpi=300)
plt.show()