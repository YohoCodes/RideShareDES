"""
Time-series plots from simulation history (e.g. driver/rider counts, total earnings over time).
Expects a DataFrame with columns produced by Simulation.State.History.get_history_df() (e.g. "Time", "Driver Count", "Rider Count", "Total Earned").
KPI time-series plots expect DataFrames from DriverKPIs.calc_time_series() / RiderKPIs.calc_time_series() (Time + L, D, Er, Es or L, D, ABr, DAR).
"""
import os
import pandas as pd
import matplotlib.pyplot as plt

def plot_counts(history_df):
    """
    Plot driver and rider counts over simulation time.

    Args:
        history_df (pd.DataFrame): History from simulation.history.get_history_df();
            must have columns "Time", "Driver Count", "Rider Count".
    """
    plt.figure()
    plt.plot(history_df["Time"], history_df["Driver Count"], label="Drivers")
    plt.plot(history_df["Time"], history_df["Rider Count"], label="Riders")
    plt.xlabel("Time (hours)")
    plt.ylabel("Count")
    plt.legend()
    plt.title("System Counts Over Time")
    plt.show()

def plot_earnings(history_df):
    """
    Plot total driver earnings over simulation time.

    Args:
        history_df (pd.DataFrame): History from simulation.history.get_history_df();
            must have columns "Time", "Total Earned".
    """
    plt.figure()
    plt.plot(history_df["Time"], history_df["Total Earned"])
    plt.xlabel("Time (hours)")
    plt.ylabel("Total Earned")
    plt.title("Total Earnings Over Time")
    plt.show()


def plot_driver_time_series(ts: pd.DataFrame, export_location: str | None = None, tag: str | None = None):
    """
    Plot driver KPI time series (L, D, Er, Es) in 2x2 subplots.

    Args:
        ts (pd.DataFrame): Output of DriverKPIs.calc_time_series(); must have columns Time, L, D, Er, Es.
        export_location (str, optional): If set, save each KPI subplot as a separate figure in this path (directory).
            Defaults to None.
        tag (str, optional): If set, append this tag to the title of each exported plot. Defaults to None.
    """
    kpi_cols = ["L", "D", "Er", "Es"]
    labels = {
        "L": "Avg drivers in system",
        "D": "Avg rest time per driver",
        "Er": "Avg earning rate",
        "Es": "Earning rate std",
    }
    if export_location:
        os.makedirs(export_location, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    axes = axes.flatten()
    time = ts["Time"].values
    for i, col in enumerate(kpi_cols):
        if col not in ts.columns:
            continue
        ax = axes[i]
        ax.plot(time, ts[col].values, color="C0")
        ax.set_xlabel("Time (hours)")
        ax.set_ylabel(labels.get(col, col))
        ax.set_title(col)
        ax.grid(True, alpha=0.3)
        if export_location:
            fig_i, ax_i = plt.subplots(figsize=(5, 4))
            ax_i.plot(time, ts[col].values, color="C0")
            ax_i.set_xlabel("Time (hours)")
            ax_i.set_ylabel(labels.get(col, col))
            title = f"{col} - {tag}" if tag else col
            ax_i.set_title(title)
            ax_i.grid(True, alpha=0.3)
            fname = f"{col}_{tag}.png" if tag else f"{col}.png"
            outpath = os.path.join(export_location, fname)
            ax_i.figure.savefig(
                outpath,
                format="png",
                dpi=150,
                bbox_inches="tight",
                facecolor="white",
            )
            plt.close(fig_i)
    fig.suptitle("Driver KPI time series", fontsize=12)
    plt.tight_layout()
    plt.show()


def plot_rider_time_series(ts: pd.DataFrame, export_location: str | None = None, tag: str | None = None):
    """
    Plot rider KPI time series (L, D, ABr, DAR) in 2x2 subplots.

    Args:
        ts (pd.DataFrame): Output of RiderKPIs.calc_time_series(); must have columns Time, L, D, ABr, DAR.
        export_location (str, optional): If set, save each KPI subplot as a separate figure in this path (directory).
            Defaults to None.
        tag (str, optional): If set, append this tag to the title of each exported plot. Defaults to None.
    """
    kpi_cols = ["L", "D", "ABr", "DAR"]
    labels = {
        "L": "Avg riders in system",
        "D": "Avg wait time per rider",
        "ABr": "Abandonment rate",
        "DAR": "Delivery–abandonment ratio",
    }
    if export_location:
        os.makedirs(export_location, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    axes = axes.flatten()
    time = ts["Time"].values
    for i, col in enumerate(kpi_cols):
        if col not in ts.columns:
            continue
        ax = axes[i]
        ax.plot(time, ts[col].values, color="C1")
        ax.set_xlabel("Time (hours)")
        ax.set_ylabel(labels.get(col, col))
        ax.set_title(col)
        ax.grid(True, alpha=0.3)
        if export_location:
            fig_i, ax_i = plt.subplots(figsize=(5, 4))
            ax_i.plot(time, ts[col].values, color="C1")
            ax_i.set_xlabel("Time (hours)")
            ax_i.set_ylabel(labels.get(col, col))
            title = f"{col} - {tag}" if tag else col
            ax_i.set_title(title)
            ax_i.grid(True, alpha=0.3)
            fname = f"{col}_{tag}.png" if tag else f"{col}.png"
            outpath = os.path.join(export_location, fname)
            ax_i.figure.savefig(
                outpath,
                format="png",
                dpi=150,
                bbox_inches="tight",
                facecolor="white",
            )
            plt.close(fig_i)
    fig.suptitle("Rider KPI time series", fontsize=12)
    plt.tight_layout()
    plt.show()