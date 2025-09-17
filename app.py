
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "supersecretkey"  # Change in production!

# Database config (XAMPP MySQL)
app.config['SQLALCHEMY_DATABASE_URI'] = "mysql+pymysql://root:@localhost/nail_gallery"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# =======================
# Database Models
# =======================
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    service = db.Column(db.String(150), nullable=False)
    price = db.Column(db.Float, nullable=False)
    date = db.Column(db.String(50), nullable=False)
    time = db.Column(db.String(50), nullable=False)

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), nullable=False)
    method = db.Column(db.String(50), nullable=False)  # Online / Cash
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default="Pending")  
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    booking = db.relationship("Booking", backref=db.backref("payments", lazy=True))



class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)

# =======================
# Service Prices
# =======================
SERVICE_PRICES = {
    "cateye nail": 2000,
    "bridel nail": 2500,
    "nail art & design": 2000,
    "simple nail": 1500,
    "party nail": 2300,
    "nail extenstion": 2800
}

# =======================
# Routes
# =======================

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/services")
def services():
    return render_template("services.html")

@app.route("/pricing")
def pricing():
    services = {
        "Nail Extensions": {"price": 2800, "image": "nail-extensions.jpg"},
        "Nail Art & Design": {"price": 2000, "image": "nail-art.jpg"},
        "Bridel Nail": {"price": 2500, "image": "bridel-nail.jpg"},
        "Party Nail": {"price": 2300, "image": "party-nail.jpg"},
        "CatEye Nail": {"price": 2000, "image": "cateye-nail.jpg"},
        "Simple Nail": {"price": 1500, "image": "simple-nail.jpg"}
    }
    return render_template("pricing.html", services=services)


#booking
from datetime import date

AVAILABLE_SLOTS = [
    "10:00-11:00", "11:00-12:00", "12:00-13:00",
     "14:00-15:00","15:00-16:00","16:00-17:00"
]


@app.route("/booking", methods=["GET", "POST"])
def booking():
    if "user_id" not in session:
        flash("You must be logged in to book a service.", "danger")
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        service = request.form.get("service")
        booking_date = request.form.get("date")
        time = request.form.get("time")

        price = SERVICE_PRICES.get(service.lower(), 0)

        # ✅ Save booking
        new_booking = Booking(
            name=name,
            email=email,
            phone=phone,
            service=service,
            price=price,
            date=booking_date,
            time=time
        )
        db.session.add(new_booking)
        db.session.commit()

        flash("Booking submitted successfully!", "success")

        # Redirect to payment page
        return redirect(url_for("payment",
                                amount=price,
                                booking_id=new_booking.id,
                                service=service))

    # ==== GET request ====
    selected_date = request.args.get("date")
    if not selected_date:
        selected_date = date.today().isoformat()  # default: today

    # Get booked slots for that date
    booked_slots = [b.time for b in Booking.query.filter_by(date=selected_date).all()]

    # Build slots list with availability
    slots_status = []
    for slot in AVAILABLE_SLOTS:
        slots_status.append({
            "time": slot,
            "booked": slot in booked_slots
        })

    return render_template(
        "booking.html",
        service_prices=SERVICE_PRICES,
        slots_status=slots_status,
        date=selected_date
    )



# Payment
@app.route("/payment", methods=["GET", "POST"])
def payment():
    if "user_id" not in session:
        flash("You must be logged in to make a payment.", "danger")
        return redirect(url_for("login"))

    amount = request.args.get("amount", "0")
    booking_id = request.args.get("booking_id")

    if request.method == "POST":
        method = request.form.get("payment-method")
        booking_id = request.form.get("booking_id")
        amount = request.form.get("amount")

        if not all([method, booking_id, amount]):
            flash("Please select a payment method.", "danger")
            return redirect(url_for("payment", amount=amount, booking_id=booking_id))

        # Decide status based on method
        status = "Completed" if method == "online" else "Pending"

        new_payment = Payment(
            booking_id=booking_id,
            method=method,
            amount=float(amount),
            status=status
        )
        db.session.add(new_payment)
        db.session.commit()

        if method == "online":
            flash(f"✅ Online payment of Rs.{amount} was successful!", "success")
        else:
            flash(f"💵 Cash on hand selected. Please pay Rs.{amount} at the salon.", "info")

        return redirect(url_for("home"))

    return render_template("payment.html", amount=amount, booking_id=booking_id)


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        message = request.form["message"]

        new_contact = Contact(name=name, email=email, message=message)
        db.session.add(new_contact)
        db.session.commit()
        flash("Message sent successfully!", "success")
        return redirect(url_for("contact"))

    return render_template("contact.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        confirm = request.form["confirm-password"]

        if User.query.filter_by(email=email).first():
            flash("Email already registered!", "danger")
            return redirect(url_for("register"))

        if password != confirm:
            flash("Passwords do not match!", "danger")
            return redirect(url_for("register"))

        hashed_pw = generate_password_hash(password)
        new_user = User(name=name, email=email, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["user_name"] = user.name
            flash(f"Welcome, {user.name}!", "success")
            return redirect(url_for("home"))
        else:
            flash("Invalid email or password.", "danger")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("user_name", None)
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

@app.route("/service/<service_name>")
def service_detail(service_name):
    services = {
        "cateye-nail": {
            "title": "CatEye Nail",
            "description": "Inspired by feline eyes, CatEye nails create a mesmerizing shimmer that changes with the light using magnetic pigments.",
            "images": [
                "images/cateye1.jpg",
                "images/cateye2.jpg",
                "images/cateye3.jpg",
                "images/cateye4.jpg",
                "images/cateye5.jpg",
                "images/cateye6.jpg",
                "images/cateye7.jpg",
                "images/cateye8.jpg",
            ]
        },
        "bridal-nail": {  
            "title": "Bridal Nail",
            "description": "Perfect nails for your special day with elegant, long-lasting designs tailored for brides.",
            "images": [
                "images/bridal1.jpg",
                "images/bridal2.jpg",
                "images/bridal3.jpg",
                "images/bridal4.jpg",
                "images/bridal5.jpg",
                "images/bridal6.jpg",
                "images/bridal7.jpg",
                "images/bridal8.jpg",
            ]
        },
        "nail-extensions": {
            "title": "Nail Extensions",
            "description": "Enhance your nails with durable, stylish extensions that last and impress.",
            "images": [
                "images/extensions1.jpg",
                "images/extensions2.jpg",
                "images/extensions3.jpg",
                "images/extensions4.jpg",
                "images/extensions5.jpg",
                "images/extensions6.jpg",
                "images/extensions7.jpg",
                "images/extensions8.jpg",
                
            ]
        },
        "nail-art": {
            "title": "Nail Art & Design",
            "description": "Express your personality with custom nail art and intricate designs by our talented artists.",
            "images": [
                "images/art1.jpg",
                "images/art2.jpg",
                "images/art3.jpg",
                "images/art4.jpg",
                "images/art5.jpg",
                "images/art6.jpg",
                "images/art7.jpg",
                "images/art8.jpg",
                

            ]
        },
        "simple-nail": {
            "title": "Simple Nail",
            "description": "Sometimes simple is all it takes to transform your entire look with elegance and minimalism.",
            "images": [
                "images/simple1.jpg",
                "images/simple2.jpg",
                "images/simple3.jpg",
                "images/simple4.jpg",
                "images/simple5.jpg",
                "images/simple6.jpg",
                "images/simple7.jpg",
                "images/simple8.jpg",
            ]
        },
        "party-nail": {
            "title": "Party Nail",
            "description": "Get party-ready with dazzling designs, glitter, and vibrant shades that shine all night.",
            "images": [
                "images/party1.jpg",
                "images/party2.jpg",
                "images/party3.jpg",
                "images/party4.jpg",
                "images/party5.jpg",
                "images/party6.jpg",
                "images/party7.jpg",
                "images/party8.jpg",
            ]
        }
    }

    if service_name not in services:
        flash("Service not found.", "danger")
        return redirect(url_for("home"))

    return render_template("service_detail.html", service=services[service_name])


# =======================
# Run App
# =======================
if __name__ == "__main__":
    with app.app_context():
        db.create_all()  # Create tables if not exist
    app.run(debug=True)