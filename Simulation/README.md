# Simulation Package

## 1. High-level overview

The Simulation package is the core of a discrete-event ride-hailing simulation (drivers and riders on a 2D map). It is organised into four modules:

- **People**: Defines the entity classes **Driver** and **Rider**. These are data-holding objects only (locations, status, metrics); they are created and managed via `SystemState` in State, not instantiated directly from outside the package.
- **Simulation**: Defines the **Simulation** class, which owns the run: parameters, RNG, and the main loop. It uses the `g_*` methods to generate arrival times, locations, and abandonment times, and the `handle_*` methods to react to each event type (driver init, rider init, pickup, dropoff, driver_shift_end, abandonment, termination). This module drives time forward and delegates state changes to SystemState.
- **State**: Defines **SystemState** (current time, active drivers and riders, aggregate metrics; `add_*`/`drop_*`, rate caches) and **History** (time series of state snapshots for KPIs). State is the single place that creates and stores drivers and riders and records history.
- **Event**: Defines **Event** (base), **Pickup_Event**, **Dropoff_Event**, **Driver_Shift_End_Event**, **Rider_Abandonment_Event**, and **EventCalendar_Heap** (min-heap of events for scheduling). Events carry a time and type; subclasses add ids and payload (e.g. `valid` for abandonment, `driver_id`/`rider_id`, `costs`/`fare` for dropoff).

---

## 2. People

### Driver

A **Driver** is an entity that can be resting, en_route, delivering, or clocked_out. The class only holds data; it does not generate it. Instances are created by `SystemState.add_driver()`, not directly.

- **Attributes**: `id`, `last_location` (x, y), `shift_start`, `shift_end`, `status`, and metrics `earnings`, `costs`, `resting_time`, `enroute_time`, `delivering_time`, `net_earning_rate`.
- **Constructor**: `Driver(id, last_location, shift_start, shift_end, status="resting")`. Status can be `"resting"`, `"en_route"`, `"delivering"`, or `"clocked_out"`; numeric metrics start at 0 (or `None` for `net_earning_rate`). Only drivers with status `"resting"` are considered available for matching (e.g. by `utility.matching.find_closest_driver`).

### Rider

A **Rider** is an entity requesting a trip from a pickup to a destination. The class only holds data. Instances are created by `SystemState.add_rider()`.

- **Attributes**: `id`, `spawn_loc`, `destination`, `abandonment` (a `Rider_Abandonment_Event` or `None` if immediately matched), `time_entered`, `pickup_time` (set when trip starts), and `status`.
- **Constructor**: `Rider(id, spawn_loc, destination, abandonment, time_entered, status="waiting-unpaired")`. Status can be `"waiting-unpaired"`, `"waiting-paired"`, `"en_route"`, `"delivered"`, or `"abandoned"`.

---

## 3. Simulation

### Simulation class

Orchestrates the run: parameters, random number generator, and (when running) the current `SystemState` and `EventCalendar_Heap`. Use the state-modifying methods on `SystemState` (e.g. `add_rider`, `add_driver`) rather than constructing `Driver`/`Rider` directly elsewhere.

#### Methods

- **`__init__(self, params=default_params, print_changes=False, drop_after_termination=True)`**  
  Sets map dimensions (`Height`, `Width`), `Termination` time, driver/rider arrival, shift, and abandonment distributions, optional spawn/destination distributions (`Rider Spawn X/Y`, `Driver Spawn X/Y`, `Rider Destination X/Y`), and RNG `Seed`. Creates `SystemState`, `EventCalendar_Heap` (initialised with a list of events: next driver_init, rider_init, and termination), and `History` with the initial state. If `print_changes` is True, logs event handling to stdout. If `drop_after_termination` is True (default), all drivers and riders are removed from the system when the termination event is processed.

- **`g_driver_arrival()`**  
  Returns one interarrival time (hours) until the next driver arrival, from the simulation's driver arrival distribution.

- **`g_driver_shift()`**  
  Returns one driver shift length (hours) from the driver shift distribution.

- **`g_driver_spawn()`**  
  Returns one driver spawn location (x, y) via `utility.geometry.random_point`.

- **`g_rider_arrival()`**  
  Returns one interarrival time (hours) until the next rider arrival.

- **`g_rider_spawn()`**  
  Returns one rider spawn location (x, y) via `utility.geometry.random_point`.

- **`g_abandonment()`**  
  Returns one time (hours) until rider abandonment from the rider abandonment distribution.

- **`g_unif_location()`**  
  Returns a random (x, y) point in the rectangle `[0, width] × [0, height]` via `utility.geometry.random_point`.

- **`g_unif(self, a=0, b=1)`**  
  Returns one sample from the uniform distribution on [a, b] using the simulation’s RNG.

- **`handle_driver_init()`**  
  Adds a new driver (spawn location, shift start/end), schedules a `Driver_Shift_End_Event`, and calls `handle_available_driver` to try to match the driver with a waiting rider (or set status to resting).

- **`handle_driver_shift_end(self, ev)`**  
  Handles a driver's shift end (`Driver_Shift_End_Event`). If the driver is resting, drops the driver from the system; otherwise the driver is still delivering and exit is deferred.

- **`handle_available_driver(self, driver_obj)`**  
  Tries to match the driver with a rider via `utility.matching.find_closest_rider`. If matched, calls `handle_trip`; otherwise sets driver status to `"resting"`.

- **`handle_trip(self, driver_obj, rider_obj)`**  
  Starts a trip: sets driver to `"en_route"` and rider to `"waiting-paired"`, invalidates the rider's abandonment event if present, computes pickup distance/cost and sets `rider_obj.pickup_time`, and schedules a `Pickup_Event`. After pickup, `handle_pickup` schedules the `Dropoff_Event` with trip costs and fare.

- **`handle_rider_init()`**  
  Samples pickup and destination with `g_unif_location`, tries to match with a free driver via `utility.matching.find_closest_driver`. Adds the rider (status `"waiting-unpaired"`). If matched, sets rider to `"waiting-paired"` and calls `handle_trip`; otherwise creates a `Rider_Abandonment_Event`, attaches it to the rider, and adds it to the calendar. Schedules the next rider arrival event.

- **`handle_dropoff(self, ev)`**
  Processes a `Dropoff_Event`: drops the rider, then either drops the driver if past `shift_end` or calls `handle_available_driver` to match the driver again.

- **`handle_abandonment(self, ev)`**  
  Processes a rider abandonment : if the event's `valid` flag is True, drops the rider with status `"abandoned"`; otherwise the rider was matched and the event is ignored.

- **`handle_termination(self)`**
  Called when the termination event is processed: drops all drivers and riders from the system.

- **`handle_pickup(self, ev)`**
  Processes a `Pickup_Event`: sets rider to `"en_route"` and driver to `"delivering"`, applies pickup cost to the driver, and schedules a `Dropoff_Event` with trip costs and fare.

- **`run_simulation()`**  
  Main loop. Resets `state` and reuses `event_calendar` and `history`. While `state.time < termination`: increments `state.iteration`, pops the next event, sets `state.time` to the event time, dispatches to the appropriate `handle_*` by event type (driver_init, rider_init, pickup, dropoff, abandonment, driver_shift_end, termination), and appends the current state to history. Returns `self`.

---

## 4. State

### SystemState class

Holds the current simulation state: time, active drivers and riders, and aggregate metrics (including net earning rates and caches). IDs for new drivers and riders are handed out via internal counters.

#### Methods

- **`__init__(self)`**  
  Sets `time` and `iteration` to 0; initialises empty dicts `drivers`, `riders`. Sets metrics (`total_earned`, `total_gas_cost`, `earnings_spread`, `total_rest_time`, `total_wait_time`, `total_abandonments`, `total_delivered`) to 0, initialises `net_earning_rates` and rate caches, and creates id generators for drivers and riders.

- **`add_driver(self, last_location, shift_start, shift_end)`**  
  Allocates the next driver id, creates a `Driver` with that id and the given arguments, stores it in `self.drivers`, and returns the new `Driver`.

- **`add_rider(self, spawn_loc, destination, abandonment, time_entered, status="waiting-unpaired")`**  
  Allocates the next rider id, creates a `Rider` with that id and the given arguments, stores it in `self.riders`, and returns the new `Rider`.

- **`drop_driver(self, id, status=None)`**  
  Removes the driver with the given `id` from `self.drivers`, adds their resting time and earnings to state totals, and appends their net earning rate to `net_earning_rates`. Returns the removed driver.

- **`drop_rider(self, id, status)`**  
  Removes the rider with the given `id` from `self.riders`, updates `total_wait_time` (from entrance to pickup if delivered), and increments `total_abandonments` or `total_delivered` according to `status` (`"abandoned"` or `"delivered"`). Returns the removed rider.

- **`drop_all_riders(self)`** / **`drop_all_drivers(self)`**  
  Removes all active riders or drivers from the system (e.g. at termination).

---

The following event classes and the event calendar are defined in the **Event** module (Event.py).

### Event

Base class for events in the simulation. Each event has a `time` and a `type` string (e.g. `"driver_init"`, `"rider_init"`, `"pickup"`, `"dropoff"`, `"driver_shift_end"`, `"abandonment"`, `"termination"`). Used for heap-based scheduling so the next event by time can be retrieved quickly.

#### Methods / behaviour

- **`__init__(self, time, type)`**  
  Stores `time` (float, simulation time) and `type` (str).

- **`__le__(self, other)`**  
  Returns `self.time <= other.time` so events can be ordered in a min-heap by time.

- **`__lt__(self, other)`**  
  Returns `self.time < other.time` for the same ordering.

- **`__str__(self)`**  
  Returns a string like `"Event <type> @time <time>"`.

---

### Pickup_Event

Subclass of `Event` for when a driver picks up a rider. `type="pickup"`. Carries `driver_id`, `rider_id`, and `cost` (pickup-leg petrol cost).

- **`__init__(self, time, driver_id, rider_id, cost)`**  
  Stores time, driver_id, rider_id, and cost.

---

### Dropoff_Event

Subclass of `Event` for trip completion. `type="dropoff"`. Carries `driver_id`, `rider_id`, `costs` (trip petrol cost), and `fare` so the handler can drop the rider and update the driver earnings and costs.

- **`__init__(self, time, driver_id, rider_id, costs, fare)`**  
  Stores time, ids, costs, and fare.

---

### Driver_Shift_End_Event

Subclass of `Event` for end of a driver's shift. `type="driver_shift_end"`. Carries `driver_id` so the handler can remove the driver if resting or defer if still delivering.

- **`__init__(self, time, driver_id)`**  
  Calls `super().__init__(time, "driver_shift_end")` and sets `self.driver_id`.

---

### Rider_Abandonment_Event

Subclass of `Event` for rider abandonment. `type="abandonment"`. Has `valid` (set to False when the rider is matched before the event fires) and `rider_id`.

- **`__init__(self, time, rider_id)`**  
  Calls `super().__init__(time, "abandonment")`, sets `self.valid = True` and `self.rider_id`. When the rider is matched before this time, set `valid` to False so the abandonment handler can skip.

---

### EventCalendar_Heap

Event calendar implemented as a min-heap of `Event` objects (by `time`). Used to always process the next event in time order.

#### Methods

- **`__init__(self, initial_Events)`**  
  Takes a list of `Event` (or subclass) objects, e.g. initial `Event(driver_init, "driver_init")`, `Event(rider_init, "rider_init")`, `Event(termination, "termination")`. Heapifies the list so the next event by time can be popped.

- **`next_event(self)`**  
  Pops and returns the event with smallest `time` from the heap (with `.time`, `.type`, and any subclass attributes such as `.rider_id`, `.driver_id`, `.valid`, `.costs`, `.fare`).

- **`add_event(self, new_event)`**  
  Pushes `new_event` (an `Event` or subclass, e.g. `Rider_Abandonment_Event`) onto the heap so it will be processed at its time.

---

### History

Appends snapshots of system state to an internal list of records for later KPI and plotting (retrieved via `get_history_df()`).

#### Methods

- **`__init__(self, initial_state)`**  
  Initialises the history with one record: the initial state's time, driver count, rider count, total earned, total rest time, total wait time, abandonments, deliveries, mean net earnings rate, and net earnings rate SD.

- **`add_row(self, state)`**  
  Appends a new record with the same metrics from the given `SystemState`.

- **`get_history_df(self)`**  
  Returns a pandas DataFrame with columns: Time, Driver Count, Rider Count, Total Earned, Total Rest Time, Total Wait Time, Abandonments, Deliveries, Mean Net Earnings Rate, Net Earnings Rate SD.

