# Importing standard libraries
from numpy import random
from scipy.stats import expon, uniform

# Importing package modules
from .State import *
from .People import *
from .Event import *
# import utility
import utility.geometry as geometry
import utility.matching as matching
import utility.money as money

default_width = default_height = 20

default_params = {
    "Height": default_height,
    "Width": default_width,
    "Termination": 100,#hours
    "Driver Arrival Distribution": expon(scale=1/3),    # Exponential scale parameter 1/lambda      
    "Driver Shift Distribution": uniform(5, 8-5),          # Uniform parameters loc=a, scale=b-a
    "Rider Arrival Distribution": expon(scale=1/30),       # Exponential scale parameter 1/lambda
    "Rider Abandonment Distribution": expon(scale=1/5),    # Exponential scale parameter 1/lambda
    "Rider Spawn X Distribution": uniform(0,default_width),
    "Rider Spawn Y Distribution": uniform(0,default_height), 
    "Driver Spawn X Distribution": uniform(0,default_width),
    "Driver Spawn Y Distribution": uniform(0,default_height),
    "Rider Destination X Distribution": uniform(0,default_width),
    "Rider Destination Y Distribution": uniform(0,default_height),
    "Seed": 2026
}

class Simulation:
    
    def __init__(self, params=default_params, print_changes=False, drop_after_termination=True):
        """
        Initialise the simulation with the given parameters and optional verbosity.

        Args:
            params (dict): Simulation parameters. Expected keys:
                - Height (int): Height of the simulation map in miles.
                - Width (int): Width of the simulation map in miles.
                - Termination (float): Simulation end time in hours.
                - Driver Arrival Distribution: scipy.stats rv for driver interarrival times.
                - Driver Shift Distribution: scipy.stats rv for driver shift length.
                - Rider Arrival Distribution: scipy.stats rv for rider interarrival times.
                - Rider Abandonment Distribution: scipy.stats rv for rider abandonment time.
                - Seed (int): Random seed for reproducibility.
                Optional spawn/destination distributions: Rider Spawn X/Y, Driver Spawn X/Y,
                Rider Destination X/Y (scipy.stats rvs); if omitted, uniform over map is used.
            print_changes (bool, optional): If True, log event handling to stdout. Defaults to False.
        """
        # Extracting
        self.height = params["Height"]
        self.width = params["Width"]
        self.termination = params["Termination"]
        self.driver_arrival_rv = params["Driver Arrival Distribution"]
        self.driver_shift_rv = params["Driver Shift Distribution"]
        self.rider_arrival_rv = params["Rider Arrival Distribution"]
        self.rider_abandonment_rv = params["Rider Abandonment Distribution"]
        self.seed = params["Seed"]
        #gonna store the params to make this quicker
        self.params:dict = params
        self.rng = random.RandomState(self.seed)
        self.print_changes = print_changes

        # Initialize system state object
        self.state = SystemState()
        
        #add initial events to the event calendar
        self.event_calendar = EventCalendar_Heap([
            Event(time=self.g_driver_arrival(), type="driver_init"),
            Event(time=self.g_rider_arrival(), type="rider_init"),
            Event(time=self.termination, type="termination")
        ])

        # Initialize history object with initial system state
        self.history = History(self.state)

        # Optionally drop all drivers and riders from the system at termination
        self.drop_after_termination = drop_after_termination

    def g_driver_arrival(self):
        """One interarrival time (hours) until next driver arrival."""
        return self.driver_arrival_rv.rvs(random_state=self.rng)

    def g_driver_shift(self):
        """One driver shift length (hours)."""
        return self.driver_shift_rv.rvs(random_state=self.rng)

    def g_driver_spawn(self):
        """One driver spawn location (x, y) in miles."""
        #we're gonna truncate the samples to within the map
        # by rejection sampling
        x, y = float("inf"), float("inf")
        
        while not( 0 <= x and x<= self.width) :
            x = self.params["Driver Spawn X Distribution"].rvs(1, random_state=self.rng)[0]
        
        while not(0 <= y and y<= self.height):
            y = self.params["Driver Spawn Y Distribution"].rvs(1, random_state=self.rng)[0]

        return (x,y)

    def g_rider_arrival(self):
        """One interarrival time (hours) until next rider arrival."""
        return self.rider_arrival_rv.rvs(random_state=self.rng)

    def g_rider_spawn(self):
        """One rider spawn location (x, y) in miles."""
        #we're gonna truncate the samples to within the map
        # by rejection sampling
        x, y = float("inf"), float("inf")
        
        while not( 0 <= x and x<= self.width) :
            x = self.params["Rider Spawn X Distribution"].rvs(1, random_state=self.rng)[0]
        
        while not(0 <= y and y<= self.height):
            y = self.params["Rider Spawn Y Distribution"].rvs(1, random_state=self.rng)[0]

        return (x,y)
    
    def g_rider_destination(self):
        """One rider spawn destination (x, y) in miles."""
        #we're gonna truncate the samples to within the map
        # by rejection sampling
        x, y = float("inf"), float("inf")
        
        while not( 0 <= x and x<= self.width) :
            x = self.params["Rider Destination X Distribution"].rvs(1, random_state=self.rng)[0]
        
        while not(0 <= y and y<= self.height):
            y = self.params["Rider Destination Y Distribution"].rvs(1, random_state=self.rng)[0]

        return (x,y)

    def g_abandonment(self):
        """One time (hours) until rider abandonment."""
        return self.rider_abandonment_rv.rvs(random_state=self.rng)

    def g_unif_location(self):
        """Uniform random (x, y) point in the simulation region [0, width] x [0, height] (miles)."""
        return geometry.random_point(self.width, self.height, self.rng)

    def g_unif(self, a=0, b=1):
        """Single sample from Uniform(a, b). Returns a scalar float."""
        return self.rng.uniform(a, b, size=1)[0]

    def handle_driver_init(self):
        """Handle a new driver arriving in the system"""
        # Add driver to system state
        spawn_loc = self.g_driver_spawn()
        shift_start = self.state.time
        shift_end_time = shift_start + self.g_driver_shift()

        driver_obj = self.state.add_driver(
            last_location=spawn_loc,
            shift_start=shift_start,
            shift_end=shift_end_time
        )
        if self.print_changes: print(f"new Driver{driver_obj.id}")
        
        # Schedule driver shift end
        shift_over_event = Driver_Shift_End_Event(
            time = shift_end_time,
            driver_id = driver_obj.id
        )
        self.event_calendar.add_event(shift_over_event)

        # Schedule next driver arrival
        driver_init_event = Event(
            time = self.state.time + self.g_driver_arrival(),
            type = "driver_init"
        )
        self.event_calendar.add_event(driver_init_event)

        # Try to match driver with a rider (or driver waits)
        self.handle_available_driver(driver_obj)

    def handle_trip(self, driver_obj: Driver, rider_obj: Rider):
        """
        Start a trip: match driver and rider, invalidate abandonment, set pickup time, schedule Pickup_Event.

        Args:
            driver_obj (Driver): The driver assigned to the trip.
            rider_obj (Rider): The rider to be picked up.
        """

        # Locations
        start_loc = rider_obj.spawn_loc
        driver_loc = driver_obj.last_location

        # Update driver and rider states
        driver_obj.status = "en_route"
        rider_obj.status = "waiting-paired"

        #nullify any abandonment event
        if isinstance(rider_obj.abandonment, Rider_Abandonment_Event):
            rider_obj.abandonment.valid = False

        # get the trip details
        dist_for_pickup =  geometry.euclidean_distance(driver_loc, start_loc)
        cost_for_pickup_trip = money.petrol_cost(dist_for_pickup)
        time_for_pickup_trip = self.g_unif(.8*(dist_for_pickup/20), 1.2*(dist_for_pickup/20))
        pickup_time = self.state.time + time_for_pickup_trip

        rider_obj.pickup_time = pickup_time
        # create a pick up event
        self.event_calendar.add_event(Pickup_Event(
            time=pickup_time, driver_id=driver_obj.id, rider_id=rider_obj.id, cost=cost_for_pickup_trip
        ))

        if self.print_changes: 
            print(f"trip rider{rider_obj.id} driver{driver_obj.id} will be picked up at {pickup_time:.2f}")

    def handle_available_driver(self, driver_obj):
        """
        Try to match the driver with the closest waiting (waiting-unpaired) rider; if none, set driver status to resting.

        Args:
            driver_obj (Driver): The driver to match; must be available (e.g. just arrived or just finished a dropoff).
        """
        # try match with a rider
        rider_id = matching.find_closest_rider(
            driver_loc=driver_obj.last_location,
            riders = self.state.riders
        )
        if rider_id:
            if self.print_changes: 
                print(f"matched R{rider_id} with D{driver_obj.id}")
            #if matched start a trip
            self.handle_trip(driver_obj, self.state.riders[rider_id]) 
        else:
            #otherwise the driver waits
            driver_obj.status = "resting"
            if self.print_changes: 
                print(f"driver{driver_obj.id} sitting around")

    def handle_driver_shift_end(self, ev: Driver_Shift_End_Event):
        """
        Process end of a driver's shift: remove driver if resting, otherwise defer exit until after dropoff.

        Args:
            ev (Driver_Shift_End_Event): Event carrying driver_id.
        """
        driver_obj = self.state.drivers[ev.driver_id]
        #if the driver is idle, they will exit the system
        if driver_obj.status == "resting":
            if self.print_changes: 
                print(f"Driver{ev.driver_id} finishes their shift")
            self.state.drop_driver(driver_obj.id)
        else:
            #if the driver is still delivering then they will exit at that stage
            if self.print_changes: 
                print(f"Driver{driver_obj.id} cant leave yet")
            return
            
    def handle_rider_init(self):
        """Handle a new rider arriving in the system"""
        # Determine start and dropoff locations
        start_loc = self.g_rider_spawn()
        dest_loc = self.g_rider_destination()

        # First try match a rider with a free driver
        driver_id = matching.find_closest_driver(start_loc, self.state.drivers)

        # Initializing rider object as unpaired
        rider_obj = self.state.add_rider(
            spawn_loc = start_loc,
            destination = dest_loc,
            abandonment = None,
            time_entered = self.state.time,
            status = "waiting-unpaired"
        )

        # If a driver is available, this will execute
        if driver_id:
            # The rider status is updated to paired
            rider_obj.status = "waiting-paired"
            
            # get the matched driver 
            driver_obj = self.state.drivers[driver_id]

            # Updates driver and rider state + schedules dropoff event
            self.handle_trip(driver_obj, rider_obj)

        else:
            # Creating abandonment event
            abandonment_ev = Rider_Abandonment_Event(
                time = self.g_abandonment() + self.state.time,
                rider_id = rider_obj.id
            )

            rider_obj.abandonment = abandonment_ev
            self.event_calendar.add_event(abandonment_ev)
            if self.print_changes: 
                print(f"rider{rider_obj.id} waiting")
        
        #add the next rider arrival event
        self.event_calendar.add_event(
            Event(
                time = self.state.time + self.g_rider_arrival(),
                type = "rider_init"
            )
        )

    def handle_pickup(self, ev: Pickup_Event):
        """
        Process pickup: set rider en_route, driver delivering, apply pickup cost, schedule Dropoff_Event.

        Args:
            ev (Pickup_Event): Event carrying driver_id, rider_id, and pickup cost.
        """

        rider_obj = self.state.riders[ev.rider_id]
        driver_obj = self.state.drivers[ev.driver_id]

        # Update states
        rider_obj.status = "en_route"
        driver_obj.status = "delivering"
        driver_obj.costs += ev.cost  #the fuel costs for the pickup journey
        driver_obj.last_location = rider_obj.spawn_loc

        # Calculate trip distance
        dist_for_trip = geometry.euclidean_distance(rider_obj.spawn_loc, rider_obj.destination)
        # Generate trip time
        time_for_trip = self.g_unif(.8*(dist_for_trip/20), 1.2*(dist_for_trip/20))

        # Schedule dropoff event
        self.event_calendar.add_event(Dropoff_Event(
            time = self.state.time + time_for_trip,
            rider_id = rider_obj.id, 
            driver_id=driver_obj.id,
            costs = money.petrol_cost(dist_for_trip),
            fare = money.fare(dist_for_trip)
        ))

        if self.print_changes:
            print(f"D{driver_obj.id} picked up R{rider_obj.id} will be dropped off at {self.state.time + time_for_trip:.2f}")

    def handle_dropoff(self, ev: Dropoff_Event):
        """
        Process trip completion: drop rider, update driver costs/earnings; then match driver again or drop if shift over.

        Args:
            ev (Dropoff_Event): Event carrying driver_id, rider_id, costs, and fare.
        """
        # update states
        rider_obj = self.state.riders[ ev.rider_id ]
        driver_obj = self.state.drivers[ ev.driver_id ]

        # Update driver costs and earnings
        driver_obj.costs += ev.costs
        driver_obj.earnings += ev.fare
        driver_obj.last_location = rider_obj.destination

        # The rider exits the simulation (delivered to destination)
        self.state.drop_rider(ev.rider_id, "delivered")

        if self.print_changes:
            print(f"D{ev.driver_id} dropped off R{ev.rider_id}")


        #if the driver has stayed past their shift they exit the system
        if self.state.time >= driver_obj.shift_end:
            if self.print_changes: 
                print(f"driver{driver_obj.id} finishes late")

            self.state.drop_driver(driver_obj.id, "clocked_out")

        else:
            #otherwise we try match them again
            self.handle_available_driver(driver_obj)
        
    def handle_abandonment(self, ev: Rider_Abandonment_Event):
        """
        Process rider abandonment: drop rider with status abandoned only if ev.valid is True (not yet matched).

        Args:
            ev (Rider_Abandonment_Event): Event carrying rider_id and valid flag.
        """
        # check if the event has been nullified 
        # i.e the rider found a driver        
        if ev.valid:
            if self.print_changes: 
                print(f"rider{ev.rider_id} abandons")
            self.state.drop_rider(ev.rider_id, status="abandoned")   
        else:
            if self.print_changes: 
                print(f"ignoring abandonment for rider{ev.rider_id}")

    def handle_termination(self):
        """End the simulation: remove all drivers and riders from the system."""
        # Optionally drop all drivers and riders from the system at termination
        if self.drop_after_termination:
            self.state.drop_all_drivers()
            self.state.drop_all_riders()
        
        if self.print_changes:
            print(f"This is the end\nClose your eyes and count to ten.")

    def run_simulation(self):
        '''
        Runs the discrete-event loop until termination time.

        Resets system state at start, then repeatedly pops the next event, advances time,
        handles the event, and records state to history. Call this after constructing
        the Simulation (and before using history or KPIs).

        Returns:
            self: The simulation instance (for chaining).
        '''
        # Reset system state; event_calendar and history from __init__ are reused
        self.state = SystemState()
        
        # Main simulation loop
        while self.state.time < self.termination:
            
            # Updating iteration in system state
            self.state.iteration +=1
            current_event = self.event_calendar.next_event()
            if self.print_changes: 
                print("="*5, current_event)
            self.state.time = current_event.time
            event_type = current_event.type  
            # added as the event_calendar returns the time and event, so we need to update the state time

            if event_type == "driver_init":
                self.handle_driver_init()

            elif event_type == "rider_init":
                self.handle_rider_init()

            elif event_type == "pickup":
                self.handle_pickup(current_event)

            elif event_type == "dropoff":
                self.handle_dropoff(current_event)

            elif event_type == "abandonment":
                self.handle_abandonment(current_event)

            elif event_type == "driver_shift_end":
                self.handle_driver_shift_end(current_event)

            elif event_type == "termination":
                self.handle_termination()
                
            else:
                print(f"What's {event_type=} ? we've mistyped somewhere")

            # Update history with recently updated state
            self.history.add_row(self.state)

        # This returns all attributes of the Simulation class object
        return self