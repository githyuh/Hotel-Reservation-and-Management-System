from modules.rooms import Room, Maintenance
class Hotel:
    def __init__(self):
        self.rooms=[]
        self.guests={}
        self.reservations=[]
        self.maintenance=[]
    def get_room(self,number):
        for room in self.rooms:
            if room.number==number:
                return room
        raise ValueError(f"room {number} not found")
    def add_room(self,number,category,capacity,price):
        for room in self.rooms:
            if room.number==number:
                raise ValueError(f"room {number} already exists")
        self.rooms.append(Room(number,category,capacity,price))
    def update_room(self,number,category=None,capacity=None,price=None,in_service=None):
        self.get_room(number).update(category,capacity,price,in_service)
    def is_room_free(self,room,arrival,departure):
        if not room.in_service:
            return False
        for res in self.reservations:
            if res.status=="confirmed" or res.status=="checked_in":
                for stay in res.stays:
                    if stay.room==room:
                        if arrival<res.departure and departure>res.arrival:
                            return False
        
        for m in self.maintenance:
            if m.room==room and m.overlaps(arrival,departure):
                return False
        return True
    def room_state(self,room,day):
        for m in self.maintenance:
            if m.room==room and m.start<=day<m.end:
                return "maintenance"
        for res in self.reservations:
            if res.status=="confirmed" or res.status=="checked_in":
                for stay in res.stays:
                    if stay.room==room and res.arrival<=day<res.departure:
                        if res.status=="checked_in":
                            return "occupied"
                        return "booked"             
        return "available"
    def free_rooms(self,arrival,departure):
       return [room for room in self.rooms if self.is_room_free(room,arrival,departure)]
    def add_maintenance(self,room,start,end,desc=""):
        self.get_room(room.number)
        if not self.is_room_free(room,start,end):
            raise ValueError(f"room {room.number} is not free between {start} and {end}")
        self.maintenance.append(Maintenance(room,start,end,desc))