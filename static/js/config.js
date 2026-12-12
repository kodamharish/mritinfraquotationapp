/* Configure these routes to match your actual Django URLconf and serializers. */
window.MR_CONFIG = {
  // API_BASE_URL: "http://127.0.0.1:8000",
  API_BASE_URL: "https://mritinfratechnologies.pythonanywhere.com/",
  AUTH_MODE: "none", // local development backend has no authentication; secure it before deployment
  ENDPOINTS: {
    dashboard: "/api/dashboard/",
    materials: "/api/materials/",
    customers: "/api/customers/",
    quotations: "/api/quotations/",
    quotationPdf: (id) => `/api/quotations/${id}/pdf/`,
    // Optional detail route overrides:
    materialDetail: (id) => `/api/materials/${id}/`,
    customerDetail: (id) => `/api/customers/${id}/`,
    quotationDetail: (id) => `/api/quotations/${id}/`
  },
  // If your backend uses different field names, adjust the normalizers in js/api.js.
  PAGE_SIZE: 10
};
