# EventBook — Event Ticket Booking System

A full-stack Event Ticket Booking System built with **FastAPI**, **SQLAlchemy**, **SQLite**, and **React (Vite)**. It provides public event discovery and search, JWT-authenticated ticket booking and cancellation with atomic seat management, and a role-protected Admin Dashboard.

---

## Problem Statement

Event organizers need a reliable way to publish upcoming events, manage seat capacity, and prevent overselling under concurrent booking requests, while attendees need a straightforward interface to discover events, book tickets with transparent pricing, and cancel bookings when plans change.

---

## Main Features

- **User Authentication & Authorization:** Registration (`USER` role), JWT login, password hashing with `pwdlib`, and role-based access control (`USER` vs. `ADMIN`).
- **Event Discovery & Search:** Public upcoming events dashboard with filtering by name, venue, category, date, and maximum ticket price (INR).
- **Ticket Booking & Cancellation:** Atomic seat reservation, price snapshotting at booking time, `CONFIRMED` / `CANCELLED` status tracking, and owner-only cancellation with seat restoration.
- **Admin Dashboard:** Create, update, and delete events, plus add seats to existing events.
- **Local Admin CLI Utility:** Interactive script (`backend/scripts/create_admin.py`) to create or promote `ADMIN` accounts without exposing public admin registration.

---

## Technology Stack

- **Backend:** Python 3.11+, FastAPI, SQLAlchemy, Pydantic, PyJWT, `pwdlib` (Argon2)
- **Database:** SQLite (`event_booking.db`)
- **Testing:** `pytest`, `httpx` (`TestClient`)
- **Frontend:** React 19, Vite, React Router DOM

---

## Architecture Overview

- **Backend (`backend/app/`):**
  - `core/` — JWT creation/decoding, `pwdlib` password hashing, and FastAPI auth dependencies (`get_current_user`, `require_admin`).
  - `models/` — SQLAlchemy ORM models (`User`, `Event`, `Booking`) with database-level `CheckConstraint`s.
  - `schemas/` — Pydantic request/response models and validation.
  - `services/` — Business logic and atomic SQL `UPDATE` transactions for booking, cancellation, and seat management.
  - `routes/` — Thin FastAPI routers (`/api/auth`, `/api/events`, `/api/bookings`).
- **Frontend (`frontend/src/`):**
  - `api/client.js` — Fetch wrapper reading `VITE_API_BASE_URL` and attaching `Authorization: Bearer <token>` from `sessionStorage`.
  - `context/AuthContext.jsx` — JWT state and role helpers (`isAuthenticated`, `isAdmin`).
  - `pages/` & `components/` — Responsive UI for Events, My Bookings, Admin Dashboard, Login, and Register.

---

## Project Folder Structure

```text
event-ticket-booking/
├── backend/
│   ├── app/
│   │   ├── core/          # Security & auth dependencies
│   │   ├── models/        # SQLAlchemy models (User, Event, Booking)
│   │   ├── routes/        # FastAPI routers
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic & transactions
│   │   ├── database.py    # SQLite engine & session
│   │   └── main.py        # FastAPI app & CORS
│   ├── scripts/
│   │   └── create_admin.py
│   └── tests/             # pytest suite
├── frontend/
│   ├── src/
│   │   ├── api/           # API client
│   │   ├── components/    # Reusable UI components
│   │   ├── context/       # AuthContext
│   │   ├── pages/         # Route pages
│   │   └── utils/         # INR & IST formatters
│   └── .env.example
├── prompts/               # AI conversation history exports
├── screenshots/           # Application screenshots
├── .env.example
├── .gitignore
├── AI_USAGE.md
└── README.md
```

---

## Backend Setup (Windows)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install fastapi uvicorn sqlalchemy pydantic pyjwt "pwdlib[argon2]" pytest httpx
```

### Environment Variables

Copy `.env.example` to `.env` (never commit `.env`) and set your JWT secret:

```powershell
$env:JWT_SECRET_KEY="replace-with-a-strong-random-secret-key"
```

### Database Information

SQLite (`backend/event_booking.db`) is used by default. Tables are created automatically on startup via `Base.metadata.create_all(bind=engine)`.

### Start Backend Server

From `backend/`:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

- **API Base URL:** `http://127.0.0.1:8000`
- **Swagger UI:** `http://127.0.0.1:8000/docs`

---

## Frontend Setup (Windows)

From `frontend/`:

```powershell
npm.cmd install
copy .env.example .env
npm.cmd run dev
```

- **Frontend URL:** `http://localhost:5173`
- **Environment Variable:** `VITE_API_BASE_URL=http://127.0.0.1:8000`

---

## API Endpoint Documentation

### Authentication
- `POST /api/auth/register` — Register a new `USER` account
- `POST /api/auth/login` — Authenticate and receive a JWT `access_token`

### Events
- `GET /api/events` — List upcoming events
- `GET /api/events/search` — Search by `name`, `venue`, `category`, `date`, `price`
- `POST /api/events` — Create an event (`ADMIN` only)
- `PUT /api/events/{event_id}` — Update an event (`ADMIN` only)
- `DELETE /api/events/{event_id}` — Delete an event (`ADMIN` only)
- `POST /api/events/{event_id}/add-seats` — Increase `total_seats` and `available_seats` (`ADMIN` only)

### Bookings
- `POST /api/events/{event_id}/book` — Book tickets for an upcoming event (Authenticated)
- `GET /api/bookings/me` — List bookings for the authenticated user (Authenticated)
- `POST /api/bookings/{booking_id}/cancel` — Cancel a booking and restore seats (Owner only)

---

## Authentication & Authorization

- Passwords are hashed using `pwdlib` (`PasswordHash.recommended()`).
- Public registration always assigns `role="USER"`.
- Protected routes require `Authorization: Bearer <token>`.
- Admin routes enforce `role == "ADMIN"` on the backend.

## Booking & Cancellation Workflow

- **Booking:** Validates the event is in the future, atomically decrements `available_seats` (`WHERE available_seats >= tickets`), snapshots `ticket_price`, calculates `total_price` using `Decimal`, and creates a `CONFIRMED` booking.
- **Cancellation:** Verifies ownership and that the event has not started, atomically updates status from `CONFIRMED` to `CANCELLED`, and restores `available_seats`.

## Admin Functionality

Create or promote an admin locally from `backend/`:

```powershell
.\.venv\Scripts\python.exe scripts\create_admin.py
```

---

## Running Backend Tests

From `backend/`:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Building Frontend

From `frontend/`:

```powershell
npm.cmd run build
```

---

## Screenshots

See [screenshots/README.md](screenshots/README.md) for the list of application screenshots to capture.

## Known Limitations

- **No Payment Gateway:** Real payment gateway integration (e.g., Razorpay/Stripe) is not implemented; bookings are confirmed directly upon seat reservation.
- **SQLite Concurrency:** SQLite uses database-level write locking rather than row-level `SELECT ... FOR UPDATE`, which serializes high-concurrency writes.
- **Token Storage:** The frontend stores JWTs in `sessionStorage` rather than `HttpOnly` cookies.

## Future Improvements

- Migrate database to PostgreSQL for production concurrency.
- Add payment gateway integration and email ticket receipts.
- Add pagination for large event catalogs.

## AI Usage Disclosure

See [AI_USAGE.md](AI_USAGE.md) for full details on AI assistance used during development.
