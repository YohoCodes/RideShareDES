# Importing standard libraries
import pandas as pd
import numpy as np
import heapq
from itertools import count

# Importing package modules
from .People import Driver, Rider

class SystemState:
    """
    Holds the current simulation state: time, iteration, active drivers and riders, and aggregate metrics.
    Creates and stores Driver and Rider instances via add_driver/add_rider; use drop_driver/drop_rider to remove them.
    """

    def __init__(self):
        '''
        Initializes system state at time 0 with empty driver/rider collections and zeroed metrics.
        '''
        ## State Attributes ##
        # Initializing state at time 0
        self.time = 0
        self.iteration = 0
        # Rider and driver objects in the system
        self.drivers = {}
        self.riders = {}

        # Cumulative driver and rider counts
        self.cumulative_driver_count = 0
        self.cumulative_rider_count = 0

        # Metrics
        self.total_earned = 0
        self.total_gas_cost = 0
        self.earnings_spread = 0
        self.total_rest_time = 0
        self.total_wait_time = 0 # Total wait time for riders
        self.total_abandonments = 0
        self.total_delivered = 0

        # List of earning rates
        # Length of this should be the same as the number of total drivers that visited the system
        self.net_earning_rates = []
        self.n_rates = 0 # Number of earning rates
        self.last_rate = 0 # Cached mean of net earning rates
        self._m2_rates = 0.0 # Sum of squared deviations from mean (for sample variance/std)
        self._last_sd = 0.0 # Cached sample standard deviation of net earning rates (ddof=1)

        ## Other Initializations ##
        # Initializing the id generators (counters)
        self.current_driver_id = count(start=1, step=1)
        self.current_rider_id = count(start=1, step=1)

    def add_driver(self, last_location, shift_start, shift_end):
        '''
        Creates a new driver instance and adds them to the active system.
        Driver status is set to "resting". Possible statuses: "resting", "en_route", "delivering", "clocked_out".

        Arguments:
            last_location (tuple[float, float]): Initial (x, y) coordinates.
            shift_start (float): Shift start time.
            shift_end (float): Shift end time.

        Returns:
            Driver: The newly created driver instance.
        '''
        # Generate next driver id using iterator
        id = next(self.current_driver_id)
        # Stores driver object in active driver dictionary
        self.drivers[id] = Driver(id, last_location, shift_start, shift_end)

        # Update cumulative driver count
        self.cumulative_driver_count += 1

        return self.drivers[id]

    def add_rider(self, spawn_loc, destination, abandonment, time_entered, status="waiting-unpaired"):
        '''
        Creates a new rider instance and adds them to the active system.

        Arguments:
            spawn_loc (tuple[float, float]): Pickup (x, y) coordinates.
            destination (tuple[float, float]): Dropoff (x, y) coordinates.
            abandonment (Rider_Abandonment_Event): Event fired when rider abandons.
            time_entered (float): Simulation time when rider entered the system.
            status (str, optional): One of "waiting-unpaired", "waiting-paired", "en_route", "delivered", "abandoned". Defaults to "waiting-unpaired".

        Returns:
            Rider: The newly created rider instance.
        '''
        # Generate next rider id using iterator
        id = next(self.current_rider_id)
        # Stores rider object in active rider dictionary
        self.riders[id] = Rider(id, spawn_loc, destination, abandonment, time_entered, status)

        
        # Update cumulative rider count
        self.cumulative_rider_count += 1

        return self.riders[id]

    def drop_driver(self, id, status=None):
        '''
        Removes a driver from the system and accumulates their rest time and earnings into state totals.

        Arguments:
            id (int): Driver identifier.
            status (str, optional): Reason for removal (e.g. "clocked_out"). Not required for internal accounting.

        Returns:
            Driver: The driver instance that was removed.
        '''
        # Grab driver object
        driver = self.drivers[id]

        # Add to total resting time
        self.total_rest_time += driver.resting_time
        # Add driver earnings to total earned
        self.total_earned += driver.earnings
        # Add driver cost to total gas cost
        self.total_gas_cost += driver.costs
        # Add driver earnings to list
        self.net_earning_rates.append((driver.earnings - driver.costs) / (self.time - driver.shift_start))
        
        return self.drivers.pop(id) # Remove driver from system

    def drop_rider(self, id, status):
        '''
        Removes a rider from the system and updates wait time and delivery/abandonment counts.

        Arguments:
            id (int): Rider identifier.
            status (str): One of "delivered" or "abandoned"; used to update total_delivered or total_abandonments.

        Returns:
            Rider: The rider instance that was removed.
        '''
        # Adding to total wait time - do we want to include this for riders who are dropped at termination?
        rider =  self.riders[id]
        if rider.pickup_time:
            # Measures the time between pickup and dropoff
            wait_time =  rider.pickup_time - rider.time_entered
            # Add the wait time to running count
            self.total_wait_time += wait_time

        # Adding to total abandoned or delivered riders
        if status == "abandoned":
            self.total_abandonments += 1
        elif status == "delivered":
            self.total_delivered += 1

        return self.riders.pop(id) # Remove rider from system

    def drop_all_riders(self):
        '''
        Removes all riders from the system (e.g. at termination). Each rider is dropped with their current status.
        '''
        #need to make a copy so we dont modify the dict while looping through it
        riders = self.riders.copy()
        for id, rider in riders.items():
            self.drop_rider(id, rider.status)

    def drop_all_drivers(self):
        '''
        Removes all drivers from the system (e.g. at termination). Rest time and earnings are accumulated into state totals.
        '''
        #need to make a copy so we dont modify the dict while looping through it
        drivers = self.drivers.copy() 
        for id, driver in drivers.items():
            self.drop_driver(id, driver.status)

    def update_rate_caches(self):
        """
        Update cached mean, M2 (sum of squared deviations), and sample SD when new rates
        have been appended. Combines existing (n, mean, M2) with new chunk (k values) vectorized.
        Call only when len(self.net_earning_rates) > self.n_rates.
        """
        # Current cached state: n values with mean and M2 (sum of squared deviations from that mean).
        n = self.n_rates
        mean = self.last_rate
        # Slice only the newly appended rates so we never scan the full list.
        new_rates = self.net_earning_rates[n:]
        k = len(new_rates)
        # Mean of the new chunk (vectorized).
        mean_new = float(np.mean(new_rates))
        # Combined mean over all n+k values: weighted average by count.
        combined_mean = (n * mean + k * mean_new) / (n + k)
        # M2 = sum of (x - mean)^2. For the new chunk, compute M2_new around mean_new.
        new_rates_arr = np.asarray(new_rates, dtype=float)
        M2_new = float(np.sum((new_rates_arr - mean_new) ** 2))
        # Combine M2: add correction terms so both groups are expressed around combined_mean.
        # M2_combined = M2_old + n*(mean_old - combined_mean)^2 + M2_new + k*(mean_new - combined_mean)^2.
        M2_combined = (
            self._m2_rates
            + n * (mean - combined_mean) ** 2
            + M2_new
            + k * (mean_new - combined_mean) ** 2
        )
        n_total = n + k
        # Write back all caches so mean_net_earnings_rate and net_earning_rate_sd stay in sync.
        self.n_rates = n_total
        self.last_rate = float(combined_mean)
        self._m2_rates = M2_combined
        # Sample std (ddof=1) = sqrt(M2 / (n_total - 1)); not defined for n_total < 2.
        self._last_sd = float(np.sqrt(M2_combined / (n_total - 1))) if n_total >= 2 else 0.0

    @property
    def mean_net_earnings_rate(self):
        """Mean net earning rate (earnings minus costs per hour) across clocked-out drivers; uses cached value when possible."""
        # Only recompute when new rates have been appended since last time we updated.
        if len(self.net_earning_rates) > self.n_rates:
            self.update_rate_caches()
        return self.last_rate

    @property
    def net_earning_rate_sd(self):
        """Sample standard deviation (ddof=1) of net earning rate across clocked-out drivers; uses cached value when possible."""
        # Same caching logic as mean: only recompute when new rates have been appended.
        if len(self.net_earning_rates) > self.n_rates:
            self.update_rate_caches()
        return self._last_sd

class History:
    """
    Records simulation state over time in an internal list of records; use get_history_df() to export as a DataFrame for KPI and plotting.
    """

    def __init__(self, initial_state):
        '''
        Initializes history with the first snapshot of system state.

        Arguments:
            initial_state (SystemState): Starting state to record.
        '''
        # Initializing history record list containing the history of the simulation with initial conditions
        self.records = [{
            "Time": initial_state.time,
            "Driver Count": len(initial_state.drivers),
            "Rider Count": len(initial_state.riders),
            "Total Earned": initial_state.total_earned, # Total earned accross all drivers
            "Total Rest Time": initial_state.total_rest_time, # Total rest time across all drivers
            "Total Wait Time": initial_state.total_wait_time, # Total wait time across all riders
            "Abandonments": initial_state.total_abandonments, # Total rider abandonments
            "Deliveries": initial_state.total_delivered, # Total completed deliveries
            "Total Earned": initial_state.total_earned, # Total earned
            "Mean Net Earnings Rate": np.nan, # Running average of net earning rates
            "Net Earnings Rate SD": np.nan # Running sample standard deviation of net earning rates
        }]

    def add_row(self, state):
        '''
        Appends a snapshot of the current system state to the history (recorded after each event).

        Arguments:
            state (SystemState): Current state to record.
        '''
        # Creating a new row to add to the history dataframe
        new_row = {
            "Time": state.time,
            "Driver Count": len(state.drivers),
            "Rider Count": len(state.riders),
            "Total Earned": state.total_earned,
            "Total Rest Time": state.total_rest_time,
            "Total Wait Time": state.total_wait_time,
            "Abandonments": state.total_abandonments,
            "Deliveries": state.total_delivered,
            "Mean Net Earnings Rate": state.mean_net_earnings_rate,
            "Net Earnings Rate SD": state.net_earning_rate_sd
        }
        
        # Adding a new row to the history dataframe
        self.records.append(new_row)

    def get_history_df(self):
        '''
        Returns the full simulation history as a DataFrame (initial state plus one row per event).

        Returns:
            pd.DataFrame: Columns include Time, Driver Count, Rider Count, Total Earned,
                Total Rest Time, Total Wait Time, Abandonments, Deliveries,
                Mean Net Earnings Rate, Net Earnings Rate SD.
        '''
        return pd.DataFrame.from_records(self.records)