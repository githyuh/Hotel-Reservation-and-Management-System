from datetime import date, timedelta

from flask import Flask, abort, redirect, render_template, request, url_for

from hotel import Hotel
from repositories import SqliteHotelRepository
from modules.reservations import SERVICES
from modules.statistics import Statistics
from repositories import SQLiteHotelRepository


def create_app(hotel=None, database_path=None):
    app = Flask(__name__)
<<<<<<< HEAD
    app.extensions["hotel"] = hotel if hotel is not None else Hotel(SQLiteHotelRepository(database_path))
=======
    app.extensions["hotel"] = hotel if hotel is not None else Hotel(SqliteHotelRepository())
>>>>>>> 11b0895940f83731545119b254c004afd9e3652c

    def get_hotel():
        return app.extensions["hotel"]

<<<<<<< HEAD
    @app.context_processor
    def inject_storage_status():
        repository = get_hotel().repository
        if isinstance(repository, SQLiteHotelRepository):
            storage_label = f"SQLite · {repository.db_path.name}"
        else:
            storage_label = "In-memory · temporary"
        return {"storage_label": storage_label, "current_date": date.today().isoformat()}
=======
    @app.after_request
    def save_changes(response):
        repository = get_hotel().repository
        if request.method == "POST" and hasattr(repository, "save"):
            repository.save()
        return response
>>>>>>> 11b0895940f83731545119b254c004afd9e3652c

    def message_context():
        return {
            "notice": request.args.get("notice"),
            "error": request.args.get("error"),
        }

    def redirect_with_message(endpoint, message=None, error=None, **values):
        if message is not None:
            values["notice"] = message
        if error is not None:
            values["error"] = error
        return redirect(url_for(endpoint, **values), code=303)

    @app.get("/")
    def dashboard():
        hotel = get_hotel()
        today = date.today()
        reservations = sorted(
            [
                item for item in hotel.reservations
                if item.status in ("confirmed", "checked_in") and item.departure > today
            ],
            key=lambda item: (item.arrival, item.reservation_id),
        )[:6]
        arrivals_today = sum(
            item.status == "confirmed" and item.arrival == today
            for item in hotel.reservations
        )
        in_house = sum(item.status == "checked_in" for item in hotel.reservations)
        rooms_available = len(hotel.free_rooms(today, today + timedelta(days=1)))
        return render_template(
            "dashboard.html",
            hotel=hotel,
            recent_reservations=reservations,
            today=today,
            arrivals_today=arrivals_today,
            in_house=in_house,
            rooms_available=rooms_available,
            **message_context(),
        )

    @app.route("/rooms", methods=["GET", "POST"])
    def rooms():
        hotel = get_hotel()
        if request.method == "POST":
            try:
                hotel.add_room(
                    int(request.form["number"]),
                    request.form["category"],
                    int(request.form["capacity"]),
                    float(request.form["price"]),
                )
            except (KeyError, TypeError, ValueError) as error:
                states = {room.number: hotel.room_state(room, date.today()) for room in hotel.rooms}
                return render_template(
                    "rooms.html", hotel=hotel, states=states, error=str(error), form=request.form
                ), 400
            return redirect_with_message("rooms", "Room added.")

        states = {room.number: hotel.room_state(room, date.today()) for room in hotel.rooms}
        return render_template("rooms.html", hotel=hotel, states=states, form={}, **message_context())

    @app.post("/rooms/<int:room_number>/update")
    def update_room(room_number):
        hotel = get_hotel()
        try:
            in_service_value = request.form.get("in_service", "")
            hotel.update_room(
                room_number,
                category=request.form.get("category") or None,
                capacity=int(request.form["capacity"]) if request.form.get("capacity") else None,
                price=float(request.form["price"]) if request.form.get("price") else None,
                in_service=None if not in_service_value else in_service_value == "true",
            )
        except (KeyError, TypeError, ValueError) as error:
            return redirect_with_message("rooms", error=str(error))
        return redirect_with_message("rooms", "Room updated.")

    @app.get("/availability")
    def availability():
        hotel = get_hotel()
        rooms = []
        error = request.args.get("error")
        arrival_value = request.args.get("arrival", "")
        departure_value = request.args.get("departure", "")
        if arrival_value and departure_value:
            try:
                arrival = date.fromisoformat(arrival_value)
                departure = date.fromisoformat(departure_value)
                if departure <= arrival:
                    raise ValueError("Departure must be after arrival.")
                rooms = hotel.free_rooms(arrival, departure)
            except ValueError as exception:
                error = str(exception)
        return render_template(
            "availability.html",
            hotel=hotel,
            rooms=rooms,
            arrival=arrival_value,
            departure=departure_value,
            error=error,
            notice=request.args.get("notice"),
        )

    @app.route("/reservations", methods=["GET", "POST"])
    def reservations():
        hotel = get_hotel()
        if request.method == "POST":
            try:
                guest_id = request.form["guest_id"].strip()
                if not guest_id:
                    raise ValueError("Guest ID cannot be empty.")
                if guest_id not in hotel.guests:
                    hotel.register_guest(
                        guest_id,
                        request.form["guest_name"],
                        request.form["phone"],
                        request.form.get("email", ""),
                    )
                room_numbers = request.form.getlist("room_number")
                occupants = request.form.getlist("occupants")
                if len(room_numbers) != len(occupants) or not room_numbers:
                    raise ValueError("Add at least one room and occupant count.")
                room_requests = [
                    (int(number), int(count))
                    for number, count in zip(room_numbers, occupants)
                ]
                reservation = hotel.book(
                    guest_id,
                    date.fromisoformat(request.form["arrival"]),
                    date.fromisoformat(request.form["departure"]),
                    room_requests,
                    float(request.form.get("discount", 0)),
                )
            except (KeyError, TypeError, ValueError) as error:
                return render_template(
                    "reservations.html",
                    hotel=hotel,
                    form=request.form,
                    error=str(error),
                ), 400
            return redirect(url_for("reservation_detail", reservation_id=reservation.reservation_id), code=303)

        return render_template(
            "reservations.html",
            hotel=hotel,
            form={},
            **message_context(),
        )

    @app.route("/reservations/<reservation_id>", methods=["GET", "POST"])
    def reservation_detail(reservation_id):
        hotel = get_hotel()
        try:
            reservation = hotel.get_reservation(reservation_id)
        except ValueError:
            abort(404)

        if request.method == "POST":
            action = request.form.get("action")
            try:
                if action == "check_in":
                    hotel.check_in(reservation_id)
                    notice = "Guest checked in."
                elif action == "check_out":
                    balance = hotel.check_out(reservation_id)
                    notice = f"Guest checked out. Remaining balance: {balance:.2f} DT."
                elif action == "cancel":
                    fee, refund = hotel.cancel(reservation_id)
                    notice = f"Reservation cancelled. Fee: {fee:.2f} DT; refund: {refund:.2f} DT."
                elif action == "modify_dates":
                    arrival = request.form.get("arrival", "").strip()
                    departure = request.form.get("departure", "").strip()
                    hotel.modify(
                        reservation_id,
                        date.fromisoformat(arrival) if arrival else None,
                        date.fromisoformat(departure) if departure else None,
                    )
                    notice = "Reservation dates updated."
                elif action == "change_room":
                    occupants_value = request.form.get("occupants", "").strip()
                    hotel.change_room(
                        reservation_id,
                        int(request.form["old_room"]),
                        int(request.form["new_room"]),
                        int(occupants_value) if occupants_value else None,
                    )
                    notice = "Reservation room updated."
                elif action == "add_service":
                    service_index = int(request.form["service_index"])
                    name, price = SERVICES[service_index]
                    hotel.add_service(reservation_id, name, price, int(request.form["quantity"]))
                    notice = f"{name} added to the invoice."
                elif action == "add_payment":
                    hotel.add_payment(reservation_id, request.form["kind"], float(request.form["amount"]))
                    notice = "Payment recorded."
                else:
                    raise ValueError("Choose a valid reservation action.")
            except (IndexError, KeyError, TypeError, ValueError) as error:
                return render_template(
                    "reservation_detail.html",
                    hotel=hotel,
                    reservation=reservation,
                    services=SERVICES,
                    error=str(error),
                ), 400
            return redirect_with_message(
                "reservation_detail",
                notice,
                reservation_id=reservation.reservation_id,
            )

        return render_template(
            "reservation_detail.html",
            hotel=hotel,
            reservation=reservation,
            services=SERVICES,
            **message_context(),
        )

    @app.route("/guests", methods=["GET"])
    def guests():
        hotel = get_hotel()
        query = request.args.get("q", "").strip()
        records = hotel.search_guests(query) if query else list(hotel.guests.values())
        return render_template(
            "guests.html", hotel=hotel, guests=records, query=query, **message_context()
        )

    @app.route("/guests/<guest_id>", methods=["GET", "POST"])
    def guest_detail(guest_id):
        hotel = get_hotel()
        try:
            guest = hotel.get_guest(guest_id)
        except ValueError:
            abort(404)
        if request.method == "POST":
            try:
                hotel.update_guest(
                    guest_id,
                    request.form.get("phone") or None,
                    request.form.get("email") or None,
                )
            except ValueError as error:
                return render_template("guest_detail.html", guest=guest, history=hotel.guest_reservations(guest_id), error=str(error)), 400
            return redirect_with_message("guest_detail", "Guest contact updated.", guest_id=guest_id)
        return render_template(
            "guest_detail.html",
            guest=guest,
            history=hotel.guest_reservations(guest_id),
            **message_context(),
        )

    @app.route("/maintenance", methods=["GET", "POST"])
    def maintenance():
        hotel = get_hotel()
        if request.method == "POST":
            try:
                room = hotel.get_room(int(request.form["room_number"]))
                hotel.add_maintenance(
                    room,
                    date.fromisoformat(request.form["start"]),
                    date.fromisoformat(request.form["end"]),
                    request.form.get("description", "").strip(),
                )
            except (KeyError, TypeError, ValueError) as error:
                return render_template("maintenance.html", hotel=hotel, error=str(error)), 400
            return redirect_with_message("maintenance", "Maintenance period added.")
        return render_template("maintenance.html", hotel=hotel, **message_context())

    @app.get("/statistics")
    def statistics():
        hotel = get_hotel()
        today = date.today()
        start_value = request.args.get("start", today.replace(day=1).isoformat())
        end_value = request.args.get("end", today.isoformat())
        report = None
        error = request.args.get("error")
        try:
            start = date.fromisoformat(start_value)
            end = date.fromisoformat(end_value)
            stats = Statistics(hotel)
            accommodation, services = stats.revenue(start, end)
            cancellations, fees = stats.cancellations(start, end)
            report = {
                "reservations": stats.reservations(start, end),
                "occupancy": stats.occupancy(start, end),
                "accommodation": accommodation,
                "services": services,
                "cancellations": cancellations,
                "fees": fees,
                "categories": stats.by_category(start, end),
                "free_rooms": hotel.free_rooms(start, end + timedelta(days=1)),
                "unpaid_guests": stats.unpaid_guests(),
            }
        except ValueError as exception:
            error = str(exception)
        return render_template(
            "statistics.html",
            hotel=hotel,
            report=report,
            start=start_value,
            end=end_value,
            error=error,
        )

    return app