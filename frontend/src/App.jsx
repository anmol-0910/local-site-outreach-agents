import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Copy,
  Edit3,
  ExternalLink,
  Eye,
  MessageCircle,
  Phone,
  Play,
  RefreshCw,
  Save,
  Search,
} from "lucide-react";
import PreviewPage from "./PreviewPage";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000/api";
const TABS = ["ALL", "NEEDS_PHONE", "QUALIFIED", "CONTACTED", "REPLIED", "WON"];

export default function App() {
  const [leads, setLeads] = useState([]);
  const [activeTab, setActiveTab] = useState("ALL");
  const [searchQuery, setSearchQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [runningPipeline, setRunningPipeline] = useState(false);
  const [phoneInputs, setPhoneInputs] = useState({});
  const [editingId, setEditingId] = useState(null);
  const [pitchDrafts, setPitchDrafts] = useState({});
  const [banner, setBanner] = useState("");
  const [previewLeadId, setPreviewLeadId] = useState(() =>
    new URLSearchParams(window.location.search).get("preview")
  );

  const fetchLeads = async (showFeedback = false) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/leads`, {
        cache: "no-store",
        headers: { "Cache-Control": "no-cache" },
      });
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }
      const data = await res.json();
      const nextLeads = data.leads || [];
      setLeads(nextLeads);
      if (showFeedback) {
        setBanner(`Refreshed: ${nextLeads.length} leads synced from database.`);
      }
    } catch (err) {
      setBanner(
        `Refresh failed (${err.message || "Network Error"}). Verify FastAPI is running on ${API_BASE}.`
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLeads(false);
  }, []);

  if (previewLeadId) {
    return (
      <PreviewPage
        leadId={previewLeadId}
        onBack={() => {
          window.history.replaceState({}, "", "/");
          setPreviewLeadId(null);
        }}
      />
    );
  }

  const runPipeline = async () => {
    setRunningPipeline(true);
    setBanner(
      searchQuery.trim()
        ? `Scouting "${searchQuery.trim()}", enriching phones & qualifying leads...`
        : "Scouting local niches, auto-finding phone numbers & qualifying leads..."
    );
    try {
      const url = searchQuery.trim()
        ? `${API_BASE}/pipeline/run?query=${encodeURIComponent(searchQuery.trim())}`
        : `${API_BASE}/pipeline/run`;
      const res = await fetch(url, { method: "POST" });
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }
      const data = await res.json();
      setBanner(
        `Pipeline complete: ${data.discovered} discovered, ${data.qualified} qualified, ${data.enriched_phones} phones auto-found.`
      );
      await fetchLeads(false);
    } catch (err) {
      setBanner(`Pipeline run failed (${err.message}). Check Uvicorn terminal.`);
    } finally {
      setRunningPipeline(false);
    }
  };

  const savePhone = async (leadId) => {
    const phone = (phoneInputs[leadId] || "").trim();
    if (!phone) return;
    try {
      const res = await fetch(`${API_BASE}/leads/${leadId}/phone`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ phone }),
      });
      if (!res.ok) {
        const err = await res.json();
        setBanner(err.detail || "Invalid phone number");
        return;
      }
      setBanner("Phone saved & WhatsApp link ready!");
      await fetchLeads(false);
    } catch {
      setBanner("Could not save phone number. Check backend connection.");
    }
  };

  const startEditingPitch = (lead) => {
    setEditingId(lead.id);
    setPitchDrafts({ ...pitchDrafts, [lead.id]: lead.pitch_message || "" });
  };

  const savePitch = async (leadId) => {
    const pitch_message = (pitchDrafts[leadId] || "").trim();
    if (!pitch_message) return;
    try {
      const res = await fetch(`${API_BASE}/leads/${leadId}/pitch`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pitch_message }),
      });
      if (!res.ok) {
        setBanner("Could not update pitch.");
        return;
      }
      setEditingId(null);
      setBanner("Pitch updated & wa.me link regenerated!");
      await fetchLeads(false);
    } catch {
      setBanner("Could not update pitch. Check backend connection.");
    }
  };

  const updateStatus = async (leadId, status) => {
    try {
      await fetch(`${API_BASE}/leads/${leadId}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
      });
      await fetchLeads(false);
    } catch {
      setBanner("Status update failed. Check backend connection.");
    }
  };

  const openPreview = (leadId) => {
    window.history.replaceState({}, "", `?preview=${leadId}`);
    setPreviewLeadId(leadId);
  };

  const copyPreviewLink = async (leadId) => {
    const shareUrl = `${window.location.origin}/?preview=${leadId}`;
    try {
      await navigator.clipboard.writeText(shareUrl);
      setBanner(`Copied preview link: ${shareUrl}`);
    } catch {
      setBanner(`Preview URL: ${shareUrl}`);
    }
  };

  const filteredLeads =
    activeTab === "ALL" ? leads : leads.filter((l) => l.status === activeTab);

  const counts = {
    total: leads.length,
    needsPhone: leads.filter((l) => l.status === "NEEDS_PHONE").length,
    qualified: leads.filter((l) => l.status === "QUALIFIED").length,
    contacted: leads.filter((l) => l.status === "CONTACTED").length,
    won: leads.filter((l) => l.status === "WON").length,
  };

  return (
    <div className="container">
      <header className="header">
        <div>
          <h1 className="title">Local Site Outreach Command Center</h1>
          <p className="subtitle">
            Zero-cost local lead discovery, auto-phone enrichment & 1-click WhatsApp outreach
          </p>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "10px" }}>
          <input
            className="phone-input"
            style={{ minWidth: "240px" }}
            placeholder='e.g. "gym in Raipur" (optional)'
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !runningPipeline && runPipeline()}
          />
          <button
            type="button"
            className="btn"
            onClick={() => fetchLeads(true)}
            disabled={loading}
          >
            <RefreshCw
              size={15}
              style={loading ? { animation: "spin 1s linear infinite" } : undefined}
            />
            {loading ? "Refreshing..." : "Refresh"}
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={runPipeline}
            disabled={runningPipeline}
          >
            <Play size={15} />
            {runningPipeline ? "Running Agents..." : "Run Full Pipeline"}
          </button>
        </div>
      </header>

      {banner && (
        <div
          className="stat-card"
          style={{ marginBottom: "18px", borderColor: "var(--accent)", fontSize: "0.88rem" }}
        >
          {banner}
        </div>
      )}

      <section className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">Total Leads</div>
          <div className="stat-value">{counts.total}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Needs Phone</div>
          <div className="stat-value" style={{ color: "var(--amber)" }}>
            {counts.needsPhone}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Ready for WhatsApp</div>
          <div className="stat-value" style={{ color: "var(--green)" }}>
            {counts.qualified}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Contacted</div>
          <div className="stat-value">{counts.contacted}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Clients Won</div>
          <div className="stat-value" style={{ color: "var(--accent)" }}>
            {counts.won}
          </div>
        </div>
      </section>

      <div className="tabs">
        {TABS.map((tab) => (
          <button
            key={tab}
            type="button"
            className={`tab ${activeTab === tab ? "active" : ""}`}
            onClick={() => setActiveTab(tab)}
          >
            {tab}
          </button>
        ))}
      </div>

      <section className="leads-grid">
        {filteredLeads.map((lead) => {
          const googleLookupUrl = `https://www.google.com/search?q=${encodeURIComponent(
            `${lead.business_name} ${lead.address || ""} phone number`
          )}`;
          const isEditing = editingId === lead.id;

          return (
            <article key={lead.id} className="lead-card">
              <div className="lead-top">
                <div>
                  <h3 style={{ fontSize: "1.02rem", fontWeight: 700 }}>
                    {lead.business_name}
                  </h3>
                  <span style={{ fontSize: "0.78rem", color: "var(--accent)" }}>
                    Demo: {lead.matched_demo_name || "Portfolio"}
                    {lead.phone_source === "auto_web_search" || lead.phone_source === "osm_overpass"
                      ? " • Auto-Found Phone"
                      : ""}
                  </span>
                </div>
                <span className={`badge ${lead.status}`}>{lead.status}</span>
              </div>

              <p className="address">{lead.address}</p>

              {isEditing ? (
                <div style={{ marginBottom: "12px" }}>
                  <textarea
                    className="phone-input"
                    rows={4}
                    style={{ width: "100%", resize: "vertical", marginBottom: "8px" }}
                    value={pitchDrafts[lead.id] ?? ""}
                    onChange={(e) =>
                      setPitchDrafts({ ...pitchDrafts, [lead.id]: e.target.value })
                    }
                  />
                  <div className="actions">
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => savePitch(lead.id)}
                    >
                      <Save size={14} /> Save Pitch
                    </button>
                    <button
                      type="button"
                      className="btn"
                      onClick={() => setEditingId(null)}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                lead.pitch_message && (
                  <div className="pitch-box">
                    <div style={{ marginBottom: "8px" }}>{lead.pitch_message}</div>
                    <button
                      type="button"
                      className="btn"
                      style={{ padding: "5px 10px", fontSize: "0.76rem" }}
                      onClick={() => startEditingPitch(lead)}
                    >
                      <Edit3 size={12} /> Edit Pitch
                    </button>
                  </div>
                )
              )}

              {!lead.wa_link ? (
                <>
                  <div className="phone-row">
                    <input
                      className="phone-input"
                      placeholder="Paste 10-digit mobile (e.g. 98261xxxxx)"
                      value={phoneInputs[lead.id] || ""}
                      onChange={(e) =>
                        setPhoneInputs({ ...phoneInputs, [lead.id]: e.target.value })
                      }
                    />
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => savePhone(lead.id)}
                    >
                      <Phone size={14} /> Save
                    </button>
                  </div>
                  <div className="actions">
                    <a
                      className="btn"
                      href={googleLookupUrl}
                      target="_blank"
                      rel="noreferrer"
                    >
                      <Search size={14} /> Find Phone on Google
                    </a>
                    <button
                      type="button"
                      className="btn"
                      onClick={() => openPreview(lead.id)}
                    >
                      <Eye size={14} /> Preview Mockup
                    </button>
                    <button
                      type="button"
                      className="btn"
                      onClick={() => copyPreviewLink(lead.id)}
                    >
                      <Copy size={14} /> Copy Link
                    </button>
                    {lead.matched_demo_url && (
                      <a
                        className="btn"
                        href={lead.matched_demo_url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        <ExternalLink size={14} /> View Demo
                      </a>
                    )}
                  </div>
                </>
              ) : (
                <div className="actions">
                  <a
                    className="btn btn-wa"
                    href={lead.wa_link}
                    target="_blank"
                    rel="noreferrer"
                    onClick={() => updateStatus(lead.id, "CONTACTED")}
                  >
                    <MessageCircle size={15} /> Send WhatsApp ({lead.phone})
                  </a>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => openPreview(lead.id)}
                  >
                    <Eye size={14} /> Preview Mockup
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => copyPreviewLink(lead.id)}
                  >
                    <Copy size={14} /> Copy Link
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => updateStatus(lead.id, "WON")}
                  >
                    <CheckCircle2 size={14} /> Mark Won
                  </button>
                </div>
              )}
            </article>
          );
        })}
      </section>
    </div>
  );
}