"""
driver_interarrival.py

This module analyses driver interarrival times for the simulation.
It reads driver arrival times from a CSV file, sorts them chronologically, and
computes interarrival times (time differences between consecutive arrivals).

It then estimates the exponential rate parameter (lambda) from the historical data
and compares the assumed rate to the fitted rate. A 95% confidence interval for the 
estimated lambda is also computed using the standard error.

Finally, the module visualises the interarrival time histogram alongside the
assumed and fitted exponential density curves.

"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import expon


# --- Load and preprocess driver arrival data --- #
drivers = pd.read_csv("drivers.csv")
drivers = drivers.sort_values("arrival_time")

# Calculate interarrival times
drivers["interarrival"] = drivers["arrival_time"].diff()

# Drop NaN values
inter = drivers["interarrival"].dropna()


# --- Estimate lambda (rate) of exponential distribution --- #

# Model assumption
lambda_assumed = 3

#Estimate lambda from data
lambda_hat = 1 / inter.mean()

print(f"Mean interarrival from past data (hours): {inter.mean():.4f}")
print("Assumed rate (lambda):", lambda_assumed)
print("Estimated rate (lambda_hat):", lambda_hat)


# --- Confidence Interval for lambda --- #

n = len(inter)
se = lambda_hat / np.sqrt(n)
lower = lambda_hat - 1.96*se
upper = lambda_hat + 1.96*se
print("95% CI for estimated lambda:", lower, upper)


# --- Visualize interarrival times and fitted distribution --- #

plt.figure(figsize=(10, 6))
plt.hist(inter, bins=25, density=True, alpha=0.5)

x = np.linspace(0, max(inter), 300)

plt.plot(x, expon(scale=1/lambda_assumed).pdf(x), label=f"Assumed rate λ = {lambda_assumed}/hour")
plt.plot(x, expon(scale=1/lambda_hat).pdf(x), label=f"Fitted rate λ = {lambda_hat:.2f}/hour")
plt.title("Driver Interarrival Times", fontsize=18)
plt.xlabel("Interarrival time (hours)", fontsize=14)
plt.ylabel("Density", fontsize=14)
plt.legend(fontsize=12)
plt.tick_params(axis='both', labelsize=12)
plt.tight_layout()
plt.savefig("assumptions/plots/driver_interarrival.png", dpi=300)
plt.show()