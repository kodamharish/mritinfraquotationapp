# MR. IT INFRA TECHNOLOGIES — Quotation Frontend

Corporate dashboard frontend built with **HTML5, CSS3 and vanilla JavaScript**. It is designed to connect to the existing Django/Django REST Framework backend.

## Project structure

```text
mr_it_infra_frontend/
├── index.html
├── css/
│   ├── styles.css
│   └── quotation.css
├── js/
│   ├── config.js
│   ├── api.js
│   └── app.js
└── README.md
```

## Run locally

1. Extract the ZIP.
2. Start your Django backend, for example `python manage.py runserver`.
3. Open this folder with a local static server (recommended: VS Code Live Server). Avoid opening `index.html` as `file://` if your Django CSRF/CORS configuration requires an HTTP origin.
4. In **Settings → Django API connection**, set your backend base URL and authentication mode.
5. Update endpoint paths in `js/config.js` to match your real Django `urls.py`.

## Important backend alignment

The endpoint paths in `js/config.js` are examples and are not guaranteed to exist in your project. The default endpoints are:

- `GET/POST /api/materials/`
- `GET/PUT/PATCH /api/materials/{id}/`
- `GET/POST /api/customers/`
- `GET/PUT /api/customers/{id}/`
- `GET/POST /api/quotations/`
- `GET /api/quotations/{id}/`
- `GET /api/quotations/{id}/pdf/`

The app supports common response shapes: a JSON list, or paginated `{ "results": [...] }`, or `{ "data": [...] }`. Adjust `js/api.js` and `js/app.js` if your serializers use different field names or nested structures.

### Expected material fields

`id`, `sku`, `name`, `category` or `category_name`, `brand`, `description`, `cost_price`, `margin_percentage`, `selling_price`, `gst_percentage`, `is_active`.

### Expected customer fields

`id`, `name`, `mobile`, `email`, `billing_address`, `gstin`.

### Expected quotation fields

`id`, `quotation_number`, `customer` or `customer_name`, `quotation_date`, `valid_until`, `subtotal`, `discount_amount`, `gst_amount`, `grand_total`, `status`, `items`.

The quotation POST payload is sent with `customer`, `quotation_date`, `valid_until`, `discount_amount`, `warranty`, `free_service`, `payment_terms`, `installation_notes`, and `items` containing `material`, `quantity`, and optional `margin_percentage`. The quotation-level GST rate is sent as `gst_percentage`. Align these keys with your serializer.

## Django CORS and CSRF

If the frontend and Django run on different origins, configure `django-cors-headers` with the frontend origin. For session authentication, Django must issue a CSRF cookie and allow the frontend origin in `CSRF_TRUSTED_ORIGINS`; requests use `credentials: "include"` and `X-CSRFToken` when the cookie is present. Serve the frontend over localhost/HTTP(S), not `file://`.

For JWT, choose JWT in Settings and provide an access token during the current page session. Do not place credentials or secrets in source files.

## Pricing rules implemented in the UI

- `SP = CP × (1 + margin / 100)`
- Taxable line = SP × quantity
- GST is calculated once on the final quotation taxable amount (subtotal minus discount), using the quotation-level GST percentage
- Grand total = taxable after discount + GST

These calculations are previews only. The Django backend must validate the selected materials, calculate SP/GST/totals using decimal arithmetic, and persist immutable quotation line snapshots (description, CP, margin, SP, GST, quantity and totals). Do not trust frontend totals or overwrite historical quotation snapshots with current material prices.

## Notes / current limits

- The logo is a replaceable “MR” placeholder; replace it with the official logo asset without distorting it.
- PDF download expects Django to return a PDF response from the configured endpoint.
- The quotation preview is a browser preview; the backend should generate the final downloadable PDF.
- Logout is a placeholder notification until a real logout endpoint is configured.
- Material category is sent as text by default. If your API requires a category primary key, change the form and payload to use the actual category list endpoint.
- API connection settings and JWT token are held in JavaScript memory only and are not saved to localStorage.
