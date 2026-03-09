from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import sqlite3

app = Flask(__name__)
app.secret_key = "secret_key"

DATABASE = "database.db"


# -------------------------
# Database Setup
# -------------------------
def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        email TEXT,
        password TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS habits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        habit_name TEXT,
        created_at TEXT,
        streak INTEGER DEFAULT 0
    )
    """)

    conn.commit()
    conn.close()


# -------------------------
# Home
# -------------------------
@app.route("/")
def home():
    return render_template("home.html")


# -------------------------
# Register
# -------------------------
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (username, email, password)
        )

        conn.commit()
        conn.close()

        flash("Account created successfully! Please login.")
        return redirect(url_for("login"))

    return render_template("register.html")


# -------------------------
# Login
# -------------------------
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id, username, password FROM users WHERE email = ?",
            (email,)
        )

        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[2], password):

            session["user_id"] = user[0]
            session["username"] = user[1]

            flash("Login successful!")
            return redirect(url_for("dashboard"))

        else:
            flash("Invalid email or password.")

    return render_template("login.html")


# -------------------------
# Logout
# -------------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("home"))


# -------------------------
# Create Habit
# -------------------------
@app.route("/create_habit", methods=["GET", "POST"])
def create_habit():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        habit_name = request.form["habit_name"]
        user_id = session["user_id"]
        created_at = datetime.now().strftime("%Y-%m-%d")

        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO habits (user_id, habit_name, created_at) VALUES (?, ?, ?)",
            (user_id, habit_name, created_at)
        )

        conn.commit()
        conn.close()

        flash(f"Habit '{habit_name}' created successfully!")
        return redirect(url_for("dashboard"))

    return render_template("create_habit.html")


# -------------------------
# Dashboard
# -------------------------
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, habit_name, created_at, streak FROM habits WHERE user_id = ?",
        (session["user_id"],)
    )

    habits = cursor.fetchall()

    total_habits = len(habits)

    longest_streak = 0
    for habit in habits:
        if habit[3] > longest_streak:
            longest_streak = habit[3]

    habit_names = [habit[1] for habit in habits]
    habit_streaks = [habit[3] for habit in habits]

    conn.close()

    return render_template(
        "dashboard.html",
        habits=habits,
        total_habits=total_habits,
        longest_streak=longest_streak,
        habit_names=habit_names,
        habit_streaks=habit_streaks
    )


# -------------------------
# Complete Habit
# -------------------------
@app.route("/complete_habit/<int:habit_id>")
def complete_habit(habit_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE habits SET streak = streak + 1 WHERE id = ? AND user_id = ?",
        (habit_id, session["user_id"])
    )

    conn.commit()
    conn.close()

    flash("Habit completed! Streak increased.")
    return redirect(url_for("dashboard"))


# -------------------------
# Delete Habit
# -------------------------
@app.route("/delete_habit/<int:habit_id>")
def delete_habit(habit_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM habits WHERE id = ? AND user_id = ?",
        (habit_id, session["user_id"])
    )

    conn.commit()
    conn.close()

    flash("Habit deleted successfully.")
    return redirect(url_for("dashboard"))

# -------------------------
# Edit Habit
# -------------------------
@app.route("/edit_habit/<int:habit_id>", methods=["GET", "POST"])
def edit_habit(habit_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()

    if request.method == "POST":

        new_name = request.form["habit_name"]

        cursor.execute(
            "UPDATE habits SET habit_name = ? WHERE id = ? AND user_id = ?",
            (new_name, habit_id, session["user_id"])
        )

        conn.commit()
        conn.close()

        flash("Habit updated successfully.")
        return redirect(url_for("dashboard"))

    cursor.execute(
        "SELECT habit_name FROM habits WHERE id = ? AND user_id = ?",
        (habit_id, session["user_id"])
    )

    habit = cursor.fetchone()
    conn.close()

    return render_template("edit_habit.html", habit=habit, habit_id=habit_id)


# -------------------------
# Run App
# -------------------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)

