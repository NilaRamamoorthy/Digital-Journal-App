from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///journal.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    entries = db.relationship('JournalEntry', backref='author', lazy=True)

class JournalEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])
        if User.query.filter_by(email=email).first():
            flash("Email already registered!", "danger")
            return redirect(url_for("register"))
        new_user = User(email=email, password=password)
        db.session.add(new_user)
        db.session.commit()
        flash("Registration successful! Please login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            session["last_login"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid credentials!", "danger")
    return render_template("login.html")

@app.route("/dashboard")
@login_required
def dashboard():
    entries = JournalEntry.query.filter_by(user_id=current_user.id).all()
    last_login = session.get("last_login")
    return render_template("dashboard.html", entries=entries, last_login=last_login)

@app.route("/add", methods=["GET", "POST"])
@login_required
def add_entry():
    if request.method == "POST":
        content = request.form["content"]
        new_entry = JournalEntry(content=content, user_id=current_user.id)
        db.session.add(new_entry)
        db.session.commit()
        flash("Entry added successfully!", "success")
        return redirect(url_for("dashboard"))
    return render_template("add_entry.html")

@app.route("/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit_entry(id):
    entry = JournalEntry.query.get_or_404(id)
    if entry.author != current_user:
        flash("Unauthorized action!", "danger")
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        entry.content = request.form["content"]
        db.session.commit()
        flash("Entry updated!", "success")
        return redirect(url_for("dashboard"))
    return render_template("edit_entry.html", entry=entry)

@app.route("/delete/<int:id>")
@login_required
def delete_entry(id):
    entry = JournalEntry.query.get_or_404(id)
    if entry.author != current_user:
        flash("Unauthorized action!", "danger")
        return redirect(url_for("dashboard"))
    db.session.delete(entry)
    db.session.commit()
    flash("Entry deleted!", "success")
    return redirect(url_for("dashboard"))

@app.route("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    flash("Logged out successfully!", "info")
    return redirect(url_for("login"))

if __name__ == "__main__":
    if not os.path.exists("journal.db"):
        with app.app_context():
            db.create_all()
    app.run(debug=False)
