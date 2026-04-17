"""
KPI module: DriverKPIs and RiderKPIs computed from simulation state history and termination state.
Formulas follow Metrics/README.md; each class exposes per-KPI methods and an aggregate dictionary.
"""
# Importing standard libraries
import numpy as np
import pandas as pd
from scipy import stats
# Optional Imports
try:
    from Plotting.timeseries import plot_driver_time_series, plot_rider_time_series
    _HAS_KPI_PLOTTING = True
except ImportError:
    _HAS_KPI_PLOTTING = False
    plot_driver_time_series = None
    plot_rider_time_series = None

# Importing package modules
import Simulation.State


class DriverKPIs:
    """
    Computes driver-side KPIs from simulation state history and termination state.
    All rate/rest metrics use only clocked-out drivers (those who have left the system).
    """

    def __init__(self, history: pd.DataFrame = None, state: Simulation.State.SystemState = None, simulation=None):
        '''
        Args:
            history (pd.DataFrame, optional): State history from simulation.history.get_history_df(); columns include Time, Driver Count, etc.
            state (SystemState, optional): System state at termination; provides total_rest_time and net_earning_rates (per clocked-out driver).
            simulation (Simulation.Simulation, optional): Simulation object. If provided, state and history are taken from it; history and state may be None.
        '''
        # Checking arguments
        if (history is None) and (state is None) and (simulation is None):
            raise ValueError("Either history and state, or a simulation instance must be provided")

        if not simulation:
            # State history: each row = snapshot at an event time (Time, Driver Count, etc.)
            self.history = history
            # Cumulative resting time across all drivers who have clocked out (sum of R_i)
            self.total_rest_time = state.total_rest_time
            # Per-driver earnings rate M_i = earnings / shift_length for each clocked-out driver
            self.net_earning_rates = np.asarray(state.net_earning_rates, dtype=float)
            # Number of clocked-out drivers (one net_earning_rates entry per driver)
            self.n_drivers = len(self.net_earning_rates)

        else:
            # Extract state and history from simulation object
            state = simulation.state
            # State history: each row = snapshot at an event time (Time, Driver Count, etc.)
            self.history = simulation.history.get_history_df()
            # Cumulative resting time across all drivers who have clocked out (sum of R_i)
            self.total_rest_time = state.total_rest_time
            # Per-driver earnings rate M_i = earnings / shift_length for each clocked-out driver
            self.net_earning_rates = np.asarray(state.net_earning_rates, dtype=float)
            # Number of clocked-out drivers (one net_earning_rates entry per driver)
            self.n_drivers = len(self.net_earning_rates)

    def calc_L(self):
        '''
        Average number of drivers in the system over the simulation horizon.
        Computed as a time-average of driver count using the state history.
        Formula: L = (sum_i Q_t_i * dt_i) / T.
        '''
        times = self.history["Time"].values
        dt = np.diff(times)  # time step between consecutive event rows

        counts = self.history["Driver Count"]
        # Use counts[:-1] so each count is weighted by the interval *after* it (no dt for last row)
        L = (dt * counts.iloc[:-1]).sum() / times[-1]

        return float(L)

    def calc_L_ts(self):
        '''
        Time series of average number of drivers in the system at each event index (recursive L update).
        Returns a DataFrame with columns "Time" and "L"; length one fewer than history rows.
        '''
        # Create empty vector to store KPIs
        L_ts = np.zeros(self.history.shape[0]) # Starts at time 0 even though it's NA
        # Create vector to store times
        times = self.history["Time"].values
        # Extracting time steps between consecutive event times
        dt = np.diff(times)
        # Vector of counts
        counts = self.history["Driver Count"].values
        
        # Loop through L indices
        for i in range(L_ts.shape[0]):
            if i > 1:
                # This equation updates the L KPI recursively
                L_ts[i] = (L_ts[i-1]*times[i-1] + counts[i-1]*dt[i-1]) / times[i]

            # Must calculate idx 0 before recursively calculating
            elif i == 0:
                # This doesn't exist
                L_ts[0] = None

            elif i == 1:
                # This is the first valid running average L
                L_ts[1] = (counts[0] * dt[0]) / times[1]

        return pd.DataFrame({
            "Time": times[1:],
            "L": L_ts[1:]
        })

    def calc_D(self):
        '''
        Average resting time per driver (time spent available, waiting for a rider).
        D = (sum_i R_i) / N_dr; uses total_rest_time and number of clocked-out drivers from state.
        '''
        # Avoid division by zero when no drivers have clocked out
        if self.n_drivers == 0:
            return 0.0
        return float(self.total_rest_time / self.n_drivers)

    def calc_D_ts(self):
        '''
        Time series of average resting time per driver (time spent available, waiting for a rider).
        D_ts = (sum_j W_j) / N_R; uses total_wait_time and number of riders who completed (delivered + abandoned).

        The waiting times of drivers who have not yet been picked up or abandoned will not be considered
        '''
        # Create vector to store times
        times = self.history["Time"].values
        # Vector of total_wait_times
        wait_times = self.history["Total Rest Time"].values
        # Vector of driver counts
        counts = self.history["Driver Count"].values

        with np.errstate(divide="ignore", invalid="ignore"):
            d_vals = np.where(counts > 0, wait_times / counts, np.nan)
        return pd.DataFrame({
            "Time": times,
            "D": d_vals
        }).dropna(how="any")

    def calc_Er(self):
        '''
        Average earnings per hour (earning rate) across drivers.
        E_r = mean(M_i) where M_i is earnings rate for driver i (clocked-out drivers only).
        '''
        if self.n_drivers == 0:
            return 0.0
        return float(np.mean(self.net_earning_rates))

    def calc_Er_ts(self):
        '''
        Time series of average earnings per hour (earning rate) across drivers.
        Er_ts = mean(M_i) where M_i is earnings rate for driver i (clocked-out drivers only).
        '''
        times = self.history["Time"].values
        rates = self.history["Mean Net Earnings Rate"].values

        return pd.DataFrame({
            "Time": times,
            "Er": rates
        }).dropna(how="any")

    def calc_Es(self):
        '''
        Standard deviation of earning rate across clocked-out drivers (fairness metric).
        E_s = sample std with ddof=1; lower values indicate more equitable earnings.
        '''
        # Sample std undefined for n < 2; return 0 for single driver or none
        if self.n_drivers < 2:
            return 0.0
        return float(np.std(self.net_earning_rates, ddof=1)) # ddof=1 is used to correct for bias

    def calc_Es_ts(self):
        '''
        Time series of sample standard deviation of earning rate (Es) at each event time from history.
        Returns a DataFrame with columns "Time" and "Es"; rows with NA are dropped.
        '''
        times = self.history["Time"].values
        sd_rates = self.history["Net Earnings Rate SD"].values

        return pd.DataFrame({
            "Time": times,
            "Es": sd_rates
        }).dropna(how="any")

    def calc_SKr(self):
        '''
        Skewness of earning rate across clocked-out drivers (sample third standardized moment).
        Positive = right tail (few high earners), negative = left tail; if E_s = 0 or N_dr < 2, return 0.
        '''
        if self.n_drivers < 2:
            return 0.0
        es = np.std(self.net_earning_rates, ddof=1)
        # Skewness undefined when spread is zero (all rates equal)
        if es == 0:
            return 0.0
        # bias=False gives adjusted (bias-corrected) sample skewness
        return float(stats.skew(self.net_earning_rates, bias=False))

    def calc_point_estimates(self):
        '''
        Compute and return all driver KPIs as a dictionary: L (avg in system),
        D (avg rest time), Er (avg earning rate), Es (earning-rate spread), SKr (skewness).
        '''
        # Call each KPI calculator and collect into one dict for reporting
        L = self.calc_L()
        D = self.calc_D()
        Er = self.calc_Er()
        Es = self.calc_Es()
        SKr = self.calc_SKr()

        return {
            "L": L,     # Average number of drivers in the system over the simulation horizon
            "D": D,     # Average resting time per driver (time spent available, waiting for a rider)
            "Er": Er,   # Average earnings per hour (earning rate) across drivers
            "Es": Es,   # Standard deviation of earning rate across clocked-out drivers (fairness metric)
            "SKr": SKr, # Skewness of earning rate across clocked-out drivers (sample third standardized moment)
        }

    def calc_time_series(self, plot=False, export_location: str | None = None, tag: str | None = None):
        '''
        KPI at every event time (if we had stopped at that time). Builds a DataFrame with
        Time and all driver KPI time series (L, D, Er, Es), stores it in self.ts. Calls every ts method and
        joins on Time (outer join); all event times are kept, so some KPI values may be NA.

        Args:
            plot (bool, optional): If True, draw a figure with one subplot per KPI (L, D, Er, Es) vs Time
                (via Plotting.timeseries). If Plotting or matplotlib is not available, plot is ignored. Defaults to False.
            export_location (str, optional): If set, save each KPI subplot as a separate figure in this path (directory).
                Passed through to the plotter when plot is True. Defaults to None.
            tag (str, optional): If set, append this tag to the title of each exported plot. Passed through to the plotter. Defaults to None.

        Returns:
            self: Enables method chaining. Time series is available as self.ts (Time and driver KPI columns L, D, Er, Es; rows where all KPIs are NA are dropped).
        '''
        # Call each method and store the DataFrames in a list
        dfs = [
            self.calc_L_ts(),
            self.calc_D_ts(),
            self.calc_Er_ts(),
            self.calc_Es_ts(),
        ]
        # Initialize output DataFrame with the first KPI time series
        out = dfs[0]
        # Merge each subsequent KPI time series on Time (outer join)
        for df in dfs[1:]:
            out = out.merge(df, on="Time", how="outer")
        # For safety, sort by Time and drop index
        ts = out.sort_values("Time").reset_index(drop=True)
        # Drop rows where all KPIs (other than Time) are NA; Time is never NA, so subset columns
        kpi_cols = [col for col in ts.columns if col != "Time"]
        self.ts = ts.dropna(how="all", subset=kpi_cols)

        if plot and _HAS_KPI_PLOTTING:
            plot_driver_time_series(self.ts, export_location=export_location, tag=tag)

        return self

    def print_point_estimates(self):
        '''
        Print the point estimates for the driver KPIs.
        '''
        print(f"Average number of drivers in the system: {self.calc_L():.0f}")
        print(f"Average resting time per driver: {self.calc_D():.1f}")
        print(f"Average earnings per hour: {self.calc_Er():.2f}")
        print(f"Standard deviation of earning rate: {self.calc_Es():.2f}")
        print(f"Skewness of earning rate: {self.calc_SKr():.2f}")

class RiderKPIs:
    """
    Computes rider-side KPIs from simulation state history and termination state.
    Uses history for time-averages (L, ABr) and state for cumulative rider outcomes (D, DAR).
    """

    def __init__(self, history: pd.DataFrame = None, state: Simulation.State.SystemState = None, simulation=None):
        '''
        Args:
            history (pd.DataFrame, optional): State history from simulation.history.get_history_df(); columns include Time, Rider Count, Abandonments, etc.
            state (SystemState, optional): System state at termination; provides total_wait_time, total_abandonments, total_delivered.
            simulation (Simulation.Simulation, optional): Simulation object. If provided, state and history are taken from it; history and state may be None.
        '''
        if not (history is not None and state is not None) and not simulation:
            raise ValueError("Either history and state, or a simulation instance must be provided")
        if not simulation:
            self.history = history
            self.total_wait_time = state.total_wait_time   # sum of W_j over all riders who left (delivered or abandoned)
            self.total_abandonments = state.total_abandonments  # N_AB
            self.total_delivered = state.total_delivered   # N_s (successful deliveries)
            # Riders who have left the system; denominator for average waiting time D
            self.n_riders = state.total_delivered + state.total_abandonments
        else:
            state = simulation.state
            self.history = simulation.history.get_history_df()
            self.total_wait_time = state.total_wait_time
            self.total_abandonments = state.total_abandonments
            self.total_delivered = state.total_delivered
            self.n_riders = state.total_delivered + state.total_abandonments

    def calc_L(self, upto=None):
        '''
        Average number of riders in the system over the simulation horizon.
        Time-average of rider count: L = (sum of count * dt) / T.

        Arguments:
            upto (int): This is an event index indicating the index that KPIs will be calculated up to
        '''
        # Executes if no upto is provided
        if not upto:
            upto = self.history.shape[0] + 1

        # Extracting times
        times = self.history["Time"].values[:(upto+1)]
        # Extracting time steps between consecutive event times
        dt = np.diff(times)
        # Guard against zero time or insufficient data
        if len(times) < 2 or times[-1] == 0:
            return 0.0
        counts = self.history["Rider Count"][:(upto+1)]
        # Weight each count by the interval it spans; last row has no following interval
        L = (dt * counts[:-1]).sum() / times[-1]

        return float(L)

    def calc_L_ts(self):
        '''
        Time series of average number of riders in the system at each event index (recursive L update).
        Returns a DataFrame with columns "Time" and "L"; length one fewer than history rows.
        '''
        # Create empty vector to store KPIs
        L_ts = np.zeros(self.history.shape[0]) # Starts at time 0 even though it's NA
        # Create vector to store times
        times = self.history["Time"].values
        # Extracting time steps between consecutive event times
        dt = np.diff(times)
        # Vector of counts
        counts = self.history["Rider Count"].values
        
        # Loop through L indices
        for i in range(L_ts.shape[0]):
            if i > 1:
                # This equation updates the L KPI recursively
                L_ts[i] = (L_ts[i-1]*times[i-1] + counts[i-1]*dt[i-1]) / times[i]

            # Must calculate idx 0 before recursively calculating
            elif i == 0:
                # This doesn't exist
                L_ts[0] = None

            elif i == 1:
                # This is the first valid running average L
                L_ts[1] = (counts[0] * dt[0]) / times[1]

        return pd.DataFrame({
            "Time": times[1:],
            "L": L_ts[1:]
        })

    def calc_D(self):
        '''
        Average waiting time per rider before pickup (from entrance until matched and en_route).
        D = (sum_j W_j) / N_R; uses total_wait_time and number of riders who completed (delivered + abandoned).
        '''
        if self.n_riders == 0:
            return 0.0
        return float(self.total_wait_time / self.n_riders)

    def calc_D_ts(self):
        '''
        Time series of average waiting time per rider before pickup (from entrance until matched and en_route).
        D_ts = (sum_j W_j) / N_R; uses total_wait_time and number of riders who completed (delivered + abandoned).

        The waiting times of drivers who have not yet been picked up or abandoned will not be considered
        '''
        # Create vector to store times
        times = self.history["Time"].values
        # Vector of total_wait_times
        wait_times = self.history["Total Wait Time"].values
        # Vector of rider abandonments and deliveries for each state
        counts = (self.history["Abandonments"] + self.history["Deliveries"]).values

        with np.errstate(divide="ignore", invalid="ignore"):
            d_vals = np.where(counts > 0, wait_times / counts, np.nan)
        return pd.DataFrame({
            "Time": times,
            "D": d_vals
        })


    def calc_ABr(self):
        '''
        Abandonment rate: number of rider abandonments per unit time over the simulation.
        ABr = N_AB / T (e.g. per hour if T is in hours); guard against T = 0.
        '''
        times = self.history["Time"].values
        T = times[-1] if len(times) > 0 else 0
        if T == 0:
            return 0.0
        return float(self.total_abandonments / T)

    def calc_ABr_ts(self):
        '''
        Abandonment rate: number of rider abandonments per unit time at every point in time over the simulation.
        ABr = N_AB / T (e.g. per hour if T is in hours); guard against T = 0.
        '''
        with np.errstate(divide="ignore", invalid="ignore"):
            time_vals = self.history["Time"].values
            ABr = np.where(time_vals > 0, self.history["Abandonments"].values / time_vals, np.nan)
        return pd.DataFrame({
            "Time": self.history["Time"].values,
            "ABr": ABr
        })

    def calc_DAR(self):
        '''
        This is the delivery-abandonment ratio
        DAR = N_s / N_AB
        '''
        # Guard against division by zero
        if self.total_abandonments == 0:
            return 0.0
        return float(self.total_delivered / self.total_abandonments) # N_s / N_AB

    def calc_DAR_ts(self, invert=False):
        """
        Delivery-abandonment ratio (or its inverse) time series.

        If invert is False (default): DAR = Deliveries / Abandonments.
        If invert is True: DAR = Abandonments / Deliveries.

        Only includes times after the denominator is first positive.
        """
        # Extract values from history DataFrame for convenience
        deliveries = self.history["Deliveries"].values
        abandonments = self.history["Abandonments"].values
        times = self.history["Time"].values

        with np.errstate(divide="ignore", invalid="ignore"):
            if invert:
                # Compute Abandonments / Deliveries
                ratio = np.where(deliveries > 0, abandonments / deliveries, np.nan)
                valid_idx = np.where(deliveries > 0)[0]
            else:
                # Compute Deliveries / Abandonments
                ratio = np.where(abandonments > 0, deliveries / abandonments, np.nan)
                valid_idx = np.where(abandonments > 0)[0]

        # If there are no times after the denominator is first positive, return empty DataFrame
        if len(valid_idx) == 0:
            return pd.DataFrame({"Time": [], "DAR": []})

        # Only start time series from first valid index (first time denominator > 0)
        idx1 = valid_idx.min()

        # Return time series DataFrame (starts at first valid point)
        return pd.DataFrame({
            "Time": times[idx1:],
            "DAR": ratio[idx1:]
        })

    def calc_point_estimates(self):
        '''
        Compute and return all rider KPIs as a dictionary: L (avg riders in system),
        D (avg wait before pickup), ABr (abandonment rate), DAR (delivery-abandonment ratio).
        '''
        return {
            "L": self.calc_L(),
            "D": self.calc_D(),
            "ABr": self.calc_ABr(),
            "DAR": self.calc_DAR(),
        }

    def calc_time_series(self, plot=False, export_location: str | None = None, tag: str | None = None):
        '''
        KPI at every event time (if we had stopped at that time). Builds a DataFrame with
        Time and all rider KPI time series (L, D, ABr, DAR), stores it in self.ts. Calls every ts method and
        joins on Time (outer join); all event times are kept, so some KPI values may be NA.

        Args:
            plot (bool, optional): If True, draw a figure with one subplot per KPI (L, D, ABr, DAR) vs Time
                (via Plotting.timeseries). If Plotting or matplotlib is not available, plot is ignored. Defaults to False.
            export_location (str, optional): If set, save each KPI subplot as a separate figure in this path (directory).
                Passed through to the plotter when plot is True. Defaults to None.
            tag (str, optional): If set, append this tag to the title of each exported plot. Passed through to the plotter. Defaults to None.

        Returns:
            self: Enables method chaining. Time series is available as self.ts (Time and rider KPI columns L, D, ABr, DAR; rows where all KPIs are NA are dropped).
        '''
        # Call each method and store the DataFrames in a list
        dfs = [
            self.calc_L_ts(),
            self.calc_D_ts(),
            self.calc_ABr_ts(),
            self.calc_DAR_ts(invert=False),
        ]
        # Initialize output DataFrame with the first KPI time series
        out = dfs[0]
        # Merge each subsequent KPI time series on Time (outer join)
        for df in dfs[1:]:
            out = out.merge(df, on="Time", how="outer")
        # For safety, sort by Time and drop index
        ts = out.sort_values("Time").reset_index(drop=True)
        # Drop rows where all KPIs (other than Time) are NA; Time is never NA, so subset columns
        kpi_cols = [col for col in ts.columns if col != "Time"]
        self.ts = ts.dropna(how="all", subset=kpi_cols)

        if plot and _HAS_KPI_PLOTTING:
            plot_rider_time_series(self.ts, export_location=export_location, tag=tag)
        return self

    def print_point_estimates(self):
        '''
        Print the point estimates for the rider KPIs.
        '''
        print(f"Average number of riders in the system: {self.calc_L():.0f}")
        print(f"Average waiting time per rider: {self.calc_D():.1f}")
        print(f"Abandonment rate: {self.calc_ABr():.0f}")
        print(f"Delivery-abandonment ratio: {self.calc_DAR():.0f}")