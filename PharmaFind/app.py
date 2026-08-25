import math
import os
from datetime import datetime
from functools import wraps

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")

# MySQL example:
# DATABASE_URL=mysql+pymysql://root:password@localhost/pharmafind
# If DATABASE_URL is not supplied, the app uses SQLite for easy testing.
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL", "mysql+pymysql://root@localhost/pharmafind"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)


class Pharmacy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(100), nullable=False, default="Douala")
    phone = db.Column(db.String(40), default="")
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    opening_hours = db.Column(db.String(120), default="08:00 - 20:00")
    active = db.Column(db.Boolean, default=True)
    stocks = db.relationship("Stock", backref="pharmacy", cascade="all, delete-orphan")


class Medicine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    strength = db.Column(db.String(80), default="")
    form = db.Column(db.String(80), default="")
    prescription_required = db.Column(db.Boolean, default=True)
    active = db.Column(db.Boolean, default=True)
    stocks = db.relationship("Stock", backref="medicine", cascade="all, delete-orphan")


class Stock(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    medicine_id = db.Column(db.Integer, db.ForeignKey("medicine.id"), nullable=False)
    pharmacy_id = db.Column(db.Integer, db.ForeignKey("pharmacy.id"), nullable=False)
    quantity = db.Column(db.Integer, default=0)
    price = db.Column(db.Float, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint("medicine_id", "pharmacy_id", name="uq_medicine_pharmacy"),
    )


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped


def distance_km(lat1, lon1, lat2, lon2):
    """Haversine distance in kilometers."""
    r = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/search")
def search():
    query = request.args.get("medicine", "").strip()
    city = request.args.get("city", "").strip()

    medicines = Medicine.query.filter(
        Medicine.active.is_(True),
        Medicine.name.ilike(f"%{query}%")
    ).all() if query else []

    results = []
    for medicine in medicines:
        for stock in medicine.stocks:
            if not stock.pharmacy.active or stock.quantity <= 0:
                continue
            if city and city.lower() not in stock.pharmacy.city.lower():
                continue
            results.append({
                "medicine_id": medicine.id,
                "medicine": medicine.name,
                "strength": medicine.strength,
                "form": medicine.form,
                "prescription_required": medicine.prescription_required,
                "pharmacy_id": stock.pharmacy.id,
                "pharmacy": stock.pharmacy.name,
                "address": stock.pharmacy.address,
                "city": stock.pharmacy.city,
                "phone": stock.pharmacy.phone,
                "price": stock.price,
                "quantity": stock.quantity,
                "latitude": stock.pharmacy.latitude,
                "longitude": stock.pharmacy.longitude,
                "opening_hours": stock.pharmacy.opening_hours,
                "updated_at": stock.updated_at.strftime("%Y-%m-%d %H:%M") if stock.updated_at else "",
            })

    # Optional browser location: ?lat=...&lng=...
    try:
        user_lat = float(request.args["lat"])
        user_lng = float(request.args["lng"])
        for item in results:
            item["distance_km"] = round(
                distance_km(user_lat, user_lng, item["latitude"], item["longitude"]), 2
            )
        results.sort(key=lambda x: x["distance_km"])
    except (KeyError, TypeError, ValueError):
        results.sort(key=lambda x: (x["price"], x["pharmacy"]))

    return render_template("results.html", query=query, results=results)


@app.route("/api/medicines")
def api_medicines():
    query = request.args.get("q", "").strip()
    medicines = Medicine.query.filter(
        Medicine.active.is_(True),
        Medicine.name.ilike(f"%{query}%")
    ).limit(10).all()
    return jsonify([
        {"id": m.id, "name": m.name, "strength": m.strength, "form": m.form}
        for m in medicines
    ])


@app.route("/api/availability")
def api_availability():
    medicine_id = request.args.get("medicine_id", type=int)
    if not medicine_id:
        return jsonify({"error": "medicine_id is required"}), 400

    rows = Stock.query.filter_by(medicine_id=medicine_id).all()
    return jsonify([
        {
            "pharmacy": s.pharmacy.name,
            "address": s.pharmacy.address,
            "price": s.price,
            "quantity": s.quantity,
            "latitude": s.pharmacy.latitude,
            "longitude": s.pharmacy.longitude,
        }
        for s in rows if s.pharmacy.active and s.quantity > 0
    ])


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password_hash, password):
            session["admin_id"] = admin.id
            session["admin_username"] = admin.username
            return redirect(url_for("admin_dashboard"))
        error = "Invalid username or password."
    return render_template("admin_login.html", error=error)


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template(
        "admin_dashboard.html",
        medicines=Medicine.query.order_by(Medicine.name).all(),
        pharmacies=Pharmacy.query.order_by(Pharmacy.name).all(),
        stocks=Stock.query.order_by(Stock.updated_at.desc()).all(),
    )


@app.post("/admin/medicine")
@admin_required
def add_medicine():
    medicine = Medicine(
        name=request.form["name"].strip(),
        strength=request.form.get("strength", "").strip(),
        form=request.form.get("form", "").strip(),
        prescription_required=request.form.get("prescription_required") == "on",
    )
    db.session.add(medicine)
    db.session.commit()
    return redirect(url_for("admin_dashboard"))


@app.post("/admin/pharmacy")
@admin_required
def add_pharmacy():
    pharmacy = Pharmacy(
        name=request.form["name"].strip(),
        address=request.form["address"].strip(),
        city=request.form.get("city", "Douala").strip(),
        phone=request.form.get("phone", "").strip(),
        latitude=float(request.form["latitude"]),
        longitude=float(request.form["longitude"]),
        opening_hours=request.form.get("opening_hours", "08:00 - 20:00").strip(),
    )
    db.session.add(pharmacy)
    db.session.commit()
    return redirect(url_for("admin_dashboard"))


@app.post("/admin/stock")
@admin_required
def add_or_update_stock():
    medicine_id = int(request.form["medicine_id"])
    pharmacy_id = int(request.form["pharmacy_id"])
    stock = Stock.query.filter_by(
        medicine_id=medicine_id, pharmacy_id=pharmacy_id
    ).first()

    if not stock:
        stock = Stock(medicine_id=medicine_id, pharmacy_id=pharmacy_id)
        db.session.add(stock)

    stock.quantity = max(0, int(request.form["quantity"]))
    stock.price = max(0, float(request.form["price"]))
    stock.updated_at = datetime.utcnow()
    db.session.commit()
    return redirect(url_for("admin_dashboard"))


@app.post("/admin/stock/<int:stock_id>/delete")
@admin_required
def delete_stock(stock_id):
    stock = db.get_or_404(Stock, stock_id)
    db.session.delete(stock)
    db.session.commit()
    return redirect(url_for("admin_dashboard"))


def seed_demo():
    """Creates demo records only when the database is empty."""
    if Admin.query.count() == 0:
        username = os.getenv("ADMIN_USERNAME", "admin")
        password = os.getenv("ADMIN_PASSWORD", "Admin@12345")
        db.session.add(Admin(
            username=username,
            password_hash=generate_password_hash(password)
        ))

    if Pharmacy.query.count() == 0:
        db.session.add_all([
            Pharmacy(
                name="Pharma Centre",
                address="Bonamoussadi, Douala",
                city="Douala",
                phone="+237 6 70 00 00 01",
                latitude=4.0895, longitude=9.7560,
                opening_hours="08:00 - 21:00"
            ),
            Pharmacy(
                name="Pharmacie Akwa",
                address="Akwa, Douala",
                city="Douala",
                phone="+237 6 70 00 00 02",
                latitude=4.0511, longitude=9.7043,
                opening_hours="07:30 - 20:00"
            ),
        ])

    if Medicine.query.count() == 0:
        db.session.add_all([
            Medicine(name="Paracetamol", strength="500 mg", form="Tablet", prescription_required=False),
            Medicine(name="Amoxicillin", strength="500 mg", form="Capsule", prescription_required=True),
            Medicine(name="Ibuprofen", strength="400 mg", form="Tablet", prescription_required=False),
        ])

    db.session.commit()

    if Stock.query.count() == 0:
        pharmacies = Pharmacy.query.all()
        medicines = Medicine.query.all()
        if len(pharmacies) >= 2 and len(medicines) >= 3:
            db.session.add_all([
                Stock(medicine_id=medicines[0].id, pharmacy_id=pharmacies[0].id, quantity=24, price=1500),
                Stock(medicine_id=medicines[0].id, pharmacy_id=pharmacies[1].id, quantity=10, price=1300),
                Stock(medicine_id=medicines[1].id, pharmacy_id=pharmacies[0].id, quantity=8, price=3500),
                Stock(medicine_id=medicines[2].id, pharmacy_id=pharmacies[1].id, quantity=15, price=2500),
            ])
            db.session.commit()


with app.app_context():
    db.create_all()
    seed_demo()


if __name__ == "__main__":
    app.run(debug=True)
