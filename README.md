# MR. IT INFRA TECHNOLOGIES — Complete Quotation Management Project

This project contains the supplied corporate frontend (HTML, CSS, vanilla JavaScript), the supplied official logo asset, and a Django REST Framework backend with SQLite.

## Technology

- Frontend: HTML5, CSS3, vanilla JavaScript (the existing frontend design is retained)
- Backend: Python, Django, Django REST Framework
- Database: SQLite
- PDF: ReportLab
- Admin: Django Admin

## Project layout

```text
MR_IT_INFRA_COMPLETE_PROJECT/
├── manage.py
├── requirements.txt
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── quotations/
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   └── migrations/0001_initial.py
└── frontend/
    ├── index.html
    ├── assets/mr-it-infra-logo.png
    ├── css/
    └── js/
```

## Run on Windows

1. Extract the ZIP.
2. Open Command Prompt or PowerShell in the extracted `MR_IT_INFRA_COMPLETE_PROJECT` folder.
3. Create and activate a virtual environment:

   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```

4. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

5. Create database tables:

   ```powershell
   python manage.py migrate
   ```

6. (Optional) create a Django admin user:

   ```powershell
   python manage.py createsuperuser
   ```

7. Start the backend:

   ```powershell
   python manage.py runserver
   ```

8. In a second terminal, serve the frontend from the `frontend` folder. If VS Code is installed, open that folder and select **Open with Live Server**. It commonly runs at `http://127.0.0.1:5500`.
9. Open `frontend/index.html` using Live Server, then open **Settings → Django API connection** and use `http://127.0.0.1:8000`. The frontend is preconfigured for **No authentication (development only)** because this starter backend intentionally has API authentication disabled for local testing.
10. Add materials and customers, then create a quotation.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/dashboard/` | Dashboard summary |
| GET, POST | `/api/materials/` | List/create materials |
| GET, PUT, PATCH | `/api/materials/<id>/` | Read/update material |
| GET, POST | `/api/customers/` | List/create customers |
| GET, PUT, PATCH | `/api/customers/<id>/` | Read/update customer |
| GET, POST | `/api/quotations/` | List/create quotations |
| GET, PATCH | `/api/quotations/<id>/` | Read quotation / update status |
| GET | `/api/quotations/<id>/pdf/` | Download PDF |

Browse `/admin/` to manage records using Django Admin.

## Pricing rules

For each material, the backend calculates and stores selling price as:

`SP = CP × (1 + margin_percentage / 100)`

When a quotation is saved, Django recalculates all item selling prices and subtotal from the database's material records. The quotation-level discount is subtracted from subtotal, then the configured GST percentage is applied once to the final taxable amount:

`Taxable amount = subtotal - discount`

`GST amount = taxable amount × GST percentage / 100`

`Grand total = taxable amount + GST amount`

The frontend is only a preview; submitted frontend prices and totals are not trusted. Quotation items preserve snapshots of material name, SKU, CP, margin, SP, quantity and tax values so historical quotations are not silently changed by later material price edits.

## Important security and deployment notes

This is a local development starter. Before production use:

- Replace `SECRET_KEY`, set `DEBUG = False`, and configure `ALLOWED_HOSTS`.
- Configure authentication and permissions (the starter API is open for local testing).
- Replace `CORS_ALLOW_ALL_ORIGINS = True` with an explicit list of trusted frontend origins.
- Configure HTTPS, secure cookies, CSRF trusted origins, backups, and database access.
- Review GST rules with your accountant. This implementation applies one GST percentage to the final quotation taxable amount as requested. For mixed tax rates or statutory invoices, the backend tax model may need a different design.
- The backend PDF is a generated document based on the supplied reference layout. The preview and PDF both use the provided logo asset.

## Notes

- SQLite database file is created automatically after `migrate`.
- No material or customer seed records are inserted; create your own real catalogue data.
- Do not use this development configuration as-is on a public production server.


## WhatsApp sharing and quotation status

- In quotation history, **Edit status** lets the user set Draft, Sent, Accepted, or Rejected. It saves using `PATCH /api/quotations/<id>/`.
- **WhatsApp snapshot** renders the saved quotation as a PNG. Supported mobile browsers may show the native share sheet; otherwise the PNG downloads and the customer's WhatsApp chat opens.
- **WhatsApp PDF** downloads the generated PDF and opens the customer's WhatsApp chat with a prefilled message.
- For both WhatsApp options, the user must attach the downloaded PNG/PDF and press Send unless the browser's native share sheet supports file sharing. A normal `wa.me` link cannot silently attach or send files. Fully automatic sending requires WhatsApp Business Platform / Cloud API credentials and opt-in/approved templates where applicable; none are embedded in this project.
- The quotation history sharing tools require a customer mobile number. Use the international format if possible (for example, `+91` followed by the 10-digit Indian mobile number).


## Latest quotation preview / WhatsApp snapshot fix

- Quotation History's **View** now uses the same formal letterhead, product table, totals, terms and footer layout as the quotation preview.
- Snapshot generation clones the visible quotation, inlines same-origin image assets as data URLs, and exports only the clone. This avoids canvas tainting from image sources without altering the displayed preview.
- Item rows show product selling price and pre-GST line total. GST remains shown once in the quotation-level summary.


## WhatsApp compact snapshot format

The **WhatsApp snapshot** action now creates a dedicated compact image instead of capturing the formal quotation letter/PDF preview. The image contains a S.NO / Product / QTY / Unit Price / Total Price table, a Grand Total row, and the requested date/customer/warranty/free-service/company contact block on a light green background. It contains no external images, preventing cross-origin image tainting.

On supported mobile browsers, use the system share sheet and choose WhatsApp to share the PNG directly. On desktop, the PNG downloads and the customer's WhatsApp chat opens; attach the downloaded PNG manually and press Send. Browser restrictions prevent a normal WhatsApp web link from silently attaching or sending a file.


## PDF and WhatsApp layout updates

- The PDF uses the same formal quotation structure as the on-screen quotation preview: letterhead, reference/date, customer, subject/introduction, item table, quotation-level totals/GST, terms, signatory, and footer.
- PDF item descriptions use wrapping paragraph cells, so long names wrap instead of overlapping quantity and price columns.
- A Unicode font is selected automatically from common Linux/Windows font locations when available, to avoid missing rupee symbols.
- The compact WhatsApp PNG uses a fixed-width table with explicit column widths and word wrapping for long product names.
- Browser security limitation: a normal webpage cannot silently attach a downloaded file to WhatsApp Web. On supported mobile browsers, the system share sheet can share the PNG/PDF file to WhatsApp; on desktop, the app downloads the file and opens the chat, and the user must attach it manually. Automatic sending/attachment needs a server-side WhatsApp Business Platform integration with credentials and approved messaging setup.


## WhatsApp invoice template and GST selection

- The WhatsApp snapshot now uses a corporate invoice layout inspired by the supplied reference: blue/navy bands, company logo, invoice/customer information, item table, totals, warranty/free-service section and company contact footer.
- When selecting **WhatsApp snapshot**, confirm **OK** to create an invoice with GST, or choose **Cancel** to create an invoice without GST.
- With GST selected, the image includes the GST percentage, GST amount and the grand total inclusive of GST. Without GST, the GST row is omitted and the total is subtotal minus discount.
- Product descriptions wrap inside the Description column.
- The logo is converted to an embedded data URL before PNG rendering to avoid cross-origin canvas export errors.
- Browser limitation remains: desktop WhatsApp Web does not permit a normal webpage to auto-attach files. Supported browsers may share the PNG through the native share sheet; otherwise the PNG downloads and must be attached manually.


## WhatsApp snapshot terminology/header update

- The WhatsApp image is a **quotation**, not an invoice. Its heading reads “QUOTATION FOR CCTV ACCESSORIES (WITH GST)” or “QUOTATION FOR CCTV ACCESSORIES (WITHOUT GST)”.
- The header uses the company logo embedded directly in the JavaScript data URL, with the navy/blue geometric accent and divider to match the formal quotation letterhead. This avoids the logo being replaced by fallback text when the relative asset path fails.
- Customer metadata labels are “Quotation No.” and “Quotation Date”. GST amount appears only when the user selects the with-GST option.
- Snapshot filenames and WhatsApp message text use “quotation” terminology.


## WhatsApp quotation snapshot design refinement

- Removed the top gradient band and the separate company-name/tagline/mobile/email block above the quotation heading.
- Header is now only the logo at left, the blue/navy geometric accent at right, and the navy divider underneath, matching the supplied letterhead reference.
- Table headings are now exactly: S.No, Description, Qty, Unit Price, Total Price. The table uses thin light-blue borders, white header cells, compact padding, and wrapped long descriptions.
- Warranty and Free Service are plain compact lines below the totals; the previous shaded/boxed section and extra heading/message were removed.
- The quotation heading and optional GST amount remain unchanged.

## Final WhatsApp quotation snapshot layout

The WhatsApp snapshot is generated as a 602 x 834 PNG to match the requested letter-pad proportions. The layout includes the company logo on the left, navy geometric accent on the right, and navy divider below the header, with no top gradient line. The heading is simply **QUOTATION**. Customer Name, Address and Phone Number are shown inline on the left; Date and Quotation Number are shown on the right. The table uses S.No, Description, Qty, Unit Price and Total Price, with a tall blank table area and the Total row near the bottom like the supplied paper quotation reference. It includes Rupees in words, Terms & Conditions, warranty/free-service details, authorized signatory, and company footer. Long product descriptions wrap within the Description column. The GST confirmation option is retained; when GST is selected, a separate GST amount row is displayed above Total.

To test: start the Django backend, open the frontend with Live Server, go to Quotation History, and choose WhatsApp snapshot. The exported image canvas is explicitly set to 602 x 834 pixels.
