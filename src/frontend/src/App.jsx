import React, { useEffect, useMemo, useState } from "react";
import { api } from "./api.js";

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

function formatDateHuman(iso) {
  if (!iso) return "—";
  const d = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

function shiftDate(iso, deltaDays) {
  const d = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(d.getTime())) return "";
  d.setDate(d.getDate() + deltaDays);
  return d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

function NotebookIllustration() {
  return (
    <svg width="144" height="110" viewBox="0 0 160 120" aria-hidden="true">
      <circle cx="84" cy="58" r="46" fill="#dfeae0" />
      <rect x="34" y="84" width="76" height="10" rx="4" fill="#d9be74" stroke="#19372f" strokeWidth="1.5" />
      <rect x="38" y="94" width="68" height="9" rx="4" fill="#246d53" stroke="#19372f" strokeWidth="1.5" />
      <rect x="52" y="28" width="48" height="58" rx="6" fill="#ffffff" stroke="#19372f" strokeWidth="1.6" />
      <line x1="63" y1="44" x2="88" y2="44" stroke="#9db4a9" strokeWidth="2.4" strokeLinecap="round" />
      <line x1="63" y1="54" x2="84" y2="54" stroke="#9db4a9" strokeWidth="2.4" strokeLinecap="round" />
      <line x1="63" y1="64" x2="78" y2="64" stroke="#c7d5ce" strokeWidth="2.4" strokeLinecap="round" />
      <rect x="52" y="34" width="5" height="9" rx="2" fill="#246d53" />
      <path d="M114 82 C112 66 124 58 134 56 C132 70 124 79 114 82 Z" fill="#246d53" />
      <path d="M112 84 C104 72 106 60 112 52 C117 62 117 74 112 84 Z" fill="#6aa085" />
      <rect x="104" y="82" width="18" height="16" rx="3" fill="#d9be74" stroke="#19372f" strokeWidth="1.4" />
      <text x="28" y="48" fill="#6b847a" fontSize="14" fontWeight="700">+</text>
      <text x="134" y="88" fill="#6b847a" fontSize="14" fontWeight="700">+</text>
    </svg>
  );
}

function StudyHoursChart({ observations }) {
  const ordered = useMemo(() => {
    return [...observations].reverse().slice(-10);
  }, [observations]);

  if (ordered.length === 0) {
    return (
      <p className="chart-caption">
        Save at least one observation to plot your reported study hours over time.
      </p>
    );
  }

  const width = 760;
  const height = 160;
  const padL = 44;
  const padR = 26;
  const padT = 26;
  const padB = 34;

  const numericValues = ordered
    .map((o) => o.study_hours_7d)
    .filter((v) => v !== null && v !== undefined);
  const maxVal = Math.max(40, ...numericValues, 10);
  const yTop = Math.ceil(maxVal / 10) * 10;

  const xPos = (idx) => {
    if (ordered.length === 1) return (padL + (width - padR)) / 2;
    return padL + (idx / (ordered.length - 1)) * (width - padL - padR);
  };
  const yPos = (val) => padT + (1 - val / yTop) * (height - padT - padB);

  const segments = [];
  let currentSeg = [];
  ordered.forEach((o, i) => {
    if (o.study_hours_7d !== null && o.study_hours_7d !== undefined) {
      currentSeg.push(`${xPos(i)},${yPos(o.study_hours_7d)}`);
    } else if (currentSeg.length > 0) {
      segments.push(currentSeg);
      currentSeg = [];
    }
  });
  if (currentSeg.length > 0) segments.push(currentSeg);

  const firstDate = formatDateHuman(ordered[0].observation_date);
  const lastDate = formatDateHuman(ordered[ordered.length - 1].observation_date);

  return (
    <>
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height: "auto" }} role="img" aria-label="Reported study hours over time">
        {[0, 0.5, 1].map((frac) => {
          const val = Math.round(yTop * frac);
          const y = yPos(val);
          return (
            <g key={frac}>
              <line x1={padL} y1={y} x2={width - padR} y2={y} stroke="#eef1ec" strokeWidth="1" />
              <text x={padL - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#687973">
                {val}h
              </text>
            </g>
          );
        })}

        {segments.map((pts, idx) => (
          <polyline
            key={idx}
            fill="none"
            stroke="#366253"
            strokeWidth="2.2"
            points={pts.join(" ")}
          />
        ))}

        {ordered.map((o, i) => {
          const x = xPos(i);
          const hasHours = o.study_hours_7d !== null && o.study_hours_7d !== undefined;
          const shortDate = new Date(`${o.observation_date}T00:00:00`).toLocaleDateString("en-GB", {
            day: "numeric",
            month: "short",
          });
          return (
            <g key={o.revision_id}>
              {hasHours ? (
                <>
                  <circle cx={x} cy={yPos(o.study_hours_7d)} r="4.5" fill="#fff" stroke="#246d53" strokeWidth="2.2" />
                  <text x={x} y={yPos(o.study_hours_7d) - 10} textAnchor="middle" fontSize="11.5" fontWeight="600" fill="#19372f">
                    {o.study_hours_7d}h
                  </text>
                </>
              ) : (
                <text x={x} y={yPos(yTop * 0.15)} textAnchor="middle" fontSize="12" fill="#806232">
                  —
                </text>
              )}
              <text x={x} y={height - 10} textAnchor="middle" fontSize="11" fill="#687973">
                {shortDate}
              </text>
            </g>
          );
        })}
      </svg>
      <p className="chart-caption">
        <strong>Observation dates:</strong> {firstDate} – {lastDate}. Hours describe reported workload only. A dash marks missing hours. No burnout score is calculated.
      </p>
    </>
  );
}

export default function App() {
  const [health, setHealth] = useState(null);
  const [account, setAccount] = useState(null);
  const [notice, setNotice] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeView, setActiveView] = useState("overview"); // overview | input | estimate | data

  // Auth form
  const [authMode, setAuthMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [authError, setAuthError] = useState("");

  // Observations & filters
  const [history, setHistory] = useState({ items: [], total_count: 0, has_more: false });
  const [filterMode, setFilterMode] = useState("all"); // all | with_hours | missing
  const [selectedObs, setSelectedObs] = useState(null);
  const [estimate, setEstimate] = useState(null);

  // Add observation form
  const [obsDate, setObsDate] = useState(todayIso());
  const [studyHours, setStudyHours] = useState("");
  const [deadlines, setDeadlines] = useState("");
  const [noticeAccepted, setNoticeAccepted] = useState(false);
  const [formError, setFormError] = useState("");
  const [formSuccess, setFormSuccess] = useState("");

  // Revision modal
  const [revTarget, setRevTarget] = useState(null);
  const [revHours, setRevHours] = useState("");
  const [revDeadlines, setRevDeadlines] = useState("");
  const [revError, setRevError] = useState("");

  // Notice modal
  const [noticeModalOpen, setNoticeModalOpen] = useState(false);

  // My Data view
  const [dataReqType, setDataReqType] = useState("export");
  const [dataScopeAck, setDataScopeAck] = useState(true);
  const [dataRequests, setDataRequests] = useState([]);
  const [dataMsg, setDataMsg] = useState("");
  const [dataErr, setDataErr] = useState("");

  async function refreshUserData() {
    const [page, reqs] = await Promise.all([
      api.listObservations(50, 0),
      api.listDataRequests().catch(() => []),
    ]);
    setHistory(page);
    setDataRequests(reqs);
    if (page.items.length > 0) {
      setSelectedObs((prev) =>
        prev ? page.items.find((i) => i.observation_id === prev.observation_id) || page.items[0] : page.items[0]
      );
    } else {
      setSelectedObs(null);
    }
  }

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [healthData, noticeData, meData] = await Promise.all([
          api.getHealth().catch(() => null),
          api.getNotice(),
          api.getMe().catch(() => null),
        ]);
        if (!active) return;
        setHealth(healthData);
        setNotice(noticeData);
        if (meData) {
          setAccount(meData);
          await refreshUserData();
        }
      } catch (err) {
        if (active) setAuthError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  async function handleAuthSubmit(e) {
    e.preventDefault();
    setAuthError("");
    try {
      if (authMode === "register") {
        await api.register({ email, password, display_name: displayName });
      }
      const user = await api.login({ email, password });
      setAccount(user);
      setPassword("");
      setEstimate(null);
      setActiveView("overview");
      await refreshUserData();
    } catch (err) {
      setAuthError(err.message);
    }
  }

  async function handleLogout() {
    await api.logout().catch(() => {});
    setAccount(null);
    setHistory({ items: [], total_count: 0, has_more: false });
    setSelectedObs(null);
    setEstimate(null);
    setDataRequests([]);
    setNoticeAccepted(false);
    setFormError("");
    setFormSuccess("");
    setActiveView("overview");
  }

  async function handleObservationSubmit(e) {
    e.preventDefault();
    setFormError("");
    setFormSuccess("");
    if (!noticeAccepted || !notice) {
      setFormError("Please confirm the voluntary non-diagnostic notice before saving.");
      return;
    }
    const payload = {
      schema_version: "1.0",
      notice_version: notice.notice_version,
      observation_date: obsDate,
      study_hours_7d: studyHours.trim() === "" ? null : Number(studyHours),
      deadlines_14d: deadlines.trim() === "" ? null : Number(deadlines),
    };
    const key =
      typeof crypto !== "undefined" && crypto.randomUUID
        ? crypto.randomUUID()
        : `obs-${Date.now()}`;
    try {
      const saved = await api.createObservation(payload, key);
      setFormSuccess(`Observation saved for ${formatDateHuman(saved.observation_date)} (rev ${saved.revision_number}).`);
      setStudyHours("");
      setDeadlines("");
      await refreshUserData();
      setSelectedObs(saved);
      setActiveView("overview");
    } catch (err) {
      setFormError(err.message);
    }
  }

  async function handleOpenEstimate(obs) {
    setSelectedObs(obs);
    setActiveView("estimate");
    if (!obs) return;
    try {
      const est = await api.requestEstimate(obs.observation_id);
      setEstimate(est);
    } catch (err) {
      setEstimate(null);
    }
  }

  async function handleRevisionSubmit(e) {
    e.preventDefault();
    if (!revTarget || !notice) return;
    setRevError("");
    try {
      await api.createRevision(revTarget.observation_id, {
        schema_version: "1.0",
        notice_version: notice.notice_version,
        observation_date: revTarget.observation_date,
        study_hours_7d: revHours.trim() === "" ? null : Number(revHours),
        deadlines_14d: revDeadlines.trim() === "" ? null : Number(revDeadlines),
      });
      setRevTarget(null);
      await refreshUserData();
    } catch (err) {
      setRevError(err.message);
    }
  }

  async function handleDataRequestSubmit(e) {
    e.preventDefault();
    setDataErr("");
    setDataMsg("");
    try {
      const created = await api.createDataRequest({
        request_type: dataReqType,
        acknowledged_scope: dataScopeAck,
      });
      setDataMsg(`Recorded ${created.request_type} request (${created.status}) in PostgreSQL.`);
      const reqs = await api.listDataRequests();
      setDataRequests(reqs);
    } catch (err) {
      setDataErr(err.message);
    }
  }

  const filteredItems = useMemo(() => {
    if (filterMode === "with_hours") {
      return history.items.filter((i) => i.study_hours_7d !== null);
    }
    if (filterMode === "missing") {
      return history.items.filter((i) => i.study_hours_7d === null || i.deadlines_14d === null);
    }
    return history.items;
  }, [history.items, filterMode]);

  const latestObs = history.items[0] || null;
  const viewNames = {
    overview: "Overview",
    input: "Add observation",
    estimate: "Estimate",
    data: "My data",
  };

  if (loading) {
    return (
      <div>
        <div className="status-banner">
          <span className="status-dot" />
          <strong>Academic Risk Platform</strong>
          <span className="muted-banner">Connecting to FastAPI &amp; PostgreSQL RLS backend…</span>
        </div>
        <div className="auth-wrap">
          <p role="status">Loading workspace…</p>
        </div>
      </div>
    );
  }

  const topBanner = (
    <div className="status-banner">
      <span className="status-dot" />
      <strong>Live PostgreSQL RLS Workspace</strong>
      <span className="muted-banner">
        {health
          ? `Role: ${health.database_role} · Forced RLS: ${health.rls_enforced ? "active" : "off"} · Model: unavailable (synthetic data only)`
          : "Use synthetic values only · Connected to FastAPI backend"}
      </span>
    </div>
  );

  if (!account) {
    return (
      <div>
        {topBanner}
        <main className="auth-wrap">
          <div className="auth-grid">
            <section className="card card-mint" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
              <div>
                <div className="brand" style={{ padding: 0, marginBottom: 24 }}>
                  <div className="brand-mark">
                    ar<span>.</span>
                  </div>
                  <div>
                    <strong>Academic</strong>
                    <span>Risk Platform</span>
                  </div>
                </div>
                <p className="kicker-label">Personal workload history</p>
                <h1 style={{ fontSize: 32, marginBottom: 12 }}>Your week, in context.</h1>
                <p style={{ marginBottom: 18 }}>
                  Record weekly study hours and known upcoming deadlines in your own isolated account. Blank fields stay <strong>Not provided</strong>, never zero.
                </p>
                <ul className="side-list">
                  <li>Protected by Argon2id + HttpOnly cookie sessions (ADR-005).</li>
                  <li>Isolated per student with Forced PostgreSQL RLS (ADR-006).</li>
                  <li>Non-diagnostic: no prediction model is currently enabled.</li>
                </ul>
              </div>
              <div style={{ marginTop: 22 }}>
                <NotebookIllustration />
              </div>
            </section>

            <section className="card" aria-label="Sign in or register">
              <div className="auth-tabs">
                <button
                  type="button"
                  className={`tab-btn ${authMode === "login" ? "active" : ""}`}
                  onClick={() => {
                    setAuthMode("login");
                    setAuthError("");
                  }}
                >
                  Sign in
                </button>
                <button
                  type="button"
                  className={`tab-btn ${authMode === "register" ? "active" : ""}`}
                  onClick={() => {
                    setAuthMode("register");
                    setAuthError("");
                  }}
                >
                  Create synthetic account
                </button>
              </div>
              <form onSubmit={handleAuthSubmit}>
                {authMode === "register" && (
                  <div className="field">
                    <label htmlFor="displayName">Display name</label>
                    <input
                      id="displayName"
                      className="input-box"
                      type="text"
                      required
                      value={displayName}
                      onChange={(e) => setDisplayName(e.target.value)}
                      placeholder="Student A (Synthetic)"
                    />
                  </div>
                )}
                <div className="field">
                  <label htmlFor="email">Email</label>
                  <input
                    id="email"
                    className="input-box"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="student@stu.example.edu"
                  />
                </div>
                <div className="field">
                  <label htmlFor="password">Password (min 10 characters)</label>
                  <input
                    id="password"
                    className="input-box"
                    type="password"
                    required
                    minLength={10}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                  />
                </div>
                {authError && (
                  <div className="alert-error" role="alert">
                    {authError}
                  </div>
                )}
                <button type="submit" className="btn-primary" style={{ width: "100%" }}>
                  {authMode === "register" ? "Create account & sign in →" : "Sign in →"}
                </button>
              </form>
            </section>
          </div>
        </main>
      </div>
    );
  }

  return (
    <div>
      {topBanner}
      <div className="app-shell">
        <aside className="sidebar">
          <div className="brand">
            <div className="brand-mark">
              ar<span>.</span>
            </div>
            <div>
              <strong>Academic</strong>
              <span>Risk Platform</span>
            </div>
          </div>

          <div className="nav-heading">Your workspace</div>
          <nav className="main-nav" aria-label="Primary workspace navigation">
            <button
              type="button"
              className={`nav-btn ${activeView === "overview" ? "active" : ""}`}
              onClick={() => setActiveView("overview")}
            >
              <span>📊</span> Overview &amp; history
            </button>
            <button
              type="button"
              className={`nav-btn ${activeView === "input" ? "active" : ""}`}
              onClick={() => {
                setFormError("");
                setFormSuccess("");
                setActiveView("input");
              }}
            >
              <span>⊕</span> Add observation
            </button>
            <button
              type="button"
              className={`nav-btn ${activeView === "estimate" ? "active" : ""}`}
              onClick={() => handleOpenEstimate(selectedObs || latestObs)}
            >
              <span>ⓘ</span> Estimate &amp; explanation
            </button>
            <button
              type="button"
              className={`nav-btn ${activeView === "data" ? "active" : ""}`}
              onClick={() => {
                setDataErr("");
                setDataMsg("");
                setActiveView("data");
              }}
            >
              <span>🛡</span> My data
            </button>
          </nav>

          <div className="sidebar-context">
            <div className="kicker">A little context</div>
            <p className="quote">Keep a clear record of your study workload, one observation at a time.</p>
            <p className="small-note">Student-facing research application · PostgreSQL Forced RLS active</p>
          </div>

          <div className="sidebar-footer">
            <button type="button" className="signout-btn" onClick={handleLogout}>
              ↺ Sign out
            </button>
          </div>
        </aside>

        <div className="workspace-col">
          <header className="topbar">
            <div className="breadcrumb">
              <span>Workspace</span>
              <span>/</span>
              <strong>{viewNames[activeView]}</strong>
            </div>
            <div className="user-pill">
              <button type="button" className="btn-link" onClick={() => setNoticeModalOpen(true)}>
                Notice v{notice?.notice_version || "2026-12-v1"}
              </button>
              <span className="avatar" aria-hidden="true">
                {(account.display_name || "S").slice(0, 1).toUpperCase()}
              </span>
              <span>{account.display_name}</span>
            </div>
          </header>

          <main className="main-content">
            {/* VIEW 1: OVERVIEW & HISTORY */}
            {activeView === "overview" && (
              <>
                <section className="hero-card">
                  <div>
                    <div className="kicker-label">Your study rhythm</div>
                    <h1>Your week, in context.</h1>
                    <p>A simple record of your workload and upcoming submissions.</p>
                    <button type="button" className="btn-primary" onClick={() => setActiveView("input")}>
                      + Add observation
                    </button>
                  </div>
                  <NotebookIllustration />
                </section>

                {formSuccess && (
                  <div className="alert-success" role="status">
                    {formSuccess}
                  </div>
                )}

                <section className="kpi-grid" aria-label="Latest workload summary">
                  <div className="kpi-card">
                    <div className="kpi-top">
                      <span className="kicker-label" style={{ margin: 0 }}>Latest study time</span>
                      <span className="kpi-icon green">◷</span>
                    </div>
                    <div className="kpi-value">
                      {latestObs
                        ? latestObs.study_hours_7d !== null
                          ? (
                            <>
                              {latestObs.study_hours_7d}
                              <span>hours</span>
                            </>
                          )
                          : "Not provided"
                        : "—"}
                    </div>
                    <div className="kpi-sub">Reported for the past 7 days</div>
                  </div>

                  <div className="kpi-card">
                    <div className="kpi-top">
                      <span className="kicker-label" style={{ margin: 0 }}>Known deadlines</span>
                      <span className="kpi-icon warm">▦</span>
                    </div>
                    <div className="kpi-value">
                      {latestObs
                        ? latestObs.deadlines_14d !== null
                          ? (
                            <>
                              {latestObs.deadlines_14d}
                              <span>submissions</span>
                            </>
                          )
                          : "Not provided"
                        : "—"}
                    </div>
                    <div className="kpi-sub">Already announced, next 14 days</div>
                  </div>

                  <div className="kpi-card kpi-mint">
                    <div className="kpi-top">
                      <span className="kicker-label" style={{ margin: 0 }}>Estimate availability</span>
                    </div>
                    <div style={{ fontSize: 15, fontWeight: 650, color: "#806232", marginBottom: 4 }}>
                      • Not available yet
                    </div>
                    <div className="kpi-sub" style={{ marginBottom: 10 }}>
                      Your observation history is still available.
                    </div>
                    <button
                      type="button"
                      className="btn-link"
                      onClick={() => handleOpenEstimate(latestObs)}
                    >
                      Understand this state ↗
                    </button>
                  </div>
                </section>

                <section className="card chart-card">
                  <div className="chart-header">
                    <div>
                      <div className="kicker-label" style={{ marginBottom: 4 }}>Over time</div>
                      <h2>Reported study hours</h2>
                    </div>
                    <span className="pill">Owned PostgreSQL records</span>
                  </div>
                  <StudyHoursChart observations={history.items} />
                </section>

                <section className="card">
                  <div className="table-header">
                    <h2>Your observations ({history.total_count})</h2>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <label htmlFor="filterSelect" style={{ fontSize: 13, color: "var(--muted)" }}>
                        Show
                      </label>
                      <select
                        id="filterSelect"
                        className="filter-select"
                        value={filterMode}
                        onChange={(e) => setFilterMode(e.target.value)}
                      >
                        <option value="all">All observations</option>
                        <option value="with_hours">With reported study hours</option>
                        <option value="missing">With missing values</option>
                      </select>
                    </div>
                  </div>

                  {filteredItems.length === 0 ? (
                    <p style={{ color: "var(--muted)", fontSize: 14 }}>
                      {history.total_count === 0
                        ? "No workload observations saved yet. Use '+ Add observation' to record your first entry."
                        : "No observations match the selected filter."}
                    </p>
                  ) : (
                    <div className="table-wrap">
                      <table className="obs-table">
                        <thead>
                          <tr>
                            <th>Reference date</th>
                            <th>Study hours (Past 7 days)</th>
                            <th>Known deadlines (Next 14 days)</th>
                            <th style={{ textAlign: "right" }}>Actions</th>
                          </tr>
                        </thead>
                        <tbody>
                          {filteredItems.map((item) => (
                            <tr key={item.revision_id}>
                              <td>
                                <strong>{formatDateHuman(item.observation_date)}</strong>
                                <span className="obs-sub">
                                  Revision v{item.revision_number} · Notice {item.notice_version}
                                </span>
                              </td>
                              <td>
                                {item.study_hours_7d === null
                                  ? <span style={{ color: "var(--muted)" }}>Not provided</span>
                                  : `${item.study_hours_7d} h`}
                              </td>
                              <td>
                                {item.deadlines_14d === null
                                  ? <span style={{ color: "var(--muted)" }}>Not provided</span>
                                  : item.deadlines_14d}
                              </td>
                              <td>
                                <div className="row-actions">
                                  <button
                                    type="button"
                                    className="btn-link"
                                    style={{ color: "var(--muted)", fontWeight: 550 }}
                                    onClick={() => {
                                      setRevTarget(item);
                                      setRevHours(item.study_hours_7d ?? "");
                                      setRevDeadlines(item.deadlines_14d ?? "");
                                      setRevError("");
                                    }}
                                  >
                                    Revise
                                  </button>
                                  <button
                                    type="button"
                                    className="btn-link"
                                    onClick={() => handleOpenEstimate(item)}
                                  >
                                    View result ↗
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
              </>
            )}

            {/* VIEW 2: ADD OBSERVATION */}
            {activeView === "input" && (
              <>
                <div className="page-header">
                  <div>
                    <div className="kicker-label">A moment to check in</div>
                    <h1>Add an observation.</h1>
                    <p className="page-sub">Record a little context about your study time and known deadlines.</p>
                  </div>
                  <span className="pill">PostgreSQL RLS · Idempotent save</span>
                </div>

                <div className="two-col">
                  <form className="card" onSubmit={handleObservationSubmit}>
                    <div className="step-head">
                      <span className="step-num">01</span>
                      <div>
                        <h3>Choose your reference date</h3>
                        <p className="field-help" style={{ margin: 0 }}>The reporting periods below follow this date.</p>
                      </div>
                    </div>

                    <div className="field">
                      <label htmlFor="obsDate">
                        Observation date <span className="req">Required</span>
                      </label>
                      <input
                        id="obsDate"
                        className="input-box"
                        type="date"
                        required
                        value={obsDate}
                        onChange={(e) => setObsDate(e.target.value)}
                      />
                      <p className="field-help">The date this workload observation refers to.</p>
                    </div>

                    <hr className="step-divider" />

                    <div className="step-head">
                      <span className="step-num">02</span>
                      <div>
                        <h3>Add the workload details</h3>
                        <p className="field-help" style={{ margin: 0 }}>Add what you know. Leave unknown values blank.</p>
                      </div>
                    </div>

                    <div className="field">
                      <label htmlFor="studyHours">Study hours in the past 7 days</label>
                      <div className="input-with-unit">
                        <input
                          id="studyHours"
                          className="input-box"
                          type="number"
                          step="0.25"
                          min="0"
                          max="168"
                          value={studyHours}
                          onChange={(e) => setStudyHours(e.target.value)}
                          placeholder="Leave blank if unknown"
                        />
                        <span className="unit-tag">hours</span>
                      </div>
                      {obsDate && (
                        <div className="window-pill">
                          {shiftDate(obsDate, -6)} – {formatDateHuman(obsDate)}
                        </div>
                      )}
                      <p className="field-help">
                        Include taught sessions and independent study. Count each hour once. Range: 0–168 hours. Blank is stored as Not provided, never 0.
                      </p>
                    </div>

                    <div className="field">
                      <label htmlFor="deadlines">Known submission deadlines in the next 14 days</label>
                      <div className="input-with-unit">
                        <input
                          id="deadlines"
                          className="input-box"
                          type="number"
                          step="1"
                          min="0"
                          max="100"
                          value={deadlines}
                          onChange={(e) => setDeadlines(e.target.value)}
                          placeholder="Leave blank if unknown"
                        />
                        <span className="unit-tag">submissions</span>
                      </div>
                      {obsDate && (
                        <div className="window-pill">
                          {shiftDate(obsDate, 1)} – {shiftDate(obsDate, 14)}
                        </div>
                      )}
                      <p className="field-help">
                        Count mandatory submissions already announced by the observation date. Whole numbers 0–100.
                      </p>
                    </div>

                    <label className="notice-check-box">
                      <input
                        type="checkbox"
                        checked={noticeAccepted}
                        onChange={(e) => setNoticeAccepted(e.target.checked)}
                      />
                      <span>
                        <strong>
                          I acknowledge notice version {notice?.notice_version || "2026-12-v1"} (voluntary, non-diagnostic).
                        </strong>
                        <small>
                          Saves one owned observation in PostgreSQL under your account's RLS policy.
                        </small>
                      </span>
                    </label>

                    {formError && (
                      <div className="alert-error" role="alert">
                        {formError}
                      </div>
                    )}

                    <div className="form-actions">
                      <button type="submit" className="btn-primary">
                        Save observation →
                      </button>
                      <button
                        type="button"
                        className="btn-secondary"
                        onClick={() => {
                          setStudyHours("");
                          setDeadlines("");
                          setFormError("");
                          setActiveView("overview");
                        }}
                      >
                        Cancel
                      </button>
                    </div>
                  </form>

                  <aside className="card card-mint">
                    <div style={{ display: "flex", justifyContent: "center", marginBottom: 18 }}>
                      <NotebookIllustration />
                    </div>
                    <div className="kicker-label">Before you start</div>
                    <h2 style={{ marginBottom: 10 }}>A record you can return to.</h2>
                    <p style={{ fontSize: 13.5, marginBottom: 12 }}>
                      The purpose is to make your workload easier to review over time.
                    </p>
                    <ul className="side-list">
                      <li>You choose whether to add an observation.</li>
                      <li>Leave a value blank when it is not known.</li>
                      <li>Study hours and deadlines do not establish a burnout diagnosis.</li>
                      <li>Corrections append a new revision without overwriting earlier records.</li>
                    </ul>
                  </aside>
                </div>
              </>
            )}

            {/* VIEW 3: ESTIMATE & EXPLANATION */}
            {activeView === "estimate" && (
              <>
                <div className="page-header">
                  <div>
                    <div className="kicker-label">Meaning &amp; limits</div>
                    <h1>Understand the result.</h1>
                    <p className="page-sub">See what is available and what an estimate would need to explain.</p>
                  </div>
                  <span className="pill pill-warm">Live API state: model_unavailable</span>
                </div>

                <div className="two-col" style={{ marginBottom: 22 }}>
                  <section className="card">
                    <div className="kpi-icon warm" style={{ width: 44, height: 44, marginBottom: 16 }}>
                      📈
                    </div>
                    <span className="pill pill-warm" style={{ marginBottom: 12 }}>
                      {estimate?.result_state || "model_unavailable"}
                    </span>
                    <h2 style={{ fontSize: 26, marginBottom: 10 }}>No prediction model is connected.</h2>
                    <p style={{ fontSize: 14.5 }}>
                      {estimate?.message ||
                        "No evaluated predictive model is currently enabled. Adding more observations will not enable a prediction until an evaluated model passes the O2/O4 research gates."}
                    </p>
                    <div className="warm-callout">
                      <strong>An unavailable estimate does not mean low risk or zero risk.</strong> No numeric score (<code>numeric_score: null</code>) or feature contribution has been generated.
                    </div>
                    <div className="form-actions">
                      <button type="button" className="btn-primary" onClick={() => setActiveView("overview")}>
                        Back to your history
                      </button>
                      <button type="button" className="btn-link" onClick={() => setActiveView("input")}>
                        Add an observation →
                      </button>
                    </div>
                  </section>

                  <aside className="card">
                    <div className="kicker-label">Observation context</div>
                    <h2 style={{ marginBottom: 14 }}>Your selected record</h2>
                    {selectedObs ? (
                      <>
                        <div className="context-row">
                          <div className="lbl">Reference date</div>
                          <div className="val">{formatDateHuman(selectedObs.observation_date)}</div>
                        </div>
                        <div className="context-row">
                          <div className="lbl">Study hours · past 7 days</div>
                          <div className="val">
                            {selectedObs.study_hours_7d === null ? "Not provided" : `${selectedObs.study_hours_7d} hours`}
                          </div>
                        </div>
                        <div className="context-row">
                          <div className="lbl">Known deadlines · next 14 days</div>
                          <div className="val">
                            {selectedObs.deadlines_14d === null ? "Not provided" : `${selectedObs.deadlines_14d} submissions`}
                          </div>
                        </div>
                        <div className="context-row">
                          <div className="lbl">Provenance</div>
                          <div className="val" style={{ fontSize: 13 }}>
                            Revision v{selectedObs.revision_number} · Notice {selectedObs.notice_version}
                          </div>
                        </div>
                        <p className="field-help" style={{ marginTop: 12 }}>
                          These values are shown as context. They are not being passed to a predictive model.
                        </p>
                      </>
                    ) : (
                      <p className="field-help">No observation selected yet. Save an observation first to inspect its context.</p>
                    )}
                  </aside>
                </div>

                <section className="card">
                  <div className="kicker-label">When an estimate becomes available</div>
                  <h2>A useful explanation should tell you...</h2>
                  <div className="explain-grid">
                    <div>
                      <div className="kpi-icon green" style={{ marginBottom: 10 }}>▦</div>
                      <h3>What it describes</h3>
                      <p className="field-help">
                        The outcome construct, whether it is a current assessment or a forecast, and the exact horizon window.
                      </p>
                    </div>
                    <div>
                      <div className="kpi-icon green" style={{ marginBottom: 10 }}>📈</div>
                      <h3>What informed it</h3>
                      <p className="field-help">
                        The immutable input snapshot and, where supported, how the evaluated model used each feature.
                      </p>
                    </div>
                    <div>
                      <div className="kpi-icon green" style={{ marginBottom: 10 }}>ⓘ</div>
                      <h3>Where its limits are</h3>
                      <p className="field-help">
                        Uncertainty and applicable limitations. Feature attributions never establish causes or medical diagnoses.
                      </p>
                    </div>
                  </div>
                </section>
              </>
            )}

            {/* VIEW 4: MY DATA */}
            {activeView === "data" && (
              <>
                <div className="page-header">
                  <div>
                    <div className="kicker-label">Your records</div>
                    <h1>Stay in control of your data.</h1>
                    <p className="page-sub">Submit and track export or deletion requests under your account's RLS scope.</p>
                  </div>
                  <span className="pill">PostgreSQL RLS · Pending ≠ Completed</span>
                </div>

                <div className="two-col">
                  <form className="card" onSubmit={handleDataRequestSubmit}>
                    <h2 style={{ marginBottom: 16 }}>Choose a request</h2>

                    <label className={`radio-card ${dataReqType === "export" ? "selected" : ""}`}>
                      <div className="radio-left">
                        <input
                          type="radio"
                          name="dataReqType"
                          checked={dataReqType === "export"}
                          onChange={() => setDataReqType("export")}
                        />
                        <div>
                          <strong>Export my records</strong>
                          <p className="field-help" style={{ margin: "2px 0 0" }}>
                            Request a copy of your observations and associated estimate records.
                          </p>
                        </div>
                      </div>
                      <span aria-hidden="true">⬇</span>
                    </label>

                    <label className={`radio-card ${dataReqType === "deletion" ? "selected" : ""}`}>
                      <div className="radio-left">
                        <input
                          type="radio"
                          name="dataReqType"
                          checked={dataReqType === "deletion"}
                          onChange={() => setDataReqType("deletion")}
                        />
                        <div>
                          <strong>Delete my records</strong>
                          <p className="field-help" style={{ margin: "2px 0 0" }}>
                            Request removal within a clearly defined ownership scope.
                          </p>
                        </div>
                      </div>
                      <span aria-hidden="true">🗑</span>
                    </label>

                    <div className="scope-box">
                      <div className="kicker-label" style={{ marginBottom: 4 }}>Request scope</div>
                      <p style={{ fontSize: 13 }}>
                        {dataReqType === "export"
                          ? "Your observations, revisions, and associated estimate records. Export packaging and expiring owner-only downloads complete in Week 7 (CAP-06)."
                          : "Your observations, revisions, snapshots, and associated estimates. Accepted (pending) does not mean deletion has completed."}
                      </p>
                    </div>

                    <label className="notice-check-box" style={{ marginTop: 12 }}>
                      <input
                        type="checkbox"
                        checked={dataScopeAck}
                        onChange={(e) => setDataScopeAck(e.target.checked)}
                      />
                      <span>
                        <strong>I understand that submitting registers a pending request.</strong>
                        <small>Pending and completed are kept strictly separate per FR-006.</small>
                      </span>
                    </label>

                    {dataErr && (
                      <div className="alert-error" role="alert">
                        {dataErr}
                      </div>
                    )}
                    {dataMsg && (
                      <div className="alert-success" role="status">
                        {dataMsg}
                      </div>
                    )}

                    <button type="submit" className="btn-primary">
                      {dataReqType === "export" ? "Submit export request →" : "Submit deletion request →"}
                    </button>
                  </form>

                  <aside className="card">
                    <div className="kicker-label">Request status</div>
                    <div className="kpi-icon warm" style={{ width: 42, height: 42, margin: "10px 0 14px" }}>
                      ◷
                    </div>
                    {dataRequests.length === 0 ? (
                      <>
                        <h2 style={{ marginBottom: 8 }}>No requests submitted yet</h2>
                        <p className="field-help">
                          Submitted requests are stored in PostgreSQL under your account's Forced RLS policy and remain <strong>pending</strong> until fulfilled.
                        </p>
                      </>
                    ) : (
                      <div>
                        <h2 style={{ marginBottom: 10 }}>Your recorded requests ({dataRequests.length})</h2>
                        {dataRequests.slice(0, 5).map((r) => (
                          <div className="context-row" key={r.request_id}>
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                              <strong style={{ textTransform: "capitalize" }}>{r.request_type} request</strong>
                              <span className="pill pill-warm">{r.status}</span>
                            </div>
                            <p className="field-help" style={{ marginTop: 4 }}>{r.scope_summary}</p>
                            <p className="field-help" style={{ fontSize: 11 }}>
                              ID: {r.request_id.slice(0, 8)}… · {new Date(r.created_at).toLocaleString()}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </aside>
                </div>
              </>
            )}
          </main>

          <footer className="workspace-footer">
            <span>Academic Risk Platform · SE-2423</span>
            <span>PostgreSQL Forced RLS · Synthetic records only</span>
          </footer>
        </div>
      </div>

      {/* Reopenable Notice Modal (FR-001) */}
      {noticeModalOpen && notice && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Purpose and non-diagnostic notice">
          <div className="modal-card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <span className="pill pill-mint">Notice v{notice.notice_version}</span>
              <button type="button" className="btn-link" onClick={() => setNoticeModalOpen(false)}>
                Close ✕
              </button>
            </div>
            <h2 style={{ marginBottom: 10 }}>{notice.title}</h2>
            <p style={{ fontSize: 14, marginBottom: 12 }}>{notice.summary}</p>
            <div className="warm-callout" style={{ margin: "12px 0" }}>
              <strong>Non-diagnostic boundary:</strong> {notice.non_diagnostic_statement}
            </div>
            <ul className="side-list" style={{ marginBottom: 14 }}>
              {notice.collected_fields.map((f) => (
                <li key={f}>{f}</li>
              ))}
            </ul>
            <p className="field-help">{notice.voluntary_participation}</p>
          </div>
        </div>
      )}

      {/* Append-Only Revision Modal (NFR-003) */}
      {revTarget && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Revise observation">
          <form className="modal-card" onSubmit={handleRevisionSubmit}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <span className="pill pill-mint">Append revision v{revTarget.revision_number + 1}</span>
              <button type="button" className="btn-link" onClick={() => setRevTarget(null)}>
                Close ✕
              </button>
            </div>
            <h2 style={{ marginBottom: 6 }}>Revise {formatDateHuman(revTarget.observation_date)}</h2>
            <p className="field-help" style={{ marginBottom: 16 }}>
              Creates a new immutable revision without altering revision v{revTarget.revision_number} in PostgreSQL.
            </p>
            <div className="field">
              <label htmlFor="revHours">Study hours (past 7 days, optional)</label>
              <input
                id="revHours"
                className="input-box"
                type="number"
                step="0.25"
                min="0"
                max="168"
                value={revHours}
                onChange={(e) => setRevHours(e.target.value)}
                placeholder="Not provided"
              />
            </div>
            <div className="field">
              <label htmlFor="revDeadlines">Known deadlines (next 14 days, optional)</label>
              <input
                id="revDeadlines"
                className="input-box"
                type="number"
                step="1"
                min="0"
                max="100"
                value={revDeadlines}
                onChange={(e) => setRevDeadlines(e.target.value)}
                placeholder="Not provided"
              />
            </div>
            {revError && (
              <div className="alert-error" role="alert">
                {revError}
              </div>
            )}
            <div className="form-actions">
              <button type="submit" className="btn-primary">
                Save revision v{revTarget.revision_number + 1} →
              </button>
              <button type="button" className="btn-secondary" onClick={() => setRevTarget(null)}>
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
