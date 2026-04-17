"""
money.py

Fare and cost calculations for the ride-hailing simulation.

- Distances are in miles.
- Fare is based on origin-destination (OD) distance only.
- Petrol cost is based on total miles driven (pickup + trip).

All functions return float values.
"""

# Pricing Parameters
BASE_FARE = 3.0            # fixed starting fare
PER_MILE_RATE = 2.0        # fare per mile (OD distance)
PETROL_COST_PER_MILE = 0.2 # cost per mile driven


def fare(distance_od_miles):
    '''
    Compute the fare charged to a rider based on origin-destination distance.

    Args:
        distance_od_miles: float, origin-destination distance in miles (must be >= 0)

    Returns:
        float total fare.
    '''
    if distance_od_miles < 0:
        raise ValueError("distance_od_miles must be >= 0")

    return 3.0 + 2.0 * float(distance_od_miles)


def petrol_cost(distance_total_miles):
    '''
    Compute petrol cost incurred by the driver based on total miles driven.

    Args:
        distance_total_miles: float, total distance driven (pickup + trip) in miles (must be >= 0)

    Returns:
        float petrol cost.
    '''
    if distance_total_miles < 0:
        raise ValueError("distance_total_miles must be >= 0")

    return 0.2 * float(distance_total_miles)


def trip_profit(distance_od_miles, distance_total_miles):
    '''
    Compute driver profit from a completed trip.

    Args:
        distance_od_miles: float, origin-destination distance in miles
        distance_total_miles: float, total distance driven (pickup + trip)

    Returns:
        float net profit for the driver.
    '''
    return fare(distance_od_miles) - petrol_cost(distance_total_miles)