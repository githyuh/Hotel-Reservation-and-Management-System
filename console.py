from datetime import date, timedelta
from modules.reservations import SERVICES
from modules.statistics import Statistics
from modules.rooms import Room

def ask_date(text):
    while True:
        try:
            return date.fromisoformat(input(text).strip())
        except ValueError:
            print("enter a valid date (example: 2026-12-20)")

def ask_int(text):
    while True:
        try:
            return int(input(text))
        except ValueError:
            print("Please enter a valid number.")

def ask_float(text):
    while True:
        try:
            return float(input(text))
        except ValueError:
            print("Please enter a valid number.")
def ask_future_date(text):
    while True:
        d = ask_date(text)
        if d < date.today():
            print("[Error] the date cannot be in the past.")
            continue
        return d

def ask_end_date(text, start, allow_same=False):
    while True:
        end = ask_date(text)
        if end < start or (end == start and not allow_same):
            if allow_same:
                print("[Error] the end date cannot be before the start date.")
            else:
                print("[Error] the end date must be after the start date.")
            continue
        return end

def ask_phone(text, required=True):
    while True:
        phone = input(text).strip()
        if phone == "" and not required:
            return ""
        cleaned = phone.replace("+", "").replace(" ", "")
        if not cleaned.isdigit():
            print("[Error] invalid phone number, digits only.")
            continue
        return phone
def ask_reservation(hotel):
    if len(hotel.reservations) == 0:
        print("There are no reservations yet.")
        return None
    while True:
        number = ask_int("Reservation number (or 0 to go back): ")
        if number == 0:
            return None
        try:
            return hotel.get_reservation(number)
        except ValueError as e:
            print("[Error]", e)

def view_catalog(hotel):
    print("ROOM CATALOG (today)")
    for room in hotel.rooms:
        state = hotel.room_state(room, date.today())
        if not room.in_service:
            state = "out of service"
        print(f"Room {room.number} | {room.category} | Capacity: {room.capacity} | Price: {room.price} DT | {state}")

def add_maintenance_menu(hotel):
    while True:
        number = ask_int("Room number to put under maintenance (0 to cancel): ")
        if number == 0:
            return
        try:
            room = hotel.get_room(number)
            break
        except ValueError as e:
            print("[Error]", e)
    while True:
        start = ask_date("Maintenance start (example: 2026-12-20): ")
        end = ask_end_date("Maintenance end: ", start)
        if not hotel.is_room_free(room, start, end):
            print("[Error] the room has a reservation or maintenance in this period (or is out of service).")
            continue
        try:
            hotel.add_maintenance(room, start, end)
        except ValueError as e:
            print("[Error]", e)
            continue
        print(f"Room {number} is under maintenance from {start} to {end}.")
        return

def add_room_menu(hotel):
    while True:
        number = ask_int("Room number: ")
        try:
            hotel.get_room(number)
            print("[Error] this room number already exists.")
        except ValueError:
            break
    while True:
        category = input("Category (standard/deluxe/suite): ").strip().lower()
        if category not in Room.categories:
            print("[Error] category must be one of", Room.categories)
            continue
        break
    while True:
        capacity = ask_int("Capacity: ")
        if capacity < 1:
            print("[Error] capacity must be at least 1.")
            continue
        break
    while True:
        price = ask_float("Price per night (DT): ")
        if price <= 0:
            print("[Error] price must be greater than 0.")
            continue
        break
    hotel.add_room(number, category, capacity, price)
    print("Room added.")

def free_rooms_menu(hotel):
    arrival = ask_date("From (example: 2026-12-20): ")
    departure = ask_end_date("To: ", arrival)
    rooms = hotel.free_rooms(arrival, departure)
    if len(rooms) == 0:
        print("No free room in this period.")
    for room in rooms:
        print(f"Room {room.number} | {room.category} | {room.price} DT")


def view_guest_records(hotel):
    print("\n GUESTS ")
    if len(hotel.guests) == 0:
        print("No guests registered yet")
        return
    for guest in hotel.guests.values():
        print(f"{guest.name} | ID: {guest.guest_id} | Phone: {guest.phone} | Email: {guest.email}")
        for res in hotel.guest_reservations(guest.guest_id):
            rooms = ", ".join(str(s.room.number) for s in res.stays)
            print(f"    Room(s) {rooms} | {res.arrival} -> {res.departure} | {res.status} | Total: {res.invoice_total()} DT")


def ask_rooms(hotel, arrival, departure):
    room_requests = []
    while True:
        number = ask_int("Room number (0 to cancel the reservation): ")
        if number == 0:
            return None
        try:
            room = hotel.get_room(number)
        except ValueError as e:
            print("[Error]", e)
            continue
        if number in [n for n, o in room_requests]:
            print("[Error] this room is already in the reservation.")
            continue
        if not hotel.is_room_free(room, arrival, departure):
            print(f"[Error] room {number} is not available for these dates.")
            continue
        while True:
            occupants = ask_int("Number of occupants: ")
            if occupants < 1 or occupants > room.capacity:
                print(f"[Error] occupants must be between 1 and {room.capacity} for this room.")
                continue
            break
        room_requests.append((number, occupants))
        if input("Add another room? (y/n): ").strip().lower() != "y":
            return room_requests

def new_reservation(hotel):
    print("\n NEW RESERVATION ")
    while True:
        guest_id = input("Enter guest ID number (CIN or passport): ").strip()
        if guest_id == "":
            print("[Error] ID number cannot be empty.")
            continue
        break
    if guest_id in hotel.guests:
        print("Returning guest:", hotel.guests[guest_id].name)
    else:
        while True:
            name = input("Guest full name: ").strip()
            if name == "":
                print("[Error] name cannot be empty.")
                continue
            break
        phone = ask_phone("Guest phone number: ")
        email = input("Guest email (optional): ")
        hotel.register_guest(guest_id, name, phone, email)
    arrival = ask_future_date("Arrival date (example: 2026-12-20): ")
    departure = ask_end_date("Departure date: ", arrival)
    room_requests = ask_rooms(hotel, arrival, departure)
    if room_requests is None:
        print("Reservation cancelled.")
        return
    while True:
        discount = ask_float("Discount % (0 for none, max 30): ")
        if discount < 0 or discount > 30:
            print("[Error] the discount must be between 0 and 30.")
            continue
        break
    try:
        res = hotel.book(guest_id, arrival, departure, room_requests, discount)
    except ValueError as e:
        print("[Error]", e)
        return
    print(f"Success! Reservation {len(hotel.reservations)} created. Total: {res.total_price()} DT")

def view_reservations(hotel):
    print("\n RESERVATIONS ")
    if len(hotel.reservations) == 0:
        print("No reservations recorded yet")
        return
    for i, res in enumerate(hotel.reservations):
        rooms = ", ".join(str(s.room.number) for s in res.stays)
        name = hotel.guests[res.guest_id].name
        print(f"{i + 1}. {name} | Room(s) {rooms} | {res.arrival} -> {res.departure} | {res.status} | Balance: {res.balance()} DT")

def ask_date_or_keep(text):
    while True:
        value = input(text).strip()
        if value == "":
            return None
        try:
            return date.fromisoformat(value)
        except ValueError:
            print("enter a valid date (example: 2026-12-20) or press Enter to keep")

def modify_menu(hotel):
    res = ask_reservation(hotel)
    if res is None:
        return
    number = hotel.reservations.index(res) + 1
    while True:
        print("\n1. Change dates")
        print("2. Change a room")
        print("3. Update guest phone / email")
        print("0. Done")
        choice = ask_int("What do you want to modify? ")
        if choice == 0:
            return
        elif choice == 1:
            print(f"Current dates: {res.arrival} -> {res.departure} (Enter on both to go back)")
            while True:
                arrival = ask_date_or_keep("New arrival date: ")
                departure = ask_date_or_keep("New departure date: ")
                if arrival is None and departure is None:
                    break
                try:
                    hotel.modify(number, arrival, departure)
                    print("Dates modified. New total:", res.total_price(), "DT")
                    break
                except ValueError as e:
                    print("[Error]", e)
        elif choice == 2:
            owned = [s.room.number for s in res.stays]
            while True:
                old_room = ask_int("Room to replace (0 to go back): ")
                if old_room == 0:
                    break
                if old_room not in owned:
                    print(f"[Error] room {old_room} is not in this reservation. Rooms: {owned}")
                    continue
                while True:
                    new_room = ask_int("New room (0 to go back): ")
                    if new_room == 0:
                        break
                    try:
                        hotel.change_room(number, old_room, new_room)
                        print("Room changed. New total:", res.total_price(), "DT")
                        break
                    except ValueError as e:
                        print("[Error]", e)
                        continue
                break
        elif choice == 3:
            phone = ask_phone("New phone (Enter to keep): ", required=False)
            email = input("New email (Enter to keep): ").strip()
            if phone == "" and email == "":
                print("Nothing to update.")
                continue
            try:
                hotel.update_guest(res.guest_id, phone or None, email or None)
                print("Guest contact updated.")
            except ValueError as e:
                print("[Error]", e)
        else:
            print("Choose 0, 1, 2 or 3.")

def check_in_menu(hotel):
    res = ask_reservation(hotel)
    if res is not None:
        hotel.check_in(res.reservation_id)
        print("Check-in done")

def check_out_menu(hotel):
    res = ask_reservation(hotel)
    if res is not None:
        owed = hotel.check_out(res.reservation_id)
        if owed > 0:
            print(f"WARNING: the guest still owes {owed} DT.")
        print("Check-out done")

def cancel_menu(hotel):
    res = ask_reservation(hotel)
    if res is not None:
        fee, refund = hotel.cancel(res.reservation_id)
        print("Reservation cancelled. Cancellation fee:", fee, "DT")
        if refund > 0:
            print("Refund to the guest:", refund, "DT")

def add_service_menu(hotel):
    res = ask_reservation(hotel)
    if res is None:
        return
    if res.status in ("cancelled", "checked_out"):
        print("[Error] services can only be added to an active reservation.")
        return
    print("Services:")
    for k, (name, price) in enumerate(SERVICES):
        print(f"{k + 1}. {name} - {price} DT")
    while True:
        choice = ask_int("Service number: ")
        if choice < 1 or choice > len(SERVICES):
            print("[Error] this service does not exist.")
            continue
        break
    while True:
        quantity = ask_int("Quantity: ")
        if quantity < 1:
            print("[Error] quantity must be at least 1.")
            continue
        break
    name, price = SERVICES[choice - 1]
    try:
        hotel.add_service(res.reservation_id, name, price, quantity)
    except ValueError as e:
        print("[Error]", e)
        return
    print(f"{quantity} x {name} added. Services total: {res.service_total()} DT")

def add_payment_menu(hotel):
    res = ask_reservation(hotel)
    if res is None:
        return
    print("1. Deposit   2. Payment   3. Refund")
    while True:
        choice = ask_int("Type (1-3): ")
        if choice < 1 or choice > 3:
            print("[Error] choose 1, 2 or 3.")
            continue
        break
    kind = ["deposit", "payment", "refund"][choice - 1]
    while True:
        amount = ask_float("Amount (DT, 0 to cancel): ")
        if amount == 0:
            print("Payment cancelled.")
            return
        try:
            hotel.add_payment(res.reservation_id, kind, amount)
            break
        except ValueError as e:
            print("[Error]", e)
    print("Payment recorded, Remaining balance:", res.balance(), "DT")

def show_invoice(hotel):
    res = ask_reservation(hotel)
    if res is None:
        return
    number = hotel.reservations.index(res) + 1
    print(f"\n INVOICE: reservation {number} ({res.status}) ---")
    print("Guest:", hotel.guests[res.guest_id].name, "| ID:", res.guest_id)
    print(f"Dates: {res.arrival} -> {res.departure} ({res.nights()} nights)")
    for s in res.stays:
        print(f"  Room {s.room.number}: {res.nights()} x {s.price_per_night} DT ({s.occupants} occupants)")
    if res.discount > 0:
        print(f"  Discount: {res.discount}%")
    print("Accommodation:", res.total_price(), "DT")
    for sv in res.services:
        print(f"  {sv.usage_date} {sv.name}: {sv.quantity} x {sv.unit_price} = {sv.total()} DT")
    print("Services:", res.service_total(), "DT")
    if res.status == "cancelled":
        print("Cancellation fee:", res.cancellation_fee, "DT")
    print("TOTAL:", res.invoice_total(), "DT")
    for p in res.payments:
        print(f"  {p.pay_date} {p.kind}: {p.amount} DT")
    print("Paid:", res.paid(), "DT")
    print("BALANCE TO PAY:", res.balance(), "DT")


def show_statistics(hotel):
    stats = Statistics(hotel)
    start = ask_date("Period start (example: 2026-12-20): ")
    end = ask_end_date("Period end: ", start, allow_same=True)
    accommodation, services = stats.revenue(start, end)
    cancelled, fees = stats.cancellations(start, end)
    categories = stats.by_category(start, end)
    print("HOTEL STATISTICS")
    print("Total rooms:", len(hotel.rooms))
    print("Reservations in the period:", stats.reservations(start, end))
    print(f"Occupancy rate: {stats.occupancy(start, end):.2f}%")
    print("Accommodation revenue:", accommodation, "DT")
    print("Services revenue:", services, "DT")
    print("Cancelled reservations:", cancelled, "| Cancellation fees:", fees, "DT")
    print("By category: Standard:", categories["standard"], "| Deluxe:", categories["deluxe"], "| Suite:", categories["suite"])
    print("Free rooms for the whole period:", [r.number for r in hotel.free_rooms(start, end + timedelta(days=1))])
    print("Guests with an unpaid balance:")
    unpaid = stats.unpaid_guests()
    if len(unpaid) == 0:
        print("   nobody")
    for name, number, amount in unpaid:
        print(f"   {name} | reservation {number} | {amount} DT")


def delete_room_menu(hotel):
    number = ask_int("Room number to delete: ")
    hotel.delete_room(number)
    print(f"Room {number} deleted.")


def delete_guest_menu(hotel):
    guest_id = input("Guest ID to delete: ").strip()
    hotel.delete_guest(guest_id)
    print(f"Guest {guest_id} deleted.")
