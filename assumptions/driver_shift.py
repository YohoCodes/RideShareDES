"""
driver_shift.py

This module analyses driver shift lengths for the simulation.
It reads driver arrival and offline times from a CSV file and
computes the duration of each driver's shift.

It then compares the observed shift lengths to the assumed
uniform distribution and to an alternative distribution suggested
by the historical data.

"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import uniform, kstest

# --- Load and preprocess driver shift data --- #

drivers = pd.read_csv("drivers.csv")

# Calculate shift length 
drivers["shift_length"] = drivers["offline_time"] - drivers["arrival_time"]
shift = drivers["shift_length"].dropna()


# --- Model assumptions --- #

# Assumed model: Uniform(5, 8)
a_assumed = 5
b_assumed = 8

# Alternative model suggested by data: Uniform(6, 8)
a_alt = 6
b_alt = 8


# --- Visualise shift lengths and uniform distributions --- #

plt.figure(figsize=(10, 6))
plt.hist(shift, bins=20, density=True, alpha=0.5)

x = np.linspace(4, 9, 300)

plt.plot(x, uniform(loc=a_assumed, scale=b_assumed - a_assumed).pdf(x),
         label="Assumed U(5,8)")

plt.plot(x, uniform(loc=a_alt, scale=b_alt - a_alt).pdf(x),
         label="Alternative U(6,8)")

plt.title("Driver Shift Length Distribution", fontsize=18)
plt.xlabel("Shift length (hours)", fontsize=14)
plt.ylabel("Density", fontsize=14)
plt.tick_params(axis="both", labelsize=12)
plt.legend(fontsize=12)
plt.tight_layout()
plt.savefig("assumptions/plots/driver_shift_length.png", dpi=300)
plt.show()