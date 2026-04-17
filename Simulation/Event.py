import heapq


class Event:
    '''
    Represents a simulation event with a time and type for heap-based scheduling.
    Events are ordered by time so the calendar can always return the next event.
    '''

    def __init__(self, time, type):
        '''
        Arguments:
            time (float): Simulation time at which this event occurs.
            type (str): Event type (e.g. "driver_init", "rider_init", "pickup", "dropoff", "abandonment", "driver_shift_end", "termination").
        '''
        self.time = time
        self.type = type

    def __le__(self, other):
        return self.time <= other.time
    
    def __lt__(self, other):
        return self.time < other.time

    def __str__(self):
        return f"Event {self.type:>20} @time {self.time:.2f}"


class Pickup_Event(Event):
    '''
    Event fired when a rider is picked up by a driver.
    Carries driver_id, rider_id, and pickup cost for the handler.
    '''

    def __init__(self, time, driver_id, rider_id, cost):
        '''
        Arguments:
            time (float): Simulation time at which the pickup occurs.
            driver_id (int): Id of the driver.
            rider_id (int): Id of the rider.
            cost (float): Petrol cost for the pickup leg.
        '''
        super().__init__(time, "pickup")
        self.driver_id = driver_id
        self.rider_id = rider_id
        self.cost= cost


class Dropoff_Event(Event):
    '''
    Event fired when a driver completes a trip and drops off a rider.
    Carries driver_id and rider_id so the handler can update both entities.
    '''

    def __init__(self, time, driver_id, rider_id, costs, fare):
        '''
        Arguments:
            time (float): Simulation time at which the dropoff occurs.
            driver_id (int): Id of the driver completing the trip.
            rider_id (int): Id of the rider being dropped off.
            costs (float): Petrol cost for the trip leg.
            fare (float): Fare charged to the rider for the trip.
        '''
        super().__init__(time, "dropoff")
        self.driver_id = driver_id
        self.rider_id = rider_id
        self.costs = costs
        self.fare = fare

class Driver_Shift_End_Event(Event):
    '''
    Event fired when a driver's shift ends and they leave the system.
    Carries driver_id so the handler can remove the driver from the active set.
    '''

    def __init__(self, time, driver_id):
        '''
        Arguments:
            time (float): Simulation time at which the driver's shift ends.
            driver_id (int): Id of the driver whose shift is ending.
        '''
        super().__init__(time, "driver_shift_end")
        self.driver_id = driver_id

class Rider_Abandonment_Event(Event):
    '''
    Event fired when a waiting rider abandons (e.g. after waiting too long).
    The valid flag is set to False if the rider is matched before this event is processed, so the handler can skip.
    '''

    def __init__(self, time, rider_id):
        '''
        Arguments:
            time (float): Simulation time at which the rider abandons.
            rider_id (int): Id of the rider who may abandon.
        '''
        super().__init__(time, "abandonment")
        self.valid = True  # set to False if rider is matched before this event is processed
        self.rider_id = rider_id

class EventCalendar_Heap:
    '''
    Min-heap of Event objects ordered by time. Used to schedule and retrieve the next simulation event.
    Supports adding new events and always returns the event with the smallest time.
    '''

    def __init__(self, initial_Events):
        '''
        Build the event calendar from an initial list of events and heapify by time.

        Arguments:
            initial_Events (list of Event): List of Event (or subclass) instances to schedule;
                e.g. [Event(driver_init, "driver_init"), Event(rider_init, "rider_init"), Event(termination, "termination")].
        '''

        self.the_queue = initial_Events

        heapq.heapify(self.the_queue)

    def next_event(self):
        '''
        Pops and returns the next event (smallest time) from the calendar.

        Returns:
            Event: The next event. Subclasses add .driver_id, .rider_id, .cost(s), .fare, .valid as needed.
        '''
        return heapq.heappop(self.the_queue)
    
    def add_event(self, new_event:Event):
        '''
        Adds an event to the calendar heap.

        Arguments:
            new_event (Event): Event to schedule.
        '''
        heapq.heappush(self.the_queue, new_event)