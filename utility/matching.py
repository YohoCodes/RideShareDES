"""
matching.py

Driver-Rider matching utilities.

This module implements nearest driver matching using Euclidean distance.
The matching rules are:
- Drivers eligible for matching:
    status == "resting"
- Riders eligible for matching:
    status == "waiting-unpaired"

Both functions return the ID of the closest valid entity,
or None if no match exists.

Used by:
- Simulation.handle_available_driver
- Simulation.handle_rider_init

"""


from .geometry import euclidean_distance


def find_closest_driver(rider_loc, drivers):
    '''
    Return driver_id of closest available (resting) driver.
    
    Args:
        rider_loc: (x, y) location of rider
        drivers: dictionary {driver_id: Driver}

    Returns:
        int driver_id if match found, otherwise None.

    Driver objects must have last_location and status.
    '''

    best_id = None
    best_dist = float('inf')

    for driver_id, driver in drivers.items():
        # Find only resting drivers
        if getattr(driver, "status", None) != "resting":
            continue

        driver_loc = getattr(driver, "last_location", None)
        if driver_loc is None:
            continue

        dist = euclidean_distance(rider_loc, driver_loc)

        if dist < best_dist:
            best_dist = dist
            best_id = driver_id

    return best_id

def find_closest_rider(driver_loc, riders):
    '''
    Return rider_id of closest waiting (waiting-unpaired) rider.

    Args:
        driver_loc: (x, y) location of driver
        riders: dictionary {rider_id: Rider}

    Returns:
        int rider_id if match found, otherwise None.

    Rider objects must have spawn_loc and status.
    '''

    best_id = None
    best_dist = float("inf")

    for rider_id, rider in riders.items():

        # Only unpaired waitting riders
        if getattr(rider, "status", None) != "waiting-unpaired":
            continue

        rider_loc = getattr(rider, "spawn_loc", None)
        if rider_loc is None:
            continue

        dist = euclidean_distance(driver_loc, rider_loc)

        if dist < best_dist:
            best_dist = dist
            best_id = rider_id

    return best_id