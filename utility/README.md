# utility Package

## 1. High-level overview

The utility package provides shared helpers for geometry, matching, and money used by the Simulation package. It is organised into three modules:

- **geometry**: Point type and distance/location helpers. Defines an `XY` dataclass, Euclidean distance, uniform random points in a rectangle, and a placeholder for travel-time conversion.
- **matching**: Functions to find the closest available driver to a rider location and the closest waiting rider to a driver location. Used when pairing riders with drivers.
- **money**: Fare, petrol cost, and trip profit rules (formulas only; no state). Used to compute trip economics in the simulation.

---

## 2. geometry

### XY

A small dataclass for 2D points.

- **Attributes**: `x` (float), `y` (float).
- **Usage**: `geometry` functions that accept points can take either an `XY` instance or a tuple `(x, y)`; `_as_tuple` normalises to a tuple.

### Functions

- **`euclidean_distance(p1, p2)`**  
  Returns the Euclidean distance between two points in 2D. Accepts `XY` or tuple-like `(x, y)`; converts via `_as_tuple` then uses `math.hypot`.

- **`random_point(width, height, rng)`**  
  Returns a uniform random point in the rectangle `[0, width] × [0, height]` as a tuple `(x, y)`. Uses the provided `rng` (e.g. `numpy.random.RandomState`); if `rng` is None, uses `random.Random()`.

- **`_as_tuple(p)`**  
  Internal: converts an `XY` or tuple-like to a tuple of floats for use by other geometry functions.

---

## 3. matching

Functions to match riders to drivers (or the reverse) by distance. Assume driver objects have `last_location` and `status`; rider objects have `spawn_loc` and `status`. Driver status can be `"resting"`, `"en_route"`, `"delivering"`, or `"clocked_out"`; only `"resting"` drivers are considered available for matching.

### Functions

- **`find_closest_driver(rider_loc, drivers)`**  
  Takes a rider location (tuple or `XY`) and a dict of `driver_id -> driver` objects. Iterates over drivers with `status == "resting"`, computes Euclidean distance from `rider_loc` to each driver’s `last_location`, and returns the `driver_id` of the closest resting driver, or `None` if none are resting.

- **`find_closest_rider(driver_loc, riders)`**  
  Takes a driver location (tuple or `XY`) and a dict of `rider_id -> rider` objects. Iterates over riders with `status == "waiting-unpaired"`, computes Euclidean distance from `driver_loc` to each rider’s `spawn_loc`, and returns the `rider_id` of the closest waiting rider, or `None` if none are waiting.

---

## 4. money

Pure functions for fare, cost, and profit. No state; used by the simulation to compute trip economics.

### Functions

- **`fare(distance_od_miles)`**  
  Fare rule: `fare = 3 + 2 * distance_od_miles`. Returns a float (e.g. £ or $).

- **`petrol_cost(distance_total_miles)`**  
  Petrol cost rule: `cost = 0.2 * distance_total_miles`. Returns a float.

- **`trip_profit(distance_od_miles, distance_total_miles)`**  
  Convenience: returns `fare(distance_od_miles) - petrol_cost(distance_total_miles)` (profit for the trip given origin–destination distance and total distance driven).
