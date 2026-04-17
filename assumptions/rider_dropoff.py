"""
rider_dropoff.py

This module analyses riders' dropoff locations for the simulation.
It reads rider data from a CSV file, parses the dropoff (x, y) locations,
and checks whether the locations are consistent with the modelling assumption
of a uniform spatial distribution over the 20x20 mile region.

It visualises the locations using a scatter plot and marginal histograms and
it also overlays a Normal reference fit curve on the histograms using the
sample mean and standard deviation.

We also fit a truncated normal distribution to the data, which accounts for the fact that
the coordinates are bounded between 0 and 20 miles.

"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import ast
from scipy.stats import norm, truncnorm
from assumptions_utils import (
    fit_truncated_normal,
    make_truncnorm,
    plot_spatial_scatter,
    plot_marginal_normal,
    plot_marginal_distribution,
)

# --- Load and preprocess rider location data --- #
riders = pd.read_csv("riders.csv")

# Parse "(x, y)" strings into two numeric columns: x_init and y_init
riders[["x_init", "y_init"]] = riders["dropoff_location"].apply(
    lambda s: pd.Series(ast.literal_eval(s)))


# --- Visualise dropoff locations (scatter plot) --- #

plot_spatial_scatter(
    riders["x_init"],
    riders["y_init"],
    title="Rider Dropoff Locations",
    savepath="assumptions/plots/rider_dropoff_scatter.png"
)


# Summary statistics for dropoff locations
mu_x = riders["x_init"].mean()
sigma_x = riders["x_init"].std()

mu_y = riders["y_init"].mean()
sigma_y = riders["y_init"].std()

print("\nBasic statistics for riders dropoffs:")
print(f"x: mu = {mu_x:.4f}, sigma = {sigma_x:.4f}")
print(f"y: mu = {mu_y:.4f}, sigma = {sigma_y:.4f}")


# --- Visualise marginal distributions together (x and y) --- #

# Plot the marginal distributions with the Normal fit overlaid
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
plot_marginal_normal(axes[0], riders["x_init"], mu_x, sigma_x, "x")
plot_marginal_normal(axes[1], riders["y_init"], mu_y, sigma_y, "y")
plt.tight_layout()
plt.savefig("assumptions/plots/rider_dropoff_marginals.png", dpi=300)
plt.show()


# --- Proper truncated normal fit --- #
lower, upper = 0, 20

mu_x_trunc, sigma_x_trunc = fit_truncated_normal(riders["x_init"], lower, upper)
mu_y_trunc, sigma_y_trunc = fit_truncated_normal(riders["y_init"], lower, upper)

print("\nTruncated normal MLE fit for riders dropoffs:")
print(f"x: mu = {mu_x_trunc:.4f}, sigma = {sigma_x_trunc:.4f}")
print(f"y: mu = {mu_y_trunc:.4f}, sigma = {sigma_y_trunc:.4f}")


# Plot the marginal distributions with the truncated normal fit overlaid
dist_x = make_truncnorm(mu_x_trunc, sigma_x_trunc)
dist_y = make_truncnorm(mu_y_trunc, sigma_y_trunc)

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
plot_marginal_distribution(axes[0], riders["x_init"], dist_x, mu_x_trunc, sigma_x_trunc, "x")
plot_marginal_distribution(axes[1], riders["y_init"], dist_y, mu_y_trunc, sigma_y_trunc, "y")
plt.tight_layout()
plt.savefig("assumptions/plots/riders_dropoff_marginals_truncnorm.png", dpi=300)
plt.show()