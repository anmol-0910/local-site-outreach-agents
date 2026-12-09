import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Calendar,
  MapPin,
  Phone,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000/api";

const NICHE_CONTENT = {
  healthcare: {
    tagline: "Compassionate Care & Modern Diagnostics",
    cta: "Book Appointment",
    services: [
      "Specialist Consultations",
      "Digital Health Records",
      "Priority Slot Booking",
    ],
  },
  logistics: {
    tagline: "Reliable Storage, Cold Chain & Supply Logistics",
    cta: "Request Storage Quote",
    services: [
      "24/7 Monitored Facility",
      "Real-Time Inventory Tracking",
      "Flexible B2B Capacity",
    ],
  },
  childcare: {
    tagline: "Safe, Nurturing Early Learning & Daycare",
    cta: "Schedule a Campus Tour",
    services: [
      "CCTV-Enabled Safe Rooms",
      "Certified Caregivers",
      "Flexible Daycare Timings",
    ],
  },
  default: {
    tagline: "Trusted Local Excellence & Customer-First Service",
    cta: "Book a Free Consultation",
    services: [
      "Instant WhatsApp Support",
      "Verified Local Service",
      "Easy Online Scheduling",
    ],
  },
};

export default function PreviewPage({ leadId, onBack }) {
  const [lead, setLead] = useState(null);
  const [error, setError] = useState("");
  const [booked, setBooked] = useState(false);

  useEffect(() => {
    let active = true;
    setError("");
    fetch(`${API_BASE}/leads/${leadId}`, {
      cache: "no-store",
      headers: { "Cache-Control": "no-cache" },
    })
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data) => {
        if (active) setLead(data.lead);
      })
      .catch((err) => {
        if (active) {
          setError(`Could not load preview (${err.message || "Network Error"}).`);
        }
      });

    return () => {
      active = false;
    };
  }, [leadId]);

  if (error) {
    return (
      <div className="container">
        <button type="button" className="btn" onClick={onBack} style={{ marginBottom: "16px" }}>
          <ArrowLeft size={14} /> Back to Command Center
        </button>
        <div className="stat-card" style={{ borderColor: "var(--amber)" }}>
          {error}
        </div>
      </div>
    );
  }

  if (!lead) {
    return (
      <div className="container">
        <p style={{ color: "var(--muted)" }}>Loading custom preview mockup...</p>
      </div>
    );
  }

  const content = NICHE_CONTENT[lead.category] || NICHE_CONTENT.default;

  return (
    <div style={{ minHeight: "100vh", background: "#050811", color: "#f8fafc" }}>
      <div
        style={{
          background: "rgba(15, 23, 42, 0.92)",
          borderBottom: "1px solid rgba(56, 189, 248, 0.25)",
          padding: "10px 20px",
          display: "flex",
          flexWrap: "wrap",
          gap: "10px",
          justifyContent: "space-between",
          alignItems: "center",
          fontSize: "0.84rem",
        }}
      >
        <button type="button" className="btn" onClick={onBack} style={{ padding: "6px 12px" }}>
          <ArrowLeft size={14} /> Back to Command Center
        </button>
        <span style={{ color: "#38bdf8", fontWeight: 600 }}>
          Live Concept Preview for {lead.business_name} • Built by Anmol Tiwari
        </span>
      </div>

      <div className="container" style={{ maxWidth: "1040px", paddingTop: "56px" }}>
        <div
          style={{
            background: "linear-gradient(145deg, rgba(15,23,42,0.9), rgba(30,41,59,0.55))",
            border: "1px solid rgba(148,163,184,0.18)",
            borderRadius: "20px",
            padding: "44px 36px",
            marginBottom: "28px",
          }}
        >
          <span
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              fontSize: "0.78rem",
              fontWeight: 700,
              color: "#38bdf8",
              background: "rgba(56,189,248,0.12)",
              padding: "6px 12px",
              borderRadius: "999px",
              marginBottom: "16px",
            }}
          >
            <Sparkles size={13} /> Official Web Experience Concept
          </span>

          <h1 style={{ fontSize: "2.35rem", fontWeight: 800, lineHeight: 1.15, marginBottom: "12px" }}>
            {lead.business_name}
          </h1>
          <p style={{ fontSize: "1.1rem", color: "#94a3b8", maxWidth: "620px", marginBottom: "20px" }}>
            {content.tagline}. Serving customers across {lead.address?.split(",")[0] || "Chhattisgarh"} with instant online booking and direct support.
          </p>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: "18px",
              color: "#cbd5e1",
              fontSize: "0.9rem",
              marginBottom: "28px",
            }}
          >
            <span style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
              <MapPin size={16} color="#38bdf8" /> {lead.address}
            </span>
            {lead.phone && (
              <span style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
                <Phone size={16} color="#22c55e" /> {lead.phone}
              </span>
            )}
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: "12px" }}>
            <button
              type="button"
              className="btn btn-primary"
              style={{ padding: "12px 22px", fontSize: "0.95rem" }}
              onClick={() => setBooked(true)}
            >
              <Calendar size={16} /> {booked ? "Inquiry Sent! We'll Call Soon" : content.cta}
            </button>
            {lead.matched_demo_url && (
              <a className="btn" href={lead.matched_demo_url} target="_blank" rel="noreferrer">
                Explore Full Interactive Demo
              </a>
            )}
          </div>
        </div>

        <div className="stats-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))" }}>
          {content.services.map((srv) => (
            <div key={srv} className="stat-card">
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "8px",
                  marginBottom: "8px",
                  color: "#22c55e",
                }}
              >
                <ShieldCheck size={18} />
                <strong style={{ color: "#f1f5f9" }}>{srv}</strong>
              </div>
              <p style={{ fontSize: "0.85rem", color: "#94a3b8", lineHeight: 1.45 }}>
                Designed to convert Google and WhatsApp visitors into confirmed customers for {lead.business_name}.
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}