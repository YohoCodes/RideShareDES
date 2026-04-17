# Plotting Package

## 1. High-level overview

The Plotting package provides visualisation of simulation outputs for the ride-hailing project. It is organised into two modules:

- **distributions**: Functions that plot histograms of rider and driver metrics (waiting times, earning rates) from snapshot DataFrames produced at the end of a run.
- **timeseries**: Functions that plot time series from a history DataFrame (driver/rider counts, total earnings over time). These expect the structure produced by `History` in the Simulation package.

---

## 2. distributions

Module for distribution plots (histograms) of rider and driver metrics.

### hist_waiting_times

Plots a histogram of rider waiting times.

- **`hist_waiting_times(riders_df)`**  
  Takes a riders DataFrame with a `"waiting_time"` column (NaN dropped). Plots a 30-bin histogram with x-label "Waiting time (hours)", y-label "Frequency", title "Rider Waiting Time Distribution", and calls `plt.show()`.

### hist_net_earning_rates

Plots a histogram of driver earning rates.

- **`hist_net_earning_rates(drivers_df)`**  
  Takes a drivers DataFrame with a `"net_earning_rate"` column (NaN dropped). Plots a 30-bin histogram with x-label "Earning rate (£/hour or $/hour)", y-label "Frequency", title "Driver Earning Rate Distribution", and calls `plt.show()`.

---

## 3. timeseries

Module for time-series plots from simulation history.

### plot_counts

Plots driver and rider counts over time.

- **`plot_counts(history_df)`**  
  Expects `history_df` with columns `"Time"`, `"Driver Count"`, `"Rider Count"` (e.g. from `simulation.history.get_history_df()`). Plots both series on one figure with labels "Drivers" and "Riders", x-label "Time (hours)", y-label "Count", legend, title "System Counts Over Time", and calls `plt.show()`.

### plot_earnings

Plots total earnings over time.

- **`plot_earnings(history_df)`**  
  Expects `history_df` with columns `"Time"`, `"Total Earned"`. Plots total earned against time. x-label "Time (hours)", y-label "Total Earned", title "Total Earnings Over Time", and calls `plt.show()`.

### plot_driver_time_series

Plots driver KPI time series (L, D, Er, Es) in a 2×2 subplot figure.

- **`plot_driver_time_series(ts, export_location=None, tag=None)`**  
  Expects `ts` from `DriverKPIs.calc_time_series()` with columns `Time`, `L`, `D`, `Er`, `Es`. If `export_location` is set, saves each KPI as a separate PNG in that directory. Optional `tag` is appended to exported plot titles and filenames.

### plot_rider_time_series

Plots rider KPI time series (L, D, ABr, DAR) in a 2×2 subplot figure.

- **`plot_rider_time_series(ts, export_location=None, tag=None)`**  
  Expects `ts` from `RiderKPIs.calc_time_series()` with columns `Time`, `L`, `D`, `ABr`, `DAR`. If `export_location` is set, saves each KPI as a separate PNG in that directory. Optional `tag` is appended to exported plot titles and filenames.
