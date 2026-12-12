/* API transport layer: all permanent records belong to Django, never browser storage. */
(function () {
  const state = { baseUrl: window.MR_CONFIG.API_BASE_URL, authMode: window.MR_CONFIG.AUTH_MODE, token: "" };
  const trimSlash = (s) => String(s || "").replace(/\/+$/, "");
  const base = () => trimSlash(state.baseUrl);
  function getCookie(name) {
    const match = document.cookie.match(new RegExp("(?:^|; )" + name.replace(/[.$?*|{}()[\]\\/+^]/g, "\\$&") + "=([^;]*)"));
    return match ? decodeURIComponent(match[1]) : "";
  }
  function url(path) {
    if (/^https?:\/\//i.test(path)) return path;
    return base() + (path.startsWith("/") ? path : "/" + path);
  }
  async function request(path, options = {}) {
    const method = (options.method || "GET").toUpperCase();
    const headers = new Headers(options.headers || {});
    headers.set("Accept", "application/json");
    if (options.body !== undefined && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
    if (state.authMode === "jwt" && state.token) headers.set("Authorization", "Bearer " + state.token);
    if (state.authMode === "session" && !["GET", "HEAD", "OPTIONS", "TRACE"].includes(method)) {
      const csrf = getCookie("csrftoken");
      if (csrf) headers.set("X-CSRFToken", csrf);
    }
    let response;
    try {
      response = await fetch(url(path), {
        method, headers, credentials: state.authMode === "session" ? "include" : "same-origin",
        body: options.body === undefined ? undefined : (options.body instanceof FormData ? options.body : JSON.stringify(options.body))
      });
    } catch (err) {
      const error = new Error("Could not reach Django. Check that the backend is running, the API URL is correct, and CORS is configured if using a different origin.");
      error.network = true; throw error;
    }
    const contentType = response.headers.get("content-type") || "";
    let data = null;
    if (response.status !== 204) {
      if (contentType.includes("application/json")) {
        try { data = await response.json(); } catch (_) { data = null; }
      } else {
        const text = await response.text();
        data = text ? { detail: text.slice(0, 500) } : null;
      }
    }
    if (!response.ok) {
      const error = new Error(extractError(data) || `Request failed (${response.status})`);
      error.status = response.status; error.data = data; throw error;
    }
    return data;
  }
  function extractError(data) {
    if (!data) return "";
    if (typeof data === "string") return data;
    if (data.detail) return typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    if (data.message) return data.message;
    const parts = [];
    Object.entries(data).forEach(([key, value]) => {
      if (Array.isArray(value)) parts.push(`${key}: ${value.join(", ")}`);
      else if (typeof value === "string") parts.push(`${key}: ${value}`);
      else if (value && typeof value === "object") parts.push(`${key}: ${extractError(value)}`);
    });
    return parts.join(" · ");
  }
  function list(data) {
    if (Array.isArray(data)) return data;
    if (data && Array.isArray(data.results)) return data.results;
    if (data && Array.isArray(data.data)) return data.data;
    return [];
  }
  window.MRApi = {
    state, url, request, list, extractError,
    setConnection({ baseUrl, authMode, token }) {
      if (baseUrl !== undefined) state.baseUrl = trimSlash(baseUrl);
      if (authMode !== undefined) state.authMode = authMode;
      if (token !== undefined) state.token = token;
    },
    get(path) { return request(path); },
    post(path, body) { return request(path, { method: "POST", body }); },
    put(path, body) { return request(path, { method: "PUT", body }); },
    patch(path, body) { return request(path, { method: "PATCH", body }); },
    delete(path) { return request(path, { method: "DELETE" }); },
    getCookie
  };
})();
