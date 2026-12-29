# Hotel Reservation and Management System

A hotel operations application built in Python. It currently provides two user interfaces:

- a console interface launched through `main.py`;
- a server-rendered Flask and Jinja web interface launched through `web.py`.

Both interfaces operate on the same `Hotel` coordinator and repository abstraction in `repositories.py`. By default, the console and web app use a shared SQLite database (`hotel.db` in the project root). Data is saved as operations are performed and remains available after either process restarts. Tests can inject the in-memory repository instead.

## Quick Start

Requirements:

- Python 3.10 or newer;
- Flask 3.x, declared in `requirements.txt`;
- SQLite, included in Python's standard library (`sqlite3`).

From the project root:

```powershell
python -m pip install -r requirements.txt
```

Start the console application:

```powershell
python main.py
```

On a new database, the console inserts four demo rooms: 101, 202, 303, and 404. Demo rooms are inserted only when the database has no rooms, so running the console again does not duplicate them. The console and web app use the same database file.

Start the web application:

```powershell
python -m flask --app web:create_app run --debug
```

Open `http://127.0.0.1:5000`. The web application starts with no rooms or guests. Add rooms through `/rooms` before creating reservations.
The default database file is `hotel.db` in the project root. Set `HOTEL_DATABASE_PATH` before starting either interface to use another file. For example:

```powershell
$env:HOTEL_DATABASE_PATH = "data\hotel.sqlite3"
python -m flask --app web:create_app run --debug
```

Run all tests:

```powershell
python -m unittest discover -s tests -v
```

## Project Layout

```text
Hotel-Reservation-and-Management-System/
|
|-- main.py                 Console entrypoint and demo-hotel factory
|-- console.py              Console prompts and menu workflows
|-- hotel.py                Main hotel coordinator and use-case methods
|-- repositories.py         Repository protocol, in-memory and SQLite implementations
|-- web.py                  Flask application factory and web routes
|-- requirements.txt        Python dependencies
|-- README.md               Project documentation
|-- .gitignore              Local Python and environment exclusions
|
|-- modules/
|   |-- guests.py           Guest domain class
|   |-- rooms.py            Room and maintenance domain classes
|   |-- reservations.py     Reservation, stay, service, payment, and service list
|   `-- statistics.py       Reporting calculations
|
|-- templates/              Jinja HTML templates
|   |-- base.html           Shared navigation, page shell, and messages
|   |-- dashboard.html      Web overview and recent reservations
|   |-- rooms.html          Room catalog and room creation/update
|   |-- availability.html   Date-based room availability search
|   |-- reservations.html   Reservation register and booking form
|   |-- reservation_detail.html  Reservation, invoice, and lifecycle actions
|   |-- guests.html         Guest search and guest register
|   |-- guest_detail.html  Guest contact update and reservation history
|   |-- maintenance.html    Maintenance scheduling and register
|   `-- statistics.html     Period reporting dashboard
|
|-- static/
|   `-- styles.css          Shared responsive web styling
|
`-- tests/
    |-- test_hotel.py       Domain and repository characterization tests
    `-- test_web.py         Flask test-client and route tests
```

## Execution Entry Points

### Console Execution

1. `main.py` is executed.
2. `create_demo_hotel()` creates a `Hotel` with a `SQLiteHotelRepository` unless a repository is injected.
3. Four demo rooms are inserted only if the database currently has no rooms.
4. `main()` prints the 16 menu choices and waits for numeric input.
5. A console function in `console.py` handles the selected workflow.
6. The console function calls `Hotel` methods, which apply domain rules and persist successful changes through the repository.
7. Changes are written to `hotel.db` and remain after the console exits.

`main.py` only runs `main()` when the file is executed directly. Importing `main` does not start the interactive menu.

### Web Execution

1. Flask discovers `create_app()` in `web.py` through `web:create_app`.
2. `create_app(hotel=None, database_path=None)` creates a Flask application.
3. If no `Hotel` is supplied, it creates a `Hotel` with `SQLiteHotelRepository` using `HOTEL_DATABASE_PATH` or `hotel.db`.
4. The hotel is stored in `app.extensions["hotel"]` for all routes.
5. A browser request reaches one of the routes in `web.py`.
6. The route validates/parses HTTP form or query-string values.
7. The route calls `Hotel` and reservation/domain methods.
8. On success, the route redirects with a short message or renders a Jinja template.
9. On validation failure, the route re-renders the form or returns HTTP 400.
10. Unknown reservation or guest IDs return HTTP 404. Changes persist across server restarts.

The web application does not seed demo rooms. Supplying a `Hotel` instance to `create_app(hotel)` is how tests or future application setup can inject a repository and data set.

## Core Architecture

```text
Flask route or console menu
            |
            v
       Hotel methods
            |
            v
Domain objects and validation
Room / Guest / Reservation / Service / Payment
            |
            v
      Repository contract
            |
            v
    SQLiteHotelRepository (app) / InMemoryHotelRepository (tests)
```

The intended responsibility split is:

- domain modules contain hotel rules and state transitions;
- `Hotel` coordinates domain objects and availability/identity operations;
- repositories read and store domain objects;
- `console.py` collects terminal input and prints terminal output;
- `web.py` parses HTTP requests and renders or redirects responses;
- Jinja templates render HTML; `styles.css` controls presentation.

`Hotel` is still a combined coordinator rather than a complete layered application. This README documents the existing implementation so future refactoring, authentication, and production database operations can be staged safely.

## `main.py`

Location: project root, `main.py`.

### `create_demo_hotel()`

Creates a new `Hotel` and adds these demo rooms:

| Room | Category | Capacity | Nightly price |
|---:|---|---:|---:|
| 101 | standard | 2 | 100 DT |
| 202 | standard | 2 | 120 DT |
| 303 | deluxe | 3 | 180 DT |
| 404 | suite | 4 | 250 DT |

This factory is explicitly console/demo setup. It is not called when importing `main.py` or by the Flask application.

### `main()`

Creates the demo hotel and starts the console loop. It prints the menu, converts numeric choices, dispatches them to `console.py`, and catches `ValueError` messages from hotel/domain operations. Entering `0` sets the loop to stop.

## `console.py`

Location: project root, `console.py`.

This module contains terminal input/output and retry loops. It is presentation code: it asks for values, validates local input formatting, calls `Hotel`, and prints results or errors.

### Input helpers

- `ask_date(text)` repeatedly requests an ISO date such as `2026-12-20` and returns a `date`.
- `ask_int(text)` repeatedly requests an integer.
- `ask_float(text)` repeatedly requests a floating-point number.
- `ask_future_date(text)` combines date parsing with a rule that the date cannot be in the past.
- `ask_end_date(text, start, allow_same=False)` parses an end date and enforces `end >= start`; it requires a strictly later date unless `allow_same` is true.
- `ask_phone(text, required=True)` removes `+` and spaces for validation, requires digits when present, and allows an empty optional phone when `required=False`.
- `ask_reservation(hotel)` lists numbered reservation selection in the console and returns the selected reservation or `None` when cancelled.
- `ask_date_or_keep(text)` returns `None` for blank input or parses an ISO date.
- `ask_rooms(hotel, arrival, departure)` collects one or more room numbers and occupant counts, rejects duplicates and unavailable rooms, and may cancel by selecting room `0`.

### Display and room workflows

- `view_catalog(hotel)` prints each room number, category, capacity, nightly price, and state for today.
- `add_room_menu(hotel)` asks for a unique room number, category, positive capacity, and positive price, then calls `Hotel.add_room()`.
- `free_rooms_menu(hotel)` asks for a date range and prints rooms considered free for that whole range.
- `add_maintenance_menu(hotel)` asks for a room and date range, verifies availability, schedules maintenance, and prints the result.

### Guest and reservation workflows

- `view_guest_records(hotel)` prints guest contact data and each guest's associated reservation summaries.
- `new_reservation(hotel)` gets or creates a guest, parses stay dates and room requests, validates a discount from `0` to `30`, calls `Hotel.book()`, and prints the total.
- `view_reservations(hotel)` lists every reservation with list-position number, guest name, rooms, dates, status, and balance.
- `modify_menu(hotel)` lets the user change confirmed reservation dates, change a room, or update guest contact details.

### Lifecycle, billing, and reporting workflows

- `check_in_menu(hotel)` selects a reservation and calls `Reservation.check_in()`.
- `check_out_menu(hotel)` calls `Reservation.check_out()` and warns if the final balance is positive.
- `cancel_menu(hotel)` calls `Reservation.cancel()` and prints cancellation fee and refund amounts.
- `add_service_menu(hotel)` lists `SERVICES`, gets a quantity, and calls `Reservation.add_service()`.
- `add_payment_menu(hotel)` selects deposit, payment, or refund and calls `Reservation.add_payment()`.
- `show_invoice(hotel)` prints guest data, stay dates and rooms, accommodation, discount, services, cancellation fee, payments, paid amount, and balance.
- `show_statistics(hotel)` collects a reporting period and prints reservations, occupancy, revenue, cancellations, category counts, free rooms, and unpaid balances.

## `repositories.py`

Location: project root, `repositories.py`.

### `HotelRepository`

This `Protocol` declares the storage contract used by `Hotel`:

- `list_rooms()` returns the room collection.
- `get_room(number)` finds a room or raises `ValueError`.
- `add_room(room)` stores a `Room`.
- `save_room(room)` persists changed room properties.
- `list_guests()` returns guest records.
- `get_guest(guest_id)` finds a guest or raises `ValueError`.
- `add_guest(guest)` stores a `Guest`.
- `save_guest(guest)` persists changed guest contact data.
- `list_reservations()` returns all reservations.
- `get_reservation(identifier)` resolves a stable UUID string or console list position.
- `add_reservation(reservation)` stores a `Reservation`.
- `save_reservation(reservation)` persists reservation fields and its room stays, services, and payments.
- `list_maintenance()` returns maintenance records.
- `add_maintenance(maintenance)` stores a `Maintenance` record.

A different database adapter can implement this contract without changing domain objects or Flask routes.

### `InMemoryHotelRepository`

The lightweight repository used by unit and Flask route tests. It uses:

- `_rooms`: a Python list;
- `_guests`: a dictionary keyed by guest ID;
- `_reservations`: a Python list;
- `_maintenance`: a Python list.

`get_reservation()` accepts a reservation UUID string or positive integer. UUID lookup supports web URLs. Integer lookup supports the existing console's positional behavior. Negative positions and unknown IDs raise `ValueError`.

All collections are process-local and lost when the application stops. `Hotel()` uses this repository by default so domain tests do not create files.

### `SQLiteHotelRepository`

The persistent repository used by the console and by `create_app()` when no `Hotel` is injected. It uses Python's built-in `sqlite3` module, creates the schema on startup, and keeps a domain-object graph in memory while writing every supported mutation to the database.

The database path is selected in this order:

1. `db_path` passed to `SQLiteHotelRepository` or `create_app(database_path=...)`;
2. the `HOTEL_DATABASE_PATH` environment variable;
3. `hotel.db` in the current working directory.

The schema has `rooms`, `guests`, `reservations`, `reservation_stays`, `services`, `payments`, and `maintenance` tables. Foreign keys connect reservation stays to rooms and reservations to guests. Dates use ISO text; monetary values use SQLite `REAL` columns. Reservation IDs and maintenance IDs are stable UUIDs. Room nightly price on a stay is stored as a snapshot so changing the room's current rate does not rewrite an existing invoice.

The repository rebuilds connected Python objects at startup. `save_reservation()` updates the reservation and replaces its stay/service/payment rows within one SQLite transaction. `save_room()` and `save_guest()` persist field updates. SQLite schema creation is automatic; versioned schema migrations are not implemented yet.

## `hotel.py`

Location: project root, `hotel.py`.

### `Hotel`

`Hotel` is the main coordinator. It injects a repository or creates `InMemoryHotelRepository` by default. The executable console and web entrypoints explicitly inject `SQLiteHotelRepository`.

Properties expose repository collections:

- `rooms` returns all rooms.
- `guests` returns the guest dictionary.
- `reservations` returns all reservations.
- `maintenance` returns all maintenance periods.

### Room methods

- `get_room(number)` resolves a room through the repository.
- `add_room(number, category, capacity, price)` constructs and validates a `Room`, then asks the repository to store it.
- `update_room(...)` finds a room and delegates partial updates to `Room.update()`.
- `is_room_free(room, arrival, departure, ignore=None)` rejects out-of-service rooms, overlapping confirmed or checked-in stays, and overlapping maintenance periods. `ignore` excludes the reservation currently being modified.
- `room_state(room, day)` checks maintenance first, then confirmed/checked-in reservations. It returns `maintenance`, `occupied`, `booked`, or `available`.
- `free_rooms(arrival, departure)` filters the catalog through `is_room_free()`.
- `add_maintenance(room, start, end, desc="")` validates that the room exists and is free, then stores a `Maintenance` object.

Date overlap is half-open: a stay ending on a date does not conflict with another stay starting on that date.

### Guest methods

- `register_guest(guest_id, name, phone, email="")` strips the ID and returns an existing guest before creating a duplicate. Otherwise it creates and stores a `Guest`.
- `get_guest(guest_id)` resolves a guest through the repository.
- `update_guest(...)` updates only supplied contact fields.
- `search_guests(text)` performs case-insensitive matching over guest names and guest IDs.
- `guest_reservations(guest_id)` filters the reservation collection for a guest.

### Reservation methods

- `book(...)` verifies that the guest exists, that arrival is not in the past, that duplicate rooms were not requested, and that every room is free and has valid occupants. It creates `RoomStay` objects and one `Reservation`, then stores the reservation.
- `get_reservation(number)` resolves a reservation through the repository as a UUID or console position.
- `modify(number, arrival=None, departure=None)` allows date changes only while confirmed, rejects unchanged or past-arrival dates, validates departure, and checks every stay for availability.
- `change_room(...)` replaces one room in a confirmed reservation. It verifies that the old room belongs to the stay, the replacement is different and not already in use, and the replacement room is available.
- `check_in(identifier)` executes the domain transition, saves the reservation, and returns it.
- `check_out(identifier)` executes checkout, persists the status/timestamp, and returns the outstanding balance.
- `cancel(identifier)` executes cancellation/refund rules, persists the updated reservation and payment list, and returns fee/refund values.
- `add_service(identifier, ...)` and `add_payment(identifier, ...)` delegate validation to the reservation and persist the result.

## `modules/guests.py`

Location: `modules/guests.py`.

### `Guest`

Stores:

- `guest_id`: stripped identifier such as a CIN or passport number;
- `name`: stripped display name;
- `phone`: validated phone text;
- `email`: stripped optional email text.

`__init__(guest_id, name, phone, email="")` rejects empty IDs/names and delegates phone/email validation to `update_contact()`.

`update_contact(phone=None, email=None)` updates supplied fields only. Phone validation removes spaces and `+` only for the digits check, but preserves the original input in `self.phone`.

## `modules/rooms.py`

Location: `modules/rooms.py`.

### `Room`

Allowed categories are `standard`, `deluxe`, and `suite`.

Properties are room number, category, capacity, nightly price, and `in_service` status.

`__init__(...)` rejects unknown categories, capacity below `1`, and a non-positive price.

`update(category=None, capacity=None, price=None, in_service=None)` updates only supplied fields and validates each changed value.

### `Maintenance`

Properties are stable `maintenance_id`, referenced room, start date, end date, and description.

`__init__(...)` requires `end > start`.

`overlaps(arrival, departure)` uses the same half-open range logic as reservations.

## `modules/reservations.py`

Location: `modules/reservations.py`.

`SERVICES` contains the four built-in web/console extras: Breakfast, Laundry, Parking, and Airport transfer.

### `RoomStay`

Links a reservation to a room and stores occupant count and the room's nightly-price snapshot. It rejects occupant counts outside `1` through the room capacity when a new stay is created. `restore()` rebuilds the saved snapshot without revalidating it against a room's later capacity changes.

### `Service`

Stores name, unit price, quantity, and usage date. `total()` returns `unit_price * quantity`. Construction rejects non-positive prices and quantities below `1`.

### `Payment`

Allowed kinds are `deposit`, `payment`, and `refund`. It stores amount and payment date.

### `Reservation`

Stores a stable UUID, guest ID, arrival/departure dates, room stays, discount, status, cancellation fee, check-in/out timestamps, services, and payments.

Construction enforces a positive stay range, at least one room, and a discount from `0` through `30`.

Methods:

- `nights()` calculates `(departure - arrival).days`.
- `total_price()` sums room nightly prices, multiplies by nights, and applies the discount.
- `service_total()` sums all service totals.
- `invoice_total()` returns the cancellation fee for cancelled reservations or accommodation plus services otherwise.
- `paid()` adds deposits/payments and subtracts refunds.
- `balance()` calculates invoice total minus paid amount.
- `check_in()` allows only confirmed reservations arriving on or after today, then sets status `checked_in` and timestamp.
- `check_out()` allows only checked-in reservations, sets status `checked_out` and timestamp, then returns the balance.
- `cancel()` allows only confirmed reservations. It charges `20%` of accommodation if fewer than two days remain, creates a refund payment for paid money above the fee, and sets cancellation status.
- `add_service()` rejects cancelled and checked-out reservations, then appends a validated `Service`.
- `add_payment()` validates kind, amount, refund limits, and payment limits against the remaining balance before appending `Payment`.

## `modules/statistics.py`

Location: `modules/statistics.py`.

### `Statistics`

Stores a reference to `Hotel` and reads the hotel's live collections.

- `_check(start, end)` rejects a period whose end precedes its start.
- `reservations(start, end)` counts reservations whose arrival falls inside the inclusive period.
- `occupancy(start, end)` calculates occupied room-nights divided by total room capacity times period days. Cancelled stays are excluded.
- `revenue(start, end)` returns accommodation revenue and service revenue for non-cancelled reservations arriving in the period.
- `cancellations(start, end)` returns cancelled reservation count and accumulated cancellation fees.
- `by_category(start, end)` counts room stays in standard, deluxe, and suite categories for non-cancelled reservations arriving in the period.
- `unpaid_guests()` finds checked-out or cancelled reservations with a positive balance and returns `(guest name, reservation position, balance)` tuples.

## `web.py`

Location: project root, `web.py`.

### `create_app(hotel=None, database_path=None)`

Creates the Flask app, chooses or creates a hotel, registers routes, and returns the app. By default it injects `SQLiteHotelRepository(database_path)` into `Hotel`. Supplying `hotel` keeps tests independent of the database. Nested helpers `get_hotel()`, `message_context()`, and `redirect_with_message()` centralize access and redirect messages. A context processor provides the storage-status label shown in the navigation.

### Web routes

| Route | Methods | What it does |
|---|---|---|
| `/` | GET | Renders daily arrivals, checked-in guests, rooms available today, and the next six active stays. |
| `/rooms` | GET, POST | Lists/creates rooms. POST validates form values and calls `Hotel.add_room()`. |
| `/rooms/<room_number>/update` | POST | Updates category, capacity, price, and/or service status. |
| `/availability` | GET | Parses arrival/departure query values and calls `Hotel.free_rooms()`. |
| `/reservations` | GET, POST | Lists or creates a reservation. POST creates/registers a guest, builds room requests, and calls `Hotel.book()`. |
| `/reservations/<reservation_id>` | GET, POST | Resolves the UUID, renders details/invoice, or executes check-in, check-out, cancellation, date/room changes, services, or payments. |
| `/guests` | GET | Lists guests or searches names and IDs with `Hotel.search_guests()`. |
| `/guests/<guest_id>` | GET, POST | Displays guest history and updates phone/email contact fields. |
| `/maintenance` | GET, POST | Lists maintenance or schedules it with `Hotel.add_maintenance()`. |
| `/statistics` | GET | Parses period dates and uses `Statistics` plus `Hotel.free_rooms()` to build a report. |

Web routes use HTTP 303 redirects after successful mutations, HTTP 400 for form/domain validation failures, and HTTP 404 for unknown guest/reservation IDs. Mutations go through persistence-aware `Hotel` methods so the SQLite copy is updated as well as the current object graph.

## Jinja Templates

Location: `templates/`.

- `base.html` provides shared document structure, hotel navigation, status messages, and page footer.
- `dashboard.html` shows today's operational metrics, upcoming stays, first-run room setup, and quick-access tools.
- `rooms.html` displays room status and a room creation/update form.
- `availability.html` renders date search and matching rooms.
- `reservations.html` lists reservations and provides multi-room booking fields.
- `reservation_detail.html` renders invoice totals and lifecycle/action controls.
- `guests.html` renders guest search and a guest table.
- `guest_detail.html` renders contact fields and stays associated with a guest.
- `maintenance.html` renders scheduled periods and scheduling form.
- `statistics.html` renders report metrics and outstanding balances.

Shared CSS is in `static/styles.css`. It defines desktop/mobile layouts, navigation, tables, panels, forms, status colors, and responsive breakpoints. The current navigation item is marked, the top bar shows the storage mode, and the dashboard prioritizes rooms available today, arrivals today, checked-in guests, and guest profiles. A first-run dashboard points staff to room setup instead of an unusable reservation form.

## Test Suite

### `tests/test_hotel.py`

Uses `unittest` and `Hotel` directly. It covers booking overlap and adjacent dates, maintenance overlap, stable reservation IDs and ordinal console lookup, injected repositories, cancellation/refund behavior, services/payments, statistics, idempotent demo seeding, and SQLite restart restoration of guests, rooms, reservation changes, stays, services, payments, and maintenance.

### `tests/test_web.py`

Uses Flask's test client with an injected in-memory `Hotel` for route isolation, plus an isolated SQLite file for persistence checks. It covers dashboard and room rendering, reservation creation with stable URLs, validation errors, availability, guest search/history/contact updates, maintenance, check-in/out, room updates, date/room changes, payments, cancellation, missing IDs, and persistence across fresh app instances.

## Typical Booking Workflow

1. Add rooms with `/rooms` or `add_room_menu()`.
2. Register a guest automatically during booking or later in the console workflow.
3. Select arrival, departure, rooms, occupants, and discount.
4. `Hotel.book()` verifies guest existence, date range, duplicate rooms, availability, and occupant limits.
5. It creates `RoomStay` objects and a `Reservation`.
6. `Reservation` starts with status `confirmed` and a UUID.
7. `SQLiteHotelRepository` stores the reservation and its room stays. The web redirects to `/reservations/<uuid>`; the console lists the reservation at its numeric position.
8. Services or payments may be added while confirmed or checked in.
9. Check-in requires arrival date to have been reached.
10. Check-out records the timestamp and shows the remaining balance.
11. Cancellation creates a fee according to arrival timing and adds a refund payment when appropriate.
12. Invoice totals include accommodation, services, cancellation fee, payments, paid amount, and balance. Each successful mutation is saved to SQLite.

## Typical Availability Workflow

1. Supply arrival and departure dates.
2. `Hotel.free_rooms()` examines every room.
3. `is_room_free()` rejects rooms marked out of service.
4. It rejects overlaps with confirmed or checked-in reservation stays.
5. It rejects overlaps with maintenance periods.
6. It returns only rooms free for the complete date range.

## Persistence and Current Limitations

SQLite persistence is configured and enabled by default for the web and console entrypoints. `InMemoryHotelRepository` remains available for isolated tests. The SQLite database is a local file, not a hosted or multi-user production database.

Current limitations:

- no authentication or authorization;
- no CSRF protection for production form submission;
- no database backup/restore workflow;
- no versioned schema migrations yet;
- SQLite is not configured for multi-process deployment or coordinated concurrent staff editing;
- no transaction spans multi-step guest creation plus reservation booking;
- no REST API or JavaScript frontend;
- `Hotel` still mixes coordination with some use-case logic;
- `Statistics` reads live hotel collections rather than repository/query abstractions;
- reservations use UUID lookup for web URLs and retain positional lookup for console compatibility;
- date/time rules use system `date.today()` and `datetime.now()` directly.

Before production use, decide deployment and concurrency requirements, add versioned migrations and a backup/restore procedure, add authentication and CSRF protection, and test the expected database concurrency model. SQLite requires no separate server or package; it is included with Python through `sqlite3`.