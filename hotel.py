from modules.rooms import Room, Maintenance
from datetime import date
from modules.guests import Guest
from modules.reservations import Reservation, RoomStay
from repositories import HotelRepository, InMemoryHotelRepository

class Hotel:
    def __init__(self, repository=None):
        self.repository = repository if repository is not None else InMemoryHotelRepository()

    @property
    def rooms(self):
        return self.repository.list_rooms()

    @property
    def guests(self):
        return self.repository.list_guests()

    @property
    def reservations(self):
        return self.repository.list_reservations()

    @property
    def maintenance(self):
        return self.repository.list_maintenance()

    def get_room(self,number):
        return self.repository.get_room(number)
    def add_room(self,number,category,capacity,price):
        self.repository.add_room(Room(number,category,capacity,price))
    def update_room(self,number,category=None,capacity=None,price=None,in_service=None):
        room = self.get_room(number)
        room.update(category,capacity,price,in_service)
        self.repository.save_room(room)
    def is_room_free(self,room,arrival,departure,ignore=None):
        if not room.in_service:
            return False
        for res in self.repository.list_reservations():
            if res is ignore:
                continue
            if res.status=="confirmed" or res.status=="checked_in":
                for stay in res.stays:
                    if stay.room==room:
                        if arrival<res.departure and departure>res.arrival:
                            return False
        for m in self.repository.list_maintenance():
            if m.room==room and m.overlaps(arrival,departure):
                return False
        return True
    def room_state(self,room,day):
        for m in self.repository.list_maintenance():
            if m.room==room and m.start<=day<m.end:
                return "maintenance"
        for res in self.repository.list_reservations():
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
        self.repository.add_maintenance(Maintenance(room,start,end,desc))
    def register_guest(self,guest_id,name,phone,email=""):
        guest_id=guest_id.strip()
        if guest_id in self.guests:
            return self.guests[guest_id]
        guest=Guest(guest_id,name,phone,email)
        self.repository.add_guest(guest)
        return guest
    def get_guest(self,guest_id):
        return self.repository.get_guest(guest_id)
    def update_guest(self,guest_id,phone=None,email=None):
        guest = self.get_guest(guest_id)
        guest.update_contact(phone,email)
        self.repository.save_guest(guest)
    def search_guests(self,text):
        text=text.lower()
        return [g for g in self.repository.list_guests().values() if text in g.name.lower() or text in g.guest_id.lower()]
    def guest_reservations(self,guest_id):
        return [res for res in self.repository.list_reservations() if res.guest_id==guest_id]


    def book(self,guest_id,arrival,departure,room_requests,discount=0):
        self.get_guest(guest_id)
        if arrival<date.today():
            raise ValueError("arrival cannot be in the past")
        numbers=[n for n,o in room_requests]
        if len(numbers)!=len(set(numbers)):
            raise ValueError("the same room was selected twice")
        stays=[]
        for number,occupants in room_requests:
            room=self.get_room(number)
            if not self.is_room_free(room,arrival,departure):
                raise ValueError(f"room {number} is not available for these dates")
            stays.append(RoomStay(room,occupants))
        res=Reservation(guest_id,arrival,departure,stays,discount)
        self.repository.add_reservation(res)
        return res
    def get_reservation(self,number):
        return self.repository.get_reservation(number)
    def modify(self,number,arrival=None,departure=None):
        res=self.get_reservation(number)
        if res.status!="confirmed":
            raise ValueError("only a confirmed reservation can be modified")
        new_arrival=arrival or res.arrival
        new_departure=departure or res.departure
        if new_arrival==res.arrival and new_departure==res.departure:
            raise ValueError("the dates are the same nothing to modify")
        if new_arrival!=res.arrival and new_arrival<date.today():
            raise ValueError("arrival cannot be in the past")
        if new_departure<=new_arrival:
            raise ValueError("departure must be after arrival")
        for stay in res.stays:
            if not self.is_room_free(stay.room,new_arrival,new_departure,ignore=res):
                raise ValueError(f"room {stay.room.number} is not available for these dates")
        res.arrival=new_arrival
        res.departure=new_departure
        self.repository.save_reservation(res)

    def change_room(self,number,old_room_number,new_room_number,occupants=None):
        res=self.get_reservation(number)
        if res.status!="confirmed":
            raise ValueError("only a confirmed reservation can be modified")
        stay=None
        for s in res.stays:
            if s.room.number==old_room_number:
                stay=s
        if stay is None:
            raise ValueError(f"room {old_room_number} is not in this reservation")
        new_room=self.get_room(new_room_number)
        if new_room is stay.room:
            raise ValueError("the new room is the same as the current room")
        for s in res.stays:
            if s.room is new_room:
                raise ValueError("this room is already in the reservation")
        if not self.is_room_free(new_room,res.arrival,res.departure,ignore=res):
            raise ValueError(f"room {new_room_number} is not available for these dates")
        new_stay=RoomStay(new_room,occupants or stay.occupants)
        res.stays[res.stays.index(stay)]=new_stay
<<<<<<< HEAD
        self.repository.save_reservation(res)

    def check_in(self, identifier):
        reservation = self.get_reservation(identifier)
        reservation.check_in()
        self.repository.save_reservation(reservation)
        return reservation

    def check_out(self, identifier):
        reservation = self.get_reservation(identifier)
        balance = reservation.check_out()
        self.repository.save_reservation(reservation)
        return balance

    def cancel(self, identifier):
        reservation = self.get_reservation(identifier)
        result = reservation.cancel()
        self.repository.save_reservation(reservation)
        return result

    def add_service(self, identifier, name, unit_price, quantity):
        reservation = self.get_reservation(identifier)
        reservation.add_service(name, unit_price, quantity)
        self.repository.save_reservation(reservation)
        return reservation

    def add_payment(self, identifier, kind, amount):
        reservation = self.get_reservation(identifier)
        reservation.add_payment(kind, amount)
        self.repository.save_reservation(reservation)
        return reservation
=======

    def delete_room(self,number):
        room=self.get_room(number)
        for res in self.repository.list_reservations():
            for stay in res.stays:
                if stay.room is room:
                    raise ValueError(f"room {number} has reservations and cannot be deleted")
        self.repository.delete_room(room)

    def delete_guest(self,guest_id):
        self.get_guest(guest_id)
        if len(self.guest_reservations(guest_id))>0:
            raise ValueError("this guest has reservations and cannot be deleted")
        self.repository.delete_guest(guest_id)
>>>>>>> 11b0895940f83731545119b254c004afd9e3652c
