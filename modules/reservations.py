from datetime import date, datetime
from uuid import uuid4

SERVICES = [("Breakfast", 15.0), ("Laundry", 10.0), ("Parking", 8.0), ("Airport transfer", 40.0)]


class RoomStay:
    def __init__(self, room, occupants):
        if occupants < 1 or occupants > room.capacity:
            raise ValueError(f"occupants must be between 1 and {room.capacity} for room {room.number}")
        self.room = room
        self.occupants = occupants
        self.price_per_night = room.price      

    @classmethod
    def restore(cls, room, occupants, price_per_night):
        stay = cls.__new__(cls)
        stay.room = room
        stay.occupants = occupants
        stay.price_per_night = price_per_night
        return stay


class Service:
    def __init__(self, name, unit_price, quantity):
        if unit_price <= 0:
            raise ValueError("unit price must be greater than 0")
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        self.name = name
        self.unit_price = unit_price           
        self.quantity = quantity
        self.usage_date = date.today()

    def total(self):
        return self.unit_price * self.quantity


class Payment:
    kinds = ("deposit", "payment", "refund")

    def __init__(self, kind, amount):
        self.kind = kind
        self.amount = amount
        self.pay_date = date.today()


class Reservation:
    def __init__(self, guest_id, arrival, departure, stays, discount=0):
        if departure <= arrival:
            raise ValueError("departure must be after arrival")
        if len(stays) == 0:
            raise ValueError("a reservation needs at least one room")
        if discount < 0 or discount > 30:
            raise ValueError("the discount must be between 0 and 30")
        self.reservation_id = str(uuid4())
        self.guest_id = guest_id
        self.arrival = arrival
        self.departure = departure
        self.stays = stays
        self.discount = discount
        self.status = "confirmed"
        self.cancellation_fee = 0.0
        self.services = []
        self.payments = []
        self.check_in_time = None
        self.check_out_time = None

    def nights(self):
        return (self.departure - self.arrival).days

    def total_price(self):
        per_night = sum(s.price_per_night for s in self.stays)
        return per_night * self.nights() * (1 - self.discount / 100)

    def service_total(self):
        return sum(s.total() for s in self.services)

    def invoice_total(self):
        if self.status == "cancelled":
            return self.cancellation_fee
        return self.total_price() + self.service_total()

    def paid(self):
        total = 0.0
        for p in self.payments:
            if p.kind == "refund":
                total -= p.amount
            else:
                total += p.amount
        return total

    def balance(self):
        return self.invoice_total() - self.paid()

    def check_in(self):
        if self.status != "confirmed":
            raise ValueError("only a confirmed reservation can check in")
        if date.today() < self.arrival:
            raise ValueError(f"too early: the arrival date is {self.arrival}")
        self.status = "checked_in"
        self.check_in_time = datetime.now()

    def check_out(self):
        if self.status != "checked_in":
            raise ValueError("check-out is only possible after check-in")
        self.status = "checked_out"
        self.check_out_time = datetime.now()
        return self.balance()         

    def cancel(self):
        if self.status != "confirmed":
            raise ValueError("only a confirmed reservation can be cancelled")
        days_left = (self.arrival - date.today()).days
        fee = 0.0
        if days_left < 2:
            fee = 0.2 * self.total_price()
        self.status = "cancelled"
        self.cancellation_fee = fee
        refund = 0.0
        if self.paid() > fee:
            refund = self.paid() - fee
            self.payments.append(Payment("refund", refund))
        return fee, refund

    def add_service(self, name, unit_price, quantity):
        if self.status in ("cancelled", "checked_out"):
            raise ValueError("services can only be added to an active reservation")
        self.services.append(Service(name, unit_price, quantity))

    def add_payment(self, kind, amount):
        if kind not in Payment.kinds:
            raise ValueError("type must be deposit, payment or refund")
        if amount <= 0:
            raise ValueError("the amount must be above 0")
        if kind == "refund":
            if amount > self.paid():
                raise ValueError("refund is higher than the amount already paid")
        elif amount > self.balance():
            raise ValueError(f"payment is higher than the remaining balance ({self.balance()} DT)")
        self.payments.append(Payment(kind, amount))