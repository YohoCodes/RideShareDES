"""
trip_length.py

Analysis for checking the assusmption of trip length and time distribution:
- expected time mu_t = distance/20 (hours), distance is Euclidean in miles
- actual time = mu_t * U(0.8, 1.2)

So the ratio R = observed_time / mu_t should look ~ Uniform(0.8, 1.2).
"""

import pandas as pd
import numpy as np
import ast
import matplotlib.pyplot as plt
from scipy.stats import uniform

# --- Load rider data --- #
riders = pd.read_csv("riders.csv")
served = riders[riders["status"] == "dropped-off"].copy()

# Parse locations
pickup_xy = served["pickup_location"].apply(lambda s: np.array(ast.literal_eval(s), dtype=float))
dropoff_xy = served["dropoff_location"].apply(lambda s: np.array(ast.literal_eval(s), dtype=float))

pickup_arr = np.stack(pickup_xy.to_numpy())
dropoff_arr = np.stack(dropoff_xy.to_numpy())

# Compute distance
served["distance"] = np.linalg.norm(dropoff_arr - pickup_arr, axis=1)

# Observed trip time
served["trip_time"] = served["dropoff_time"] - served["pickup_time"]
served = served[(served["distance"] > 0) & (served["trip_time"] > 0)].copy()

# Expected time based on 20 mph
served["mu_t"] = served["distance"] / 20.0

# Ratio 
served["R"] = served["trip_time"] / served["mu_t"]

# Implied speed
served["speed_mph"] = served["distance"] / served["trip_time"]


# --- Results --- #
print("Implied speed (mph) summary", served["speed_mph"].describe())
print("Ratio R = observed/expected summary", served["R"].describe())
outside_prop = ((served["R"] < 0.8) | (served["R"] > 1.2)).mean()
print("Proportion of trips with R outside [0.8, 1.2]:", outside_prop)


# --- Visualise implied speeds --- #

plt.figure(figsize=(10, 6))
plt.hist(served["speed_mph"], bins=40, density=True, alpha=0.7)
plt.axvline(20, linestyle="--", label="Assumed avg speed = 20 mph")
plt.title("Implied Trip Speed from Historical Data", fontsize=18)
plt.xlabel("Implied speed (mph)", fontsize=14)
plt.ylabel("Density", fontsize=14)
plt.tick_params(axis="both", labelsize=12)
plt.legend()
plt.tight_layout()
plt.savefig("assumptions/plots/trip_length_speed_hist.png", dpi = 300)
plt.show()

# --- Plot 2: R distribution --- #

plt.figure(figsize=(10, 6))
plt.hist(served["R"], bins=40, density=True, alpha=0.7, label="Observed R")

xs = np.linspace(served["R"].min(), served["R"].max(), 400)
# xs = np.linspace(0.6, 1.4, 400)
plt.plot(xs, uniform(loc=0.8, scale=0.4).pdf(xs), label="Uniform(0.8,1.2) PDF")

plt.axvline(0.8, linestyle="--", linewidth=2)
plt.axvline(1.2, linestyle="--", linewidth=2)
plt.title("Validation of Trip Time Variability Assumption", fontsize=18)
plt.xlabel("R = observed trip time / expected time", fontsize=14)
plt.ylabel("Density", fontsize=14)
plt.tick_params(axis="both", labelsize=12)
plt.legend()
plt.savefig("assumptions/plots/trip_length_Ratio_hist.png", dpi=300)
plt.show()
