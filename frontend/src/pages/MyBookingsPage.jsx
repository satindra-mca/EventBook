import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import ConfirmDialog from "../components/ConfirmDialog";
import { formatINR, formatIST, formatISTDate } from "../utils/format";

export default function MyBookingsPage() {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [targetBooking, setTargetBooking] = useState(null);
  const [cancelling, setCancelling] = useState(false);

  const fetchBookings = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await apiRequest("/api/bookings/me");
      setBookings(data);
    } catch (err) {
      setError(err.message || "Failed to load bookings");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBookings();
  }, []);

  const handleConfirmCancel = async () => {
    if (!targetBooking) return;
    setCancelling(true);
    setError("");
    setSuccess("");
    try {
      await apiRequest(`/api/bookings/${targetBooking.id}/cancel`, {
        method: "POST",
      });
      setSuccess(
        `Booking #${targetBooking.id} for "${targetBooking.event.name}" has been cancelled.`
      );
      setTargetBooking(null);
      await fetchBookings();
    } catch (err) {
      setError(err.message || "Cancellation failed");
      setTargetBooking(null);
    } finally {
      setCancelling(false);
    }
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <h1>My Bookings</h1>
          <p className="muted">
            Review your ticket history, total amounts in INR, and manage cancellations.
          </p>
        </div>
      </div>

      {error && (
        <div className="alert error alert-row">
          <span>{error}</span>
          <button
            type="button"
            className="btn secondary small"
            onClick={fetchBookings}
          >
            Retry
          </button>
        </div>
      )}
      {success && <div className="alert success">{success}</div>}

      {loading ? (
        <div className="state-box">Loading your bookings...</div>
      ) : bookings.length === 0 ? (
        <div className="state-box">
          <p>You haven&apos;t booked any tickets yet.</p>
          <Link to="/" className="btn primary">
            Explore Upcoming Events
          </Link>
        </div>
      ) : (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Booking ID</th>
                <th>Event</th>
                <th>Venue</th>
                <th>Event Date</th>
                <th>Tickets</th>
                <th>Price / Ticket</th>
                <th>Total Amount</th>
                <th>Booked On</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {bookings.map((b) => (
                <tr key={b.id}>
                  <td>#{b.id}</td>
                  <td>
                    <strong>{b.event.name}</strong>
                    <div className="muted small">{b.event.event_code}</div>
                  </td>
                  <td>{b.event.venue}</td>
                  <td>{formatIST(b.event.event_date)} IST</td>
                  <td>{b.tickets}</td>
                  <td>{formatINR(b.ticket_price)}</td>
                  <td>
                    <strong>{formatINR(b.total_price)}</strong>
                  </td>
                  <td>{formatISTDate(b.booking_date)}</td>
                  <td>
                    <span
                      className={`status-pill ${
                        b.status === "CONFIRMED" ? "confirmed" : "cancelled"
                      }`}
                    >
                      {b.status}
                    </span>
                  </td>
                  <td>
                    {b.status === "CONFIRMED" ? (
                      <button
                        type="button"
                        className="btn secondary small"
                        onClick={() => setTargetBooking(b)}
                      >
                        Cancel
                      </button>
                    ) : (
                      <span className="muted small">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(targetBooking)}
        title="Cancel Booking"
        message={
          targetBooking
            ? `Are you sure you want to cancel booking #${targetBooking.id} for "${targetBooking.event.name}" (${targetBooking.tickets} ticket(s))?`
            : ""
        }
        confirmLabel="Yes, Cancel Booking"
        cancelLabel="Keep Booking"
        danger
        loading={cancelling}
        onConfirm={handleConfirmCancel}
        onCancel={() => setTargetBooking(null)}
      />
    </div>
  );
}
