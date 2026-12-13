import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import ConfirmDialog from "../components/ConfirmDialog";
import { formatINR, formatIST } from "../utils/format";

const EMPTY_FORM = {
  event_code: "",
  name: "",
  venue: "",
  category: "",
  event_date: "",
  ticket_price: "",
  total_seats: "",
};

export default function AdminPage() {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [formOpen, setFormOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const [seatInputs, setSeatInputs] = useState({});

  const fetchDashboardData = async () => {
    setLoading(true);
    setError("");
    try {
      const eventsData = await apiRequest("/api/events");
      setEvents(eventsData);
    } catch (err) {
      setError(err.message || "Failed to load admin data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const openCreateModal = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setError("");
    setMessage("");
    setFormOpen(true);
  };

  const openEditModal = (ev) => {
    setEditingId(ev.id);
    setForm({
      event_code: ev.event_code,
      name: ev.name,
      venue: ev.venue,
      category: ev.category,
      event_date: ev.event_date.slice(0, 16),
      ticket_price: String(ev.ticket_price),
      total_seats: String(ev.total_seats),
    });
    setError("");
    setMessage("");
    setFormOpen(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    setMessage("");

    const payload = {
      event_code: form.event_code.trim(),
      name: form.name.trim(),
      venue: form.venue.trim(),
      category: form.category.trim(),
      event_date: form.event_date,
      ticket_price: Number(form.ticket_price),
      total_seats: Number(form.total_seats),
    };

    try {
      if (editingId) {
        await apiRequest(`/api/events/${editingId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        setMessage("Event updated successfully.");
      } else {
        await apiRequest("/api/events", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        setMessage("Event created successfully.");
      }
      setFormOpen(false);
      setForm(EMPTY_FORM);
      setEditingId(null);
      await fetchDashboardData();
    } catch (err) {
      setError(err.message || "Operation failed");
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setError("");
    setMessage("");
    try {
      await apiRequest(`/api/events/${deleteTarget.id}`, { method: "DELETE" });
      setMessage(`Event "${deleteTarget.name}" deleted.`);
      setDeleteTarget(null);
      await fetchDashboardData();
    } catch (err) {
      setError(err.message || "Delete failed");
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  };

  const handleAddSeats = async (id) => {
    const seats = Number(seatInputs[id]);
    if (!Number.isInteger(seats) || seats < 1) {
      setError("Please enter a positive whole number of seats to add.");
      return;
    }
    setError("");
    setMessage("");
    try {
      await apiRequest(`/api/events/${id}/add-seats`, {
        method: "POST",
        body: JSON.stringify({ seats }),
      });
      setSeatInputs((prev) => ({ ...prev, [id]: "" }));
      setMessage(`Added ${seats} seat(s) successfully.`);
      await fetchDashboardData();
    } catch (err) {
      setError(err.message || "Failed to add seats");
    }
  };

  const totalCapacity = events.reduce((sum, ev) => sum + ev.total_seats, 0);
  const availableSeats = events.reduce((sum, ev) => sum + ev.available_seats, 0);
  const seatsBooked = totalCapacity - availableSeats;
  const occupancyRate = totalCapacity > 0
    ? Math.round((seatsBooked / totalCapacity) * 100)
    : 0;

  return (
    <div className="page-stack">
      <div className="page-header header-row">
        <div>
          <h1>Admin Dashboard</h1>
          <p className="muted">
            Manage upcoming events, pricing, and seat capacity.
          </p>
        </div>
        <button type="button" className="btn primary" onClick={openCreateModal}>
          + Create Event
        </button>
      </div>

      <section className="stats-grid" aria-label="Dashboard summary">
        <div className="stat-card">
          <span className="stat-label">Upcoming Events</span>
          <strong className="stat-value">{events.length}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Total Seat Capacity</span>
          <strong className="stat-value">{totalCapacity}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Available Seats</span>
          <strong className="stat-value">{availableSeats}</strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Seats Booked</span>
          <strong className="stat-value">{seatsBooked}</strong>
          <span className="stat-footnote">{occupancyRate}% overall occupancy</span>
        </div>
      </section>

      {error && <div className="alert error">{error}</div>}
      {message && <div className="alert success">{message}</div>}

      <section className="panel">
        <h2>Event Management</h2>
        {loading ? (
          <div className="state-box">Loading events...</div>
        ) : events.length === 0 ? (
          <div className="state-box">
            No upcoming events found. Click &ldquo;+ Create Event&rdquo; to add one.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Event Name</th>
                  <th>Venue</th>
                  <th>Date &amp; Time</th>
                  <th>Ticket Price</th>
                  <th>Available Seats</th>
                  <th>Add Seats</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {events.map((ev) => (
                  <tr key={ev.id}>
                    <td>
                      <span className="code-tag">{ev.event_code}</span>
                    </td>
                    <td>
                      <strong>{ev.name}</strong>
                      <div className="muted small">{ev.category}</div>
                    </td>
                    <td>{ev.venue}</td>
                    <td>{formatIST(ev.event_date)} IST</td>
                    <td>{formatINR(ev.ticket_price)}</td>
                    <td>
                      {ev.available_seats} / {ev.total_seats}
                    </td>
                    <td>
                      <div className="inline-actions">
                        <input
                          type="number"
                          min="1"
                          aria-label={`Add seats for ${ev.name}`}
                          placeholder="+Seats"
                          className="seat-input"
                          value={seatInputs[ev.id] || ""}
                          onChange={(e) =>
                            setSeatInputs((prev) => ({
                              ...prev,
                              [ev.id]: e.target.value,
                            }))
                          }
                        />
                        <button
                          type="button"
                          className="btn secondary small"
                          onClick={() => handleAddSeats(ev.id)}
                        >
                          Add
                        </button>
                      </div>
                    </td>
                    <td>
                      <div className="inline-actions">
                        <button
                          type="button"
                          className="btn secondary small"
                          onClick={() => openEditModal(ev)}
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          className="btn danger small"
                          onClick={() => setDeleteTarget(ev)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {formOpen && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="admin-event-modal-title"
          onClick={() => !submitting && setFormOpen(false)}
        >
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2 id="admin-event-modal-title">
                {editingId ? "Edit Event" : "Create New Event"}
              </h2>
              <button
                type="button"
                className="btn-close"
                aria-label="Close modal"
                disabled={submitting}
                onClick={() => setFormOpen(false)}
              >
                ×
              </button>
            </div>

            <form onSubmit={handleSubmit} className="form-stack">
              <label>
                Event Code
                <input
                  type="text"
                  required
                  placeholder="e.g. EVT-101"
                  value={form.event_code}
                  onChange={(e) => setForm({ ...form, event_code: e.target.value })}
                />
              </label>
              <label>
                Event Name
                <input
                  type="text"
                  required
                  placeholder="Event Name"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                />
              </label>
              <label>
                Venue
                <input
                  type="text"
                  required
                  placeholder="Venue"
                  value={form.venue}
                  onChange={(e) => setForm({ ...form, venue: e.target.value })}
                />
              </label>
              <label>
                Category
                <input
                  type="text"
                  required
                  placeholder="e.g. Music, Tech, Conference"
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                />
              </label>
              <label>
                Date &amp; Time
                <input
                  type="datetime-local"
                  required
                  value={form.event_date}
                  onChange={(e) => setForm({ ...form, event_date: e.target.value })}
                />
              </label>
              <label>
                Ticket Price (₹)
                <input
                  type="number"
                  required
                  min="0"
                  step="0.01"
                  value={form.ticket_price}
                  onChange={(e) => setForm({ ...form, ticket_price: e.target.value })}
                />
              </label>
              <label>
                Total Seats
                <input
                  type="number"
                  required
                  min="0"
                  value={form.total_seats}
                  onChange={(e) => setForm({ ...form, total_seats: e.target.value })}
                />
              </label>

              <div className="dialog-actions">
                <button
                  type="button"
                  className="btn secondary"
                  disabled={submitting}
                  onClick={() => setFormOpen(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn primary" disabled={submitting}>
                  {submitting
                    ? "Saving..."
                    : editingId
                    ? "Save Changes"
                    : "Create Event"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Event"
        message={
          deleteTarget
            ? `Are you sure you want to delete "${deleteTarget.name}" (${deleteTarget.event_code})? This action cannot be undone.`
            : ""
        }
        confirmLabel="Delete Event"
        danger
        loading={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
