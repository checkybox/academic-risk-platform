import React, { useEffect, useState } from "react";
import { api } from "./api.js";

function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

export default function App() {
  const [account, setAccount] = useState(null);
  const [notice, setNotice] = useState(null);
  const [noticeOpen, setNoticeOpen] = useState(false);
  const [noticeAccepted, setNoticeAccepted] = useState(false);

  // Auth form state
  const [authMode, setAuthMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [authError, setAuthError] = useState("");

  // Observation form state
  const [obsDate, setObsDate] = useState(todayIso());
  const [studyHours, setStudyHours] = useState("");
  const [deadlines, setDeadlines] = useState("");
  const [formError, setFormError] = useState("");
  const [formSuccess, setFormSuccess] = useState("");

  // History & estimate state
  const [history, setHistory] = useState(null);
  const [offset, setOffset] = useState(0);
  const [estimate, setEstimate] = useState(null);
  const [loading, setLoading] = useState(true);
  const limit = 5;

  async function refreshHistory(nextOffset = 0) {
    const page = await api.listObservations(limit, nextOffset);
    setHistory(page);
    setOffset(nextOffset);
  }

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [noticeData, meData] = await Promise.all([
          api.getNotice(),
          api.getMe().catch(() => null),
        ]);
        if (!active) return;
        setNotice(noticeData);
        if (meData) {
          setAccount(meData);
          await refreshHistory(0);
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
      await refreshHistory(0);
    } catch (err) {
      setAuthError(err.message);
    }
  }

  async function handleLogout() {
    await api.logout().catch(() => {});
    // Clear all user-specific client state on sign-out (NFR-006 / SC-05)
    setAccount(null);
    setHistory(null);
    setEstimate(null);
    setNoticeAccepted(false);
    setFormSuccess("");
    setFormError("");
    setOffset(0);
  }

  async function handleObservationSubmit(e) {
    e.preventDefault();
    setFormError("");
    setFormSuccess("");
    if (!noticeAccepted || !notice) {
      setFormError("Please read and acknowledge the purpose and non-diagnostic notice before saving.");
      setNoticeOpen(true);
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
      setFormSuccess(`Saved observation (${saved.observation_date}, rev ${saved.revision_number}).`);
      setStudyHours("");
      setDeadlines("");
      await refreshHistory(0);
    } catch (err) {
      setFormError(err.message);
    }
  }

  async function handleCheckEstimate(observationId) {
    setFormError("");
    try {
      const res = await api.requestEstimate(observationId);
      setEstimate(res);
    } catch (err) {
      setFormError(err.message);
    }
  }

  if (loading) {
    return (
      <main className="container">
        <p role="status">Loading Academic Risk Platform…</p>
      </main>
    );
  }

  return (
    <main className="container">
      <header className="top-bar">
        <div>
          <h1>Academic Risk Platform</h1>
          <p className="subtitle">
            Personal workload tracking · Thin End-to-End Slice (FastAPI + PostgreSQL RLS)
          </p>
        </div>
        <div className="top-actions">
          <button type="button" className="btn-secondary" onClick={() => setNoticeOpen((v) => !v)}>
            {noticeOpen ? "Hide Notice" : "Purpose & Limits Notice"}
          </button>
          {account && (
            <button type="button" className="btn-secondary" onClick={handleLogout}>
              Sign out ({account.display_name})
            </button>
          )}
        </div>
      </header>

      {noticeOpen && notice && (
        <section className="card notice-card" aria-label="Purpose and non-diagnostic notice">
          <h2>
            {notice.title} <span className="badge">v{notice.notice_version}</span>
          </h2>
          <p>{notice.summary}</p>
          <p className="warning-box">
            <strong>Non-diagnostic boundary:</strong> {notice.non_diagnostic_statement}
          </p>
          <ul>
            {notice.collected_fields.map((field) => (
              <li key={field}>{field}</li>
            ))}
          </ul>
          <p>{notice.voluntary_participation}</p>
        </section>
      )}

      {!account ? (
        <section className="card" aria-label="Authentication">
          <div className="tab-row">
            <button
              type="button"
              className={authMode === "login" ? "btn-primary" : "btn-secondary"}
              onClick={() => {
                setAuthMode("login");
                setAuthError("");
              }}
            >
              Sign in
            </button>
            <button
              type="button"
              className={authMode === "register" ? "btn-primary" : "btn-secondary"}
              onClick={() => {
                setAuthMode("register");
                setAuthError("");
              }}
            >
              Create synthetic account
            </button>
          </div>
          <form onSubmit={handleAuthSubmit} className="stack">
            {authMode === "register" && (
              <label>
                Display name
                <input
                  type="text"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Student A (Synthetic)"
                />
              </label>
            )}
            <label>
              Email
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="student@example.edu"
              />
            </label>
            <label>
              Password (min 10 characters)
              <input
                type="password"
                required
                minLength={10}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
            {authError && (
              <p className="error-text" role="alert">
                {authError}
              </p>
            )}
            <button type="submit" className="btn-primary">
              {authMode === "register" ? "Register & Sign in" : "Sign in"}
            </button>
          </form>
        </section>
      ) : (
        <div className="grid">
          <section className="card" aria-label="Record workload observation">
            <h2>New Workload Observation</h2>
            <p className="hint">
              Leave optional fields blank if unknown — blank is saved as <strong>Not provided</strong>,
              never 0.
            </p>
            <form onSubmit={handleObservationSubmit} className="stack">
              <label>
                Observation date
                <input
                  type="date"
                  required
                  value={obsDate}
                  onChange={(e) => setObsDate(e.target.value)}
                />
              </label>
              <label>
                Past-7-day study hours (optional, 0–168)
                <input
                  type="number"
                  step="0.25"
                  min="0"
                  max="168"
                  value={studyHours}
                  onChange={(e) => setStudyHours(e.target.value)}
                  placeholder="Not provided"
                />
              </label>
              <label>
                Next-14-day known deadlines (optional, 0–100 whole number)
                <input
                  type="number"
                  step="1"
                  min="0"
                  max="100"
                  value={deadlines}
                  onChange={(e) => setDeadlines(e.target.value)}
                  placeholder="Not provided"
                />
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  checked={noticeAccepted}
                  onChange={(e) => setNoticeAccepted(e.target.checked)}
                />
                <span>
                  I acknowledge notice version{" "}
                  <code>{notice ? notice.notice_version : "2026-12-v1"}</code> (voluntary,
                  non-diagnostic).
                </span>
              </label>
              {formError && (
                <p className="error-text" role="alert">
                  {formError}
                </p>
              )}
              {formSuccess && (
                <p className="success-text" role="status">
                  {formSuccess}
                </p>
              )}
              <div className="row">
                <button type="submit" className="btn-primary">
                  Save Observation
                </button>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => {
                    setStudyHours("");
                    setDeadlines("");
                    setFormError("");
                    setFormSuccess("Cancelled without saving.");
                  }}
                >
                  Cancel
                </button>
              </div>
            </form>
          </section>

          <section className="card" aria-label="Personal workload history">
            <h2>Personal History ({history ? history.total_count : 0})</h2>
            {!history || history.items.length === 0 ? (
              <p className="hint">
                {history?.empty_state_message || "No observations recorded yet."}
              </p>
            ) : (
              <>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Study hrs (7d)</th>
                        <th>Deadlines (14d)</th>
                        <th>Rev</th>
                        <th>Estimate</th>
                      </tr>
                    </thead>
                    <tbody>
                      {history.items.map((item) => (
                        <tr key={item.revision_id}>
                          <td>{item.observation_date}</td>
                          <td>
                            {item.study_hours_7d === null
                              ? "Not provided"
                              : `${item.study_hours_7d} h`}
                          </td>
                          <td>
                            {item.deadlines_14d === null ? "Not provided" : item.deadlines_14d}
                          </td>
                          <td>v{item.revision_number}</td>
                          <td>
                            <button
                              type="button"
                              className="btn-small"
                              onClick={() => handleCheckEstimate(item.observation_id)}
                            >
                              Check state
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="row pagination">
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={offset === 0}
                    onClick={() => refreshHistory(Math.max(0, offset - limit))}
                  >
                    Previous
                  </button>
                  <span>
                    Showing {offset + 1}–{offset + history.items.length} of {history.total_count}
                  </span>
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={!history.has_more}
                    onClick={() => refreshHistory(offset + limit)}
                  >
                    Next
                  </button>
                </div>
              </>
            )}

            {estimate && (
              <div className="estimate-box" role="region" aria-label="Estimate availability status">
                <h3>
                  Estimate status: <span className="badge">{estimate.result_state}</span>
                </h3>
                <p>{estimate.message}</p>
                <p className="hint">
                  Numeric score: <strong>{estimate.numeric_score ?? "None (not computed)"}</strong> ·
                  Explanation: <strong>{estimate.explanation_state}</strong>
                </p>
                <p className="hint">{estimate.non_diagnostic_disclaimer}</p>
              </div>
            )}
          </section>
        </div>
      )}
    </main>
  );
}
