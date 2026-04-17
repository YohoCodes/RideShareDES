# Metrics Package

## 1. High-level overview

The Metrics package computes key performance indicators (KPIs) from simulation outputs. It is organised around a single module:

- **KPI**: Defines **DriverKPIs** and **RiderKPIs**, which take a state history (DataFrame) and the **SystemState** at termination. Each class exposes methods to compute individual KPIs and an aggregate method (`calc_point_estimates`) that returns all KPIs as a dictionary for reporting or analysis.

---

## 2. KPI definitions (formulas)

*Notation: $i$ = driver index, $j$ = rider index, $k$ = trip index.*

### 2.1 KPIs for drivers

**Average number in system:**
$$L = \frac{\sum_{i} Q_{t_i} \, \Delta t_i}{T}$$
where $Q_t$ is the number of drivers in the system at time $t$, $\Delta t$ is the time step, and $T$ is the total simulation time.

*Recursive update (time series):* The running average $L$ at event index $N$ can be updated from the previous value without recomputing the full sum. With $T_{N-1}$ the total time up to the previous event and $T_N = T_{N-1} + \Delta t_N$,
$$L_{N-1} = \frac{\sum_{i=1}^{N-1} Q_{t_i} \Delta t_i}{T_{N-1}}, \qquad
L_N = \frac{L_{N-1} T_{N-1} + Q_{t_N} \Delta t_N}{T_N}.$$
The first value is $L_0 = (Q_{t_0} \Delta t_0) / T_1$ so the recurrence is consistent for all $N \geq 1$. The same formulas apply to the rider average number in system; see `RiderKPIs.calc_L_ts()`.

*SciPy/NumPy:* `np.average( counts, weights=dt )` with `counts` and `dt` from consecutive history rows, or sum then divide by `T`.

**Average resting time:**
$$D = \frac{\sum_i R_i}{N_{\mathrm{dr}}}$$
where $R_i$ is the total resting time for driver $i$, $N_{\mathrm{dr}}$ is the number of drivers, and $R_i = \sum_k r_{ik}$ with $r_{ik}$ the resting time for driver $i$ on trip $k$.

*SciPy/NumPy:* `np.mean( resting_times )` or equivalently `total_rest_time / n_drivers` from state.

**Average earnings rate across drivers:**
$$E_r = \frac{\sum_i M_i}{N_{\mathrm{dr}}}$$
where the earnings rate for driver $i$ is $$M_i = \frac{\sum_k m_{ik}}{T_i^{\mathrm{active}}},$$ $T_i^{\mathrm{active}}$ is the time driver $i$ spent in the system (from shift start to clock-out), and $m_{ik}$ is money made by driver $i$ on trip $k$. Only clocked-out drivers are included.

*SciPy/NumPy:* `np.mean( M )` where `M` is the array of per-driver earnings rates (e.g. `earnings / (clock_out_time - shift_start)` from state).


**Earnings rate spread (standard deviation):**
$$E_s = \sqrt{\frac{1}{N_{\mathrm{dr}} - 1} \sum_i (M_i - E_r)^2}$$
Higher spread indicates less equitable earnings across drivers.

*SciPy/NumPy:* `np.std( M, ddof=1 )` with `M` the array of per-driver earnings rates (sample standard deviation).

**Earnings rate skewness:**
$$g_1 = \frac{\frac{1}{N_{\mathrm{dr}}} \sum_i (M_i - E_r)^3}{E_s^3}$$
where $M_i$ and $E_r$ are as above, and $E_s$ is the earnings rate spread. Skewness measures asymmetry of the earnings-rate distribution: $g_1 > 0$ indicates a right tail (few drivers with high rates), $g_1 < 0$ a left tail (few with low rates), and $g_1 \approx 0$ roughly symmetric. Use only clocked-out drivers; if $E_s = 0$ or $N_{\mathrm{dr}} < 2$, define $g_1 = 0$.

*SciPy/NumPy:* `scipy.stats.skew( M, bias=False )` for the adjusted (bias-corrected) sample skewness; `bias=True` gives the raw moment $g_1$ above. Use the array of per-driver earnings rates for clocked-out drivers.

---

### 2.2 KPIs for riders

**Average number in system:** Same as for drivers, with $Q_t$ now the number of riders in the system at time $t$. The recursive update $L_N = (L_{N-1} T_{N-1} + Q_{t_N} \Delta t_N) / T_N$ applies; see §2.1.

*SciPy/NumPy:* Same as driver $L$: `np.average( counts, weights=dt )` from rider counts in history.

**Average waiting time:**
$$D = \frac{\sum_j W_j}{N_R}$$
where $W_j$ is the waiting time for rider $j$ (from entrance until matched and en route, or until abandonment) and $N_R$ is the number of riders who have entered the system (waiting + delivered + abandoned).

*SciPy/NumPy:* `np.mean( waiting_times )` or equivalently `total_wait_time / n_riders` from state.

**Abandonment rate:**
$$\mathrm{AB}_r = \frac{N_{\mathrm{AB}}}{T}$$
where $N_{\mathrm{AB}}$ is the number of abandonments and $T$ is the total time.

*SciPy/NumPy:* No dedicated function; compute as `n_abandonments / T` from state or history.

**Delivery rate (success rate):**
$$S_r = \frac{N_s}{T}$$
where $N_s$ is the number of successful deliveries and $T$ is the total time. (Defined here for reference; not currently included in the RiderKPIs aggregate dictionary.)

*SciPy/NumPy:* No dedicated function; compute as `n_deliveries / T` from state or history.

**Delivery–abandonment ratio:**
$$DAR = \frac{N_s}{N_{\mathrm{AB}}}$$
Higher is better.

*SciPy/NumPy:* No dedicated function; compute as `n_deliveries / n_abandonments` (guard against zero abandonments).

---

## 3. KPI

### DriverKPIs class

Computes driver-side KPIs from a history DataFrame and the **SystemState** at termination. All rate/rest metrics use only clocked-out drivers.

#### Methods

- **`__init__(self, history=None, state=None, simulation=None)`**  
  Either pass `history` (DataFrame from `simulation.history.get_history_df()`, with columns e.g. `Time`, `Driver Count`) and `state` (SystemState at termination), or pass `simulation` (a `Simulation.Simulation` instance); if `simulation` is provided, `history` and `state` are taken from it and may be omitted. Uses `state.total_rest_time` and `state.net_earning_rates` (one entry per clocked-out driver).

- **`calc_L(self)`**  
  Returns the average number of drivers in the system over the simulation horizon as a time-weighted average of driver count from history: $L = (\sum_i Q_{t_i} \Delta t_i) / T$.

- **`calc_D(self)`**  
  Returns the average resting time per driver (time spent available, waiting for a rider): $D = (\sum_i R_i) / N_{\mathrm{dr}}$ from state. Returns 0 if no clocked-out drivers.

- **`calc_Er(self)`**  
  Returns the average earnings per hour (earning rate) across clocked-out drivers: $E_r = \mathrm{mean}(M_i)$. Returns 0 if no clocked-out drivers.

- **`calc_Es(self)`**  
  Returns the sample standard deviation of earning rate across clocked-out drivers (fairness metric), with `ddof=1`. Returns 0 if fewer than two clocked-out drivers.

- **`calc_SKr(self)`**  
  Returns the skewness of earning rate across clocked-out drivers (adjusted sample skewness, `scipy.stats.skew(..., bias=False)`). Returns 0 if $N_{\mathrm{dr}} < 2$ or $E_s = 0$.

- **`calc_point_estimates(self)`**  
  Calls `calc_L()`, `calc_D()`, `calc_Er()`, `calc_Es()`, `calc_SKr()` and returns a dictionary with keys `"L"`, `"D"`, `"Er"`, `"Es"`, `"SKr"` (average in system, average rest time, average earning rate, earning-rate spread, earning-rate skewness).

- **`calc_L_ts(self)`**, **`calc_D_ts(self)`**, **`calc_Er_ts(self)`**, **`calc_Es_ts(self)`**  
  Return time series (DataFrames with `"Time"` and the KPI column) for L, average rest time, average earning rate, and earning-rate spread at each event time.

- **`calc_time_series(self, plot=False, export_location=None, tag=None)`**  
  Returns a DataFrame with `Time` and all driver KPI time series (L, D, Er, Es), merged on `Time` (outer join), and stores it in `self.ts`. If `plot` is True, calls the Plotting package to draw a 2×2 subplot figure (and optionally save per-KPI figures to `export_location` with an optional `tag` in titles).

---

### RiderKPIs class

Computes rider-side KPIs from a history DataFrame and the **SystemState** at termination. Uses history for time-averages (L, ABr) and state for cumulative rider outcomes (D, DAR). See §2.2 for formulas.

#### Methods

- **`__init__(self, history=None, state=None, simulation=None)`**  
  Either pass `history` (DataFrame from `simulation.history.get_history_df()`, with columns e.g. `Time`, `Rider Count`, `Abandonments`, `Deliveries`) and `state` (SystemState at termination), or pass `simulation` (a `Simulation.Simulation` instance); if `simulation` is provided, `history` and `state` are taken from it and may be omitted. Uses `state.total_wait_time`, `state.total_abandonments`, `state.total_delivered`.

- **`calc_L(self)`**  
  Returns the average number of riders in the system over the simulation horizon as a time-weighted average of rider count from history. Returns 0 if insufficient history or zero time.

- **`calc_L_ts(self)`**  
  Returns a time series of $L$ at each event index using the recursive update $L_N = (L_{N-1} T_{N-1} + Q_{t_N} \Delta t_N) / T_N$ (see §2.1). Length is one fewer than the number of history rows.

- **`calc_D(self)`**  
  Returns the average waiting time per rider before pickup (from entrance until matched and en route or until abandonment): $D = (\sum_j W_j) / N_R$ where $N_R$ = delivered + abandoned. Returns 0 if no riders have left.

- **`calc_ABr(self)`**  
  Returns the abandonment rate: $\mathrm{AB}_r = N_{\mathrm{AB}} / T$ (e.g. per hour if $T$ is in hours). Returns 0 if $T = 0$.

- **`calc_DAR(self)`**  
  Returns the delivery–abandonment ratio $N_s / N_{\mathrm{AB}}$. Returns 0 if $N_{\mathrm{AB}} = 0$.

- **`calc_point_estimates(self)`**  
  Calls `calc_L()`, `calc_D()`, `calc_ABr()`, `calc_DAR()` and returns a dictionary with keys `"L"`, `"D"`, `"ABr"`, `"DAR"` (average in system, average wait before pickup, abandonment rate, delivery–abandonment ratio).

- **`calc_L_ts(self)`**, **`calc_D_ts(self)`**, **`calc_ABr_ts(self)`**, **`calc_DAR_ts(self, invert=False)`**  
  Return time series (DataFrames with `"Time"` and the KPI column) for L, average wait time, abandonment rate, and delivery–abandonment ratio. `calc_DAR_ts(invert=True)` returns Abandonments/Deliveries.

- **`calc_time_series(self, plot=False, export_location=None, tag=None)`**  
  Returns a DataFrame with `Time` and all rider KPI time series (L, D, ABr, DAR), merged on `Time` (outer join), and stores it in `self.ts`. If `plot` is True, calls the Plotting package to draw a 2×2 subplot figure (and optionally save per-KPI figures to `export_location` with an optional `tag` in titles).

**Note:** Total abandonments $N_{\mathrm{AB}}$ and total delivered $N_s$ are available as `state.total_abandonments` and `state.total_delivered`. Delivery rate $S_r = N_s / T$ is defined in §2.2 but is not included in `calc_point_estimates()`; DAR (delivery–abandonment ratio) is included.
