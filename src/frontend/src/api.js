const API_BASE = import.meta.env.VITE_API_BASE || "";

async function request(path, options = {}) {
  const { headers: customHeaders, ...restOptions } = options;
  const response = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    ...restOptions,
    headers: {
      "Content-Type": "application/json",
      ...(customHeaders || {}),
    },
  });

  if (response.status === 204) {
    return null;
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail =
      typeof data.detail === "string"
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map((e) => `${(e.loc || []).join(".")}: ${e.msg}`).join("; ")
          : `Request failed with status ${response.status}`;
    const err = new Error(detail);
    err.status = response.status;
    throw err;
  }
  return data;
}

export const api = {
  getHealth: () => request("/api/v1/health"),
  getNotice: () => request("/api/v1/notice"),
  getMe: () => request("/api/v1/auth/me"),
  register: (payload) =>
    request("/api/v1/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) =>
    request("/api/v1/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  logout: () => request("/api/v1/auth/logout", { method: "POST" }),
  listObservations: (limit = 50, offset = 0) =>
    request(`/api/v1/observations?limit=${limit}&offset=${offset}`),
  createObservation: (payload, idempotencyKey) =>
    request("/api/v1/observations", {
      method: "POST",
      headers: { "Idempotency-Key": idempotencyKey },
      body: JSON.stringify(payload),
    }),
  createRevision: (observationId, payload) =>
    request(`/api/v1/observations/${observationId}/revisions`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  requestEstimate: (observationId) =>
    request(`/api/v1/observations/${observationId}/estimates`, { method: "POST" }),
  listDataRequests: () => request("/api/v1/data-requests"),
  createDataRequest: (payload) =>
    request("/api/v1/data-requests", { method: "POST", body: JSON.stringify(payload) }),
};
