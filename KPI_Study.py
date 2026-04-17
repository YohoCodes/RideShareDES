import pandas as pd
from scipy.stats import *
import numpy as np

from Simulation import Simulation
from Metrics import DriverKPIs, RiderKPIs

def run_aoc_study(assumed_params: dict, alternate: dict, display=True):
    """
    Run simulations with original assumptions, then with each alternate parameter swapped in,
    and finally with all alternate parameters. Compare driver and rider KPIs across variants.

    Args:
        assumed_params (dict): Base simulation parameters (e.g. default_params).
        alternate (dict): Subset of keys and alternate values to compare (e.g. observed_params).
        display (bool, optional): If True, print driver and rider result DataFrames. Defaults to True.
        n (int, optional): Number of seeds per variant (passed to run_with_multiple_seeds). Defaults to 50.

    Returns:
        tuple[pd.DataFrame, pd.DataFrame]: (driver_kpis_by_variant, rider_kpis_by_variant),
            indexed by Variant name ("All assumed", key names, "All observed").
    """
    # Initialize empty lists to store results
    d_results, r_results = [], []

    # Run with assumptions
    print("Running simulation with original assumptions...\n")

    # Run a single simulation with default (assumed) parameters and extract time series KPIs
    sim = Simulation(params=assumed_params, drop_after_termination=False)
    sim.run_simulation()
    # Extracting last row of each time series
    d_kpi_obj = DriverKPIs(simulation=sim)
    r_kpi_obj = RiderKPIs(simulation=sim)
    d_kpis = d_kpi_obj.calc_time_series().ts.iloc[-1]
    r_kpis = r_kpi_obj.calc_time_series().ts.iloc[-1] 

    # Store what variant of assumptions gave us these kpis
    d_kpis["Variant"] = "All assumed"
    r_kpis["Variant"] = "All assumed"
    d_results.append(d_kpis)
    r_results.append(r_kpis)

    print("Running simulations that sequentially exchange assumptions with observations...")

    # Sequentially swap parameters with alternate to gauge system sensitivity
    for key in alternate:
        # Display swapped parameter
        print("Swapped", key)
        # Exchange parameter
        params = assumed_params.copy()
        params[key] = alternate[key]
        # Obtaining time series KPIs estimate
        sim = Simulation(params=params, drop_after_termination=False)
        sim.run_simulation()
        # Extracting last row of each time series
        d_kpi_obj = DriverKPIs(simulation=sim)
        r_kpi_obj = RiderKPIs(simulation=sim)
        d_kpis = d_kpi_obj.calc_time_series().ts.iloc[-1]
        r_kpis = r_kpi_obj.calc_time_series().ts.iloc[-1]
        # Store what variant of assumptions gave us these kpis
        d_kpis["Variant"] = key
        r_kpis["Variant"] = key
        d_results.append(d_kpis)
        r_results.append(r_kpis)

    # Exchanging all parameters with observed distributions
    print("\nRunning simulation with observed distributions...")
    params = assumed_params.copy()
    for key in alternate:
        params[key] = alternate[key]

    # Run multiseed simulation for alternate parameters
    sim = Simulation(params=params, drop_after_termination=False)
    sim.run_simulation()
    # Extracting last row of each time series
    d_kpi_obj = DriverKPIs(simulation=sim)
    r_kpi_obj = RiderKPIs(simulation=sim)
    d_kpis = d_kpi_obj.calc_time_series().ts.iloc[-1]
    r_kpis = r_kpi_obj.calc_time_series().ts.iloc[-1]
    # Store what variant of assumptions gave us these kpis
    d_kpis["Variant"] = "All observed"
    r_kpis["Variant"] = "All observed"
    d_results.append(d_kpis)
    r_results.append(r_kpis)
    
    # Converting results to DataFrame
    d_results = pd.DataFrame.from_records(d_results, index="Variant")
    r_results = pd.DataFrame.from_records(r_results, index="Variant")

    # Displaying results of multisim comparison study
    if display:
        print("\nDriver Results:")
        print(d_results)
        print("\nRider Results:")
        print(r_results)

    return d_results, r_results