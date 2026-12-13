import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";
import EventCard from "../components/EventCard";
import { formatINR, formatIST } from "../utils/format";

const INITIAL_FILTERS = {
  name: "",
  venue: "",
  category: "",
  date: "",
  price: "",
};

export default function EventsPage() {
  const { isAuthenticated } = useAuth();
  const eventsSectionRef = useRef(null);

  const [events, setEvents] = useState([]);
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [activeCategory, setActiveCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedEvent, setSelectedEvent] = useState(null);
  const [tickets, setTickets] = useState(1);
  const [confirmStep, setConfirmStep] = useState(false);
  const [bookingLoading, setBookingLoading] = useState(false);
  const [bookingError, setBookingError] = useState("");
  const [bookingSuccess, setBookingSuccess] = useState("");

  const fetchUpcomingEvents = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await apiRequest("/api/events");
      setEvents(data);
    } catch (err) {
      setError(err.message || "Failed to load events");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUpcomingEvents();
  }, []);

  const availableCategories = useMemo(() => {
    const set = new Set();
    events.forEach((ev) => {
      if (ev.category) set.add(ev.category);
    });
    return Array.from(set).sort();
  }, [events]);

  const runSearch = async (nextFilters) => {
    const params = new URLSearchParams();
    Object.entries(nextFilters).forEach(([key, value]) => {
      if (value.trim() !== "") {
        params.append(key, value.trim());
      }
    });

    if ([...params.keys()].length === 0) {
      await fetchUpcomingEvents();
      return;
    }

    setLoading(true);
    setError("");
    try {
      const data = await apiRequest(`/api/events/search?${params.toString()}`);
      setEvents(data);
    } catch (err) {
      setError(err.message || "Search failed");
    } finally {
      setLoading(false);
    }
  };

  const handleSearchSubmit = async (e) => {
    e.preventDefault();
    setActiveCategory(filters.category);
    await runSearch(filters);
  };

  const handleCategoryChip = async (category) => {
    const nextCat = category === activeCategory ? "" : category;
    setActiveCategory(nextCat);
    const nextFilters = { ...filters, category: nextCat };
    setFilters(nextFilters);
    await runSearch(nextFilters);
  };

  const handleReset = async () => {
    setFilters(INITIAL_FILTERS);
    setActiveCategory("");
    await fetchUpcomingEvents();
  };

  const openModal = (event) => {
    setSelectedEvent(event);
    setTickets(1);
    setConfirmStep(false);
    setBookingError("");
    setBookingSuccess("");
  };

  const handleConfirmBooking = async () => {
    if (!selectedEvent) return;
    const qty = Number(tickets);
    if (!Number.isInteger(qty) || qty < 1 || qty > selectedEvent.available_seats) {
      setBookingError("Please enter a valid ticket quantity.");
      return;
    }

    setBookingLoading(true);
    setBookingError("");
    setBookingSuccess("");
    try {
      const booking = await apiRequest(`/api/events/${selectedEvent.id}/book`, {
        method: "POST",
        body: JSON.stringify({ tickets: qty }),
      });
      setBookingSuccess(
        `Booking confirmed! ${booking.tickets} ticket(s) for ${selectedEvent.name}. Total: ${formatINR(booking.total_price)}`
      );
      setConfirmStep(false);
      await fetchUpcomingEvents();
      setSelectedEvent((prev) =>
        prev ? { ...prev, available_seats: prev.available_seats - qty } : null
      );
    } catch (err) {
      setBookingError(err.message || "Booking failed");
      setConfirmStep(false);
    } finally {
      setBookingLoading(false);
    }
  };

  return (
    <div className="page-stack">
      <section className="hero">
        <div className="hero-content">
          <span className="hero-eyebrow">Live Experiences &amp; Curated Events</span>
          <h1>Discover Events. Create Memories.</h1>
          <p className="hero-subtitle">
            Explore upcoming concerts, conferences, workshops, and cultural gatherings.
            Find your next experience and reserve tickets with live seat availability.
          </p>
          <div className="hero-actions">
            <button
              type="button"
              className="btn primary"
              onClick={() =>
                eventsSectionRef.current?.scrollIntoView({ behavior: "smooth" })
              }
            >
              Explore Events
            </button>
          </div>
        </div>
      </section>

      <section ref={eventsSectionRef} className="page-stack">
        <form className="filter-bar" onSubmit={handleSearchSubmit}>
          <input
            type="text"
            aria-label="Search by event name"
            placeholder="Search event name..."
            value={filters.name}
            onChange={(e) => setFilters({ ...filters, name: e.target.value })}
          />
          <input
            type="text"
            aria-label="Filter by venue"
            placeholder="Venue"
            value={filters.venue}
            onChange={(e) => setFilters({ ...filters, venue: e.target.value })}
          />
          <input
            type="text"
            aria-label="Filter by category"
            placeholder="Category"
            value={filters.category}
            onChange={(e) => setFilters({ ...filters, category: e.target.value })}
          />
          <input
            type="date"
            aria-label="Filter by event date"
            value={filters.date}
            onChange={(e) => setFilters({ ...filters, date: e.target.value })}
          />
          <input
            type="number"
            min="0"
            step="0.01"
            aria-label="Maximum ticket price in INR"
            placeholder="Max price (₹)"
            value={filters.price}
            onChange={(e) => setFilters({ ...filters, price: e.target.value })}
          />
          <div className="filter-actions">
            <button type="submit" className="btn primary">
              Search
            </button>
            <button type="button" className="btn secondary" onClick={handleReset}>
              Reset
            </button>
          </div>
        </form>

        {availableCategories.length > 0 && (
          <div className="category-chips" aria-label="Event categories">
            <button
              type="button"
              className={`chip ${activeCategory === "" ? "active" : ""}`}
              onClick={() => handleCategoryChip("")}
            >
              All
            </button>
            {availableCategories.map((cat) => (
              <button
                key={cat}
                type="button"
                className={`chip ${activeCategory === cat ? "active" : ""}`}
                onClick={() => handleCategoryChip(cat)}
              >
                {cat}
              </button>
            ))}
          </div>
        )}

        {error && (
          <div className="alert error alert-row">
            <span>{error}</span>
            <button
              type="button"
              className="btn secondary small"
              onClick={fetchUpcomingEvents}
            >
              Retry
            </button>
          </div>
        )}

        {loading ? (
          <div className="card-grid" aria-label="Loading events">
            {[1, 2, 3].map((n) => (
              <div key={n} className="skeleton-card">
                <div className="skeleton-banner" />
                <div className="skeleton-line wide" />
                <div className="skeleton-line medium" />
                <div className="skeleton-line short" />
              </div>
            ))}
          </div>
        ) : events.length === 0 ? (
          <div className="state-box">
            <p>No upcoming events match your current filters.</p>
            <button type="button" className="btn secondary" onClick={handleReset}>
              Clear Filters
            </button>
          </div>
        ) : (
          <div className="card-grid">
            {events.map((event) => (
              <EventCard
                key={event.id}
                event={event}
                onViewDetails={openModal}
                onBook={openModal}
              />
            ))}
          </div>
        )}
      </section>

      {selectedEvent && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="event-modal-title"
          onClick={() => !bookingLoading && setSelectedEvent(null)}
        >
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div>
                <span className="badge">{selectedEvent.category}</span>
                <h2 id="event-modal-title">{selectedEvent.name}</h2>
              </div>
              <button
                type="button"
                className="btn-close"
                aria-label="Close modal"
                disabled={bookingLoading}
                onClick={() => setSelectedEvent(null)}
              >
                ×
              </button>
            </div>

            <div className="detail-grid">
              <div>
                <span className="detail-label">Event Code</span>
                <span>{selectedEvent.event_code}</span>
              </div>
              <div>
                <span className="detail-label">Venue</span>
                <span>{selectedEvent.venue}</span>
              </div>
              <div>
                <span className="detail-label">Date &amp; Time</span>
                <span>{formatIST(selectedEvent.event_date)} IST</span>
              </div>
              <div>
                <span className="detail-label">Ticket Price</span>
                <span>{formatINR(selectedEvent.ticket_price)}</span>
              </div>
              <div>
                <span className="detail-label">Available Seats</span>
                <span>
                  {selectedEvent.available_seats} / {selectedEvent.total_seats}
                </span>
              </div>
            </div>

            {bookingError && <div className="alert error">{bookingError}</div>}
            {bookingSuccess && <div className="alert success">{bookingSuccess}</div>}

            {!isAuthenticated ? (
              <div className="state-box">
                Please <Link to="/login">sign in</Link> to book tickets for this event.
              </div>
            ) : confirmStep ? (
              <div className="confirm-box">
                <p>
                  Confirm booking <strong>{tickets}</strong> ticket(s) for{" "}
                  <strong>{selectedEvent.name}</strong> at{" "}
                  <strong>
                    {formatINR(Number(selectedEvent.ticket_price) * Number(tickets))}
                  </strong>
                  ?
                </p>
                <div className="dialog-actions">
                  <button
                    type="button"
                    className="btn secondary"
                    disabled={bookingLoading}
                    onClick={() => setConfirmStep(false)}
                  >
                    Back
                  </button>
                  <button
                    type="button"
                    className="btn primary"
                    disabled={bookingLoading}
                    onClick={handleConfirmBooking}
                  >
                    {bookingLoading ? "Booking..." : "Confirm & Pay"}
                  </button>
                </div>
              </div>
            ) : (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  setBookingError("");
                  setBookingSuccess("");
                  setConfirmStep(true);
                }}
                className="form-stack"
              >
                <label>
                  Ticket Quantity
                  <input
                    type="number"
                    min="1"
                    max={selectedEvent.available_seats}
                    required
                    value={tickets}
                    onChange={(e) => setTickets(e.target.value)}
                  />
                </label>
                <p className="total-preview">
                  Total Amount:{" "}
                  {formatINR(Number(selectedEvent.ticket_price) * Number(tickets || 0))}
                </p>
                <button
                  type="submit"
                  className="btn primary"
                  disabled={bookingLoading || selectedEvent.available_seats === 0}
                >
                  {selectedEvent.available_seats === 0
                    ? "Sold Out"
                    : "Review Booking"}
                </button>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
