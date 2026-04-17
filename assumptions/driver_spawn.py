"""
driver_spawn.py

This module analyses drivers' initial locations for the simulation.
It reads driver data from a CSV file, parses the initial (x, y) locations,
and checks whether the locations are consistent with the modelling assumption
of a uniform spatial distribution over the 20x20 mile region.

It visualises the locations using a scatter plot and marginal histograms. And it 
also overlays a Normal reference fit curve on the histograms using the sample
mean and standard deviation.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import ast
from assumptions_utils import (
    fit_truncated_normal,
    make_truncnorm,
    plot_spatial_scatter,
    plot_marginal_normal,
    plot_marginal_distribution,
)


# --- Load and preprocess driver location data --- #
drivers = pd.read_csv("drivers.csv")

# Parse "(x, y)" strings into two numeric columns: x_init and y_init
drivers[["x_init", "y_init"]] = drivers["initial_location"].apply(
    lambda s: pd.Series(ast.literal_eval(s)))


# --- Visualise initial locations (scatter plot) --- #

plot_spatial_scatter(
    drivers["x_init"],
    drivers["y_init"],
    title="Driver Initial Locations",
    savepath="assumptions/plots/driver_spawn_scatter.png"
)


# Summary statistics for driver spawn locations
mu_x = drivers["x_init"].mean()
sigma_x = drivers["x_init"].std()

mu_y = drivers["y_init"].mean()
sigma_y = drivers["y_init"].std()

print("\nBasic statistics for driver spawn locations:")
print(f"x: mu = {mu_x:.4f}, sigma = {sigma_x:.4f}")
print(f"y: mu = {mu_y:.4f}, sigma = {sigma_y:.4f}")


# --- Visualise marginal distributions together (x and y) --- #

# Plot the marginal distributions with the Normal fit overlaid
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
plot_marginal_normal(axes[0], drivers["x_init"], mu_x, sigma_x, "x")
plot_marginal_normal(axes[1], drivers["y_init"], mu_y, sigma_y, "y")
plt.tight_layout()
plt.savefig("assumptions/plots/driver_spawn_marginals.png", dpi=300)
plt.show()


# --- Proper truncated normal fit --- #
lower, upper = 0, 20

mu_x_trunc, sigma_x_trunc = fit_truncated_normal(drivers["x_init"], lower, upper)
mu_y_trunc, sigma_y_trunc = fit_truncated_normal(drivers["y_init"], lower, upper)

print("\nTruncated normal MLE fit for driver spawn locations:")
print(f"x: mu = {mu_x_trunc:.4f}, sigma = {sigma_x_trunc:.4f}")
print(f"y: mu = {mu_y_trunc:.4f}, sigma = {sigma_y_trunc:.4f}")


# Plot the marginal distributions with the truncated normal fit overlaid
dist_x = make_truncnorm(mu_x_trunc, sigma_x_trunc)
dist_y = make_truncnorm(mu_y_trunc, sigma_y_trunc)

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
plot_marginal_distribution(axes[0], drivers["x_init"], dist_x, mu_x_trunc, sigma_x_trunc, "x")
plot_marginal_distribution(axes[1], drivers["y_init"], dist_y, mu_y_trunc, sigma_y_trunc, "y")
plt.tight_layout()
plt.savefig("assumptions/plots/driver_spawn_marginals_truncnorm.png", dpi=300)
plt.show()