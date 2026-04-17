"""
assumptions_utils.py

This module provides helper functions used in the analysis of the
spatial assumptions in the BoxCar simulation project.

The functions in this module are shared across multiple analysis scripts
(e.g. driver_spawn.py, rider_origin.py, rider_dropoff.py) in order to avoid
code duplication and ensure consistent analysis.

The utilities included here support:

1. Fitting a truncated normal distribution to spatial data using
   maximum likelihood estimation. This accounts for the fact that
   coordinates in the simulation are bounded within the 20 × 20 mile
   region of Squareshire.

2. Creating truncated normal distribution objects that can be used to
   evaluate probability density functions and generate fitted curves.

3. Producing consistent visualisations of spatial data, including:
   - scatter plots of spatial locations
   - marginal histograms with normal reference fits
   - marginal histograms with fitted truncated normal distributions

These helper functions simplify the analysis scripts and ensure that
all spatial analyses use the same fitting and plotting procedures.
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import truncnorm, norm
from scipy.optimize import minimize

def fit_truncated_normal(data, lower=0, upper=20):
    data = np.asarray(data, dtype=float)

    mu0 = np.mean(data)
    sigma0 = max(np.std(data, ddof=1), 1e-6)

    def neg_log_likelihood(params):
        mu, sigma = params
        if sigma <= 0:
            return np.inf

        a = (lower - mu) / sigma
        b = (upper - mu) / sigma

        ll = truncnorm.logpdf(data, a, b, loc=mu, scale=sigma)
        if not np.all(np.isfinite(ll)):
            return np.inf

        return -np.sum(ll)

    result = minimize(
        neg_log_likelihood,
        x0=[mu0, sigma0],
        bounds=[(None, None), (1e-6, None)]
    )

    if not result.success:
        raise RuntimeError(f"Optimization failed: {result.message}")

    mu_hat, sigma_hat = result.x
    return mu_hat, sigma_hat


def make_truncnorm(mu, sigma, lower=0, upper=20):
    a = (lower - mu) / sigma
    b = (upper - mu) / sigma
    return truncnorm(a, b, loc=mu, scale=sigma)


def plot_spatial_scatter(x, y, title, xlabel="x (miles)", ylabel="y (miles)",
                         xlim=(0, 20), ylim=(0, 20), savepath=None):
    plt.figure(figsize=(8, 6))
    plt.scatter(x, y, s=10, alpha=0.7)
    plt.xlim(*xlim)
    plt.ylim(*ylim)
    plt.title(title, fontsize=18)
    plt.xlabel(xlabel, fontsize=13)
    plt.ylabel(ylabel, fontsize=13)
    plt.tight_layout()

    if savepath:
        plt.savefig(savepath, dpi=300)
    plt.show()


def plot_marginal_normal(ax, data, mu, sigma, coord_label, bins=20):
    grid = np.linspace(0, 20, 500)
    ax.hist(data, bins=bins, density=True, alpha=0.6, label="Observed")
    ax.plot(
        grid,
        norm(loc=mu, scale=sigma).pdf(grid),
        linewidth=2,
        label=f"Normal fit (mu={mu:.2f}, sigma={sigma:.2f})"
    )
    ax.axvline(mu, linestyle="--", linewidth=2)
    ax.set_title(f"Distribution of {coord_label} coordinate", fontsize=16)
    ax.set_xlabel(f"{coord_label} (miles)", fontsize=13)
    ax.set_ylabel("Density", fontsize=13)
    ax.tick_params(axis="both", labelsize=11)
    ax.legend(fontsize=10)


def plot_marginal_distribution(ax, data, dist, mu, sigma, coord_label,
                               label_prefix="Trunc. normal MLE", bins=20):
    grid = np.linspace(0, 20, 500)
    ax.hist(data, bins=bins, density=True, alpha=0.6, label="Observed")
    ax.plot(
        grid,
        dist.pdf(grid),
        linewidth=2,
        label=f"{label_prefix} (mu={mu:.2f}, sigma={sigma:.2f})"
    )
    ax.axvline(mu, linestyle="--", linewidth=2)
    ax.set_title(f"Distribution of {coord_label} coordinate", fontsize=16)
    ax.set_xlabel(f"{coord_label} (miles)", fontsize=13)
    ax.set_ylabel("Density", fontsize=13)
    ax.tick_params(axis="both", labelsize=11)
    ax.legend(fontsize=10)