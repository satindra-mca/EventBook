import { formatINR, formatIST } from "../utils/format";

const CATEGORY_COLORS = {
  music: "#4f46e5",
  wedding: "#db2777",
  conference: "#0284c7",
  technology: "#2563eb",
  tech: "#2563eb",
  sports: "#059669",
  workshop: "#d97706",
  cultural: "#7c3aed",
};

function getCategoryColor(category) {
  const key = (category || "").trim().toLowerCase();
  return CATEGORY_COLORS[key] || "#334155";
}

export default function EventCard({ event, onViewDetails, onBook }) {
  const accent = getCategoryColor(event.category);
  const soldOut = event.available_seats === 0;

  return (
    <article className="event-card">
      <div className="event-banner" style={{ backgroundColor: accent }}>
        <span className="banner-category">{event.category}</span>
        <span className="banner-code">{event.event_code}</span>
      </div>

      <div className="event-card-body">
        <h2 className="event-title">{event.name}</h2>
        <p className="event-venue">{event.venue}</p>
        <p className="event-date">{formatIST(event.event_date)} IST</p>

        <div className="event-meta">
          <span className="price">{formatINR(event.ticket_price)}</span>
          <span className={`seats ${soldOut ? "sold-out" : ""}`}>
            {soldOut
              ? "Sold Out"
              : `${event.available_seats} / ${event.total_seats} seats left`}
          </span>
        </div>

        <div className="event-actions">
          <button
            type="button"
            className="btn secondary"
            onClick={() => onViewDetails(event)}
          >
            View Details
          </button>
          <button
            type="button"
            className="btn primary"
            disabled={soldOut}
            onClick={() => onBook(event)}
          >
            {soldOut ? "Sold Out" : "Book Tickets"}
          </button>
        </div>
      </div>
    </article>
  );
}
