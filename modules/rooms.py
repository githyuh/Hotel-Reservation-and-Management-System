from uuid import uuid4

class Room:
    categories=("standard", "deluxe", "suite")
    def __init__(self,number, category,capacity, price,in_service=True):
        if category not in Room.categories:
            raise ValueError(f"invalid category must be one of {Room.categories}")
        if capacity<1 or capacity>10:
            raise ValueError("capacity must be between 1 and 10")
        if price<=0:
            raise ValueError("price must be greater than 0")
        self.number=number
        self.category=category
        self.capacity=capacity
        self.price=price
        self.in_service=in_service
    def update(self, category=None,capacity=None,price=None,in_service=None):
        if category is not None:
            if category not in Room.categories:
                raise ValueError(f"invalid category must be one of {Room.categories}")
            self.category=category
        if capacity is not None:
            if capacity<1 or capacity>10:
                raise ValueError("capacity must be between 1 and 10")
            self.capacity=capacity
        if price is not None:
            if price<=0:
                raise ValueError("price must be greater than 0")
            self.price=price
        if in_service is not None:
            self.in_service=in_service
class Maintenance:
    def __init__(self, room, start, end, desc=""):
        if end<=start:
            raise ValueError("end date must be after start date")
        self.maintenance_id = str(uuid4())
        self.room=room
        self.start=start
        self.end=end
        self.desc=desc
    def overlaps(self,arrival,departure):
        return arrival<self.end and departure>self.start