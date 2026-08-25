# PharmaFind — Flask HealthTech App

PharmaFind is a medicine-availability locator. A user searches for a medicine and sees participating pharmacies that have recorded stock, price, contact details and map location. An administrator manually maintains the medicine, pharmacy and stock data.

## Main features

- Professional responsive landing page
- Medicine search
- City filter
- Optional browser geolocation for distance sorting
- Interactive OpenStreetMap/Leaflet map
- Pharmacy availability cards
- Price comparison in FCFA
- Prescription-required indicator
- Admin login
- Admin dashboard
- Manual medicine entry
- Manual pharmacy entry with latitude/longitude
- Manual stock and price updates
- Stock record deletion
- JSON API endpoints:
  - GET `/api/medicines?q=paracetamol`
  - GET `/api/availability?medicine_id=1`

## 1. Install

Create and activate a virtual environment:

Windows:
    python -m venv venv
    venv\Scripts\activate

Linux/macOS:
    python3 -m venv venv
    source venv/bin/activate

Then:

    pip install -r requirements.txt

## 2. Run quickly with SQLite

No MySQL configuration is required for the first test.

    python app.py

Open:
    http://127.0.0.1:5000

Demo admin:
    username: admin
    password: Admin@12345

Change the demo password before real deployment.

## 3. Use MySQL + phpMyAdmin

1. Open XAMPP/WAMP and start MySQL.
2. Open phpMyAdmin.
3. Run the SQL in `schema.sql`, or create a database named `pharmafind`.
4. Set `DATABASE_URL`, for example:

    mysql+pymysql://root:YOUR_PASSWORD@localhost/pharmafind

5. Set a strong `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD`.
6. Run `python app.py`.

Flask-SQLAlchemy will create the tables automatically.

## 4. Admin workflow

Go to `/admin/login`.

1. Add a medicine.
2. Add a pharmacy and its GPS latitude/longitude.
3. Select the medicine and pharmacy.
4. Enter quantity and price.
5. Click Save stock.
6. Users can immediately search the new information.

If the same medicine/pharmacy pair is saved again, its stock record is updated rather than duplicated.

## 5. Architecture

Browser
  ↓
HTML + CSS + JavaScript
  ↓
Flask routes
  ↓
Python business logic
  ↓
SQLAlchemy
  ↓
MySQL / SQLite

The REST endpoints make it possible to connect a future Android/iOS application to the same backend.

## 6. Important production improvements

For a real deployment, add:
- HTTPS
- Strong secret management
- CSRF protection
- Rate limiting
- Role-based admin accounts
- Audit logs for stock changes
- Server-side validation and error handling
- Pharmacy verification workflow
- Database backups
- Real geocoding/address validation
- Secure password policy
- Production WSGI server

Medical safety: PharmaFind should only display availability/price information supplied by pharmacies. It should not diagnose, prescribe, recommend a treatment, or replace a pharmacist/doctor. Availability and price should be verified before a trip.
