"""
rider_interarrival.py

This module analyses rider interarrival times for the simulation.
It reads rider arrival times from a CSV file, sorts them chronologically, and
computes interarrival times (time differences between consecutive arrivals).

It then estimates the exponential rate parameter (lambda) from the historical data
and compares the assumed rate to the fitted rate.

Finally, the module visualises the interarrival time histogram alongside the
assumed and fitted exponential density curves.

"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import expon


# --- Load and preprocess rider arrival data --- #
riders = pd.read_csv("riders.csv")
riders = riders.sort_values("request_time")

# Calculate interarrival times
riders["interarrival"] = riders["request_time"].diff()

# Drop NaN values
inter = riders["interarrival"].dropna()


# --- Estimate lambda (rate) of exponential distribution --- #

# Model assumption
lambda_assumed = 30

#Estimate lambda from data
lambda_hat = 1 / inter.mean()

print(f"Mean interarrival (hours): {inter.mean():.4f}")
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

plt.plot(x, expon(scale=1/lambda_assumed).pdf(x), label=f"Assumed rate λ = {lambda_assumed}/hour", linewidth=2)
plt.plot(x, expon(scale=1/lambda_hat).pdf(x), label=f"Fitted rate λ = {lambda_hat:.2f}/hour", linewidth=2)
plt.title("Rider Interarrival Time Distribution", fontsize=18)
plt.xlabel("Interarrival time (hours)", fontsize=14)
plt.ylabel("Density", fontsize=14)
plt.tick_params(axis="both", labelsize=12)
plt.legend(fontsize=12)
plt.tight_layout()
plt.savefig("assumptions/plots/rider_interarrival.png", dpi=300)
plt.show()

