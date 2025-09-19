from flask import Flask, render_template, request, redirect, session, flash
from pymongo import MongoClient
from datetime import datetime
from bson.objectid import ObjectId
import bcrypt
import os


app = Flask(__name__)
app.secret_key = "secret123"

# --------------------------
# MongoDB
# --------------------------
mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(mongo_uri)
db = client.learning_db

users = db.users
courses = db.courses
feedbacks = db.feedbacks
logins = db.logins

# --------------------------
# Admin creation
# --------------------------
if not users.find_one({"username": "admin"}):
    hashed = bcrypt.hashpw("admin123".encode(), bcrypt.gensalt())
    users.insert_one({"username": "admin", "password": hashed, "role": "admin"})

# --------------------------
# Routes
# --------------------------
@app.route('/')
def home():
    return redirect('/login')

# --------------------------
# Register
# --------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password'].encode()

        if users.find_one({"username": username}):
            flash("User already exists!")
            return redirect('/register')

        hashed = bcrypt.hashpw(password, bcrypt.gensalt())
        users.insert_one({"username": username, "password": hashed, "role": "user"})
        flash("Registration successful! Login now.")
        return redirect('/login')
    return render_template('register.html')

# --------------------------
# Login
# --------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password'].encode()

        user = users.find_one({"username": username})
        if user and bcrypt.checkpw(password, user['password']):
            session['username'] = username
            session['role'] = user.get('role', 'user')
            logins.insert_one({"username": username, "time": datetime.now()})
            return redirect('/dashboard')
        flash("Invalid username or password!")
        return redirect('/login')
    return render_template('login.html')

# --------------------------
# Logout
# --------------------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# --------------------------
# Dashboard
# --------------------------
@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect('/login')
    all_courses = list(courses.find())
    return render_template('dashboard.html', courses=all_courses)

# --------------------------
# Course Page
# --------------------------
@app.route('/course/<name>', methods=['GET', 'POST'])
def course_page(name):
    if 'username' not in session:
        return redirect('/login')

    course = courses.find_one({"name": name})
    if not course:
        return "Course not found!"

    if request.method == 'POST':
        feedback = request.form['feedback']
        feedbacks.insert_one({
            "username": session['username'],
            "course": name,
            "feedback": feedback,
            "time": datetime.now()
        })
        flash("Feedback submitted!")

    return render_template('course.html', course=course)

# --------------------------
# Interview Questions
# --------------------------
@app.route('/course/<name>/interview')
def interview_page(name):
    if 'username' not in session:
        return redirect('/login')
    course = courses.find_one({"name": name})
    if not course:
        return "Course not found!"
    questions = course.get("interview_questions", [])
    return render_template('interview.html', course=course, questions=questions)

# --------------------------
# Admin Panel
# --------------------------
@app.route('/admin')
def admin_panel():
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login')
    all_feedbacks = list(feedbacks.find())
    all_logins = list(logins.find())
    return render_template('admin.html', feedbacks=all_feedbacks, logins=all_logins)

# --------------------------
# Admin Manage Users
# --------------------------
@app.route('/admin/users', methods=['GET', 'POST'])
def admin_users():
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login')

    query = {}
    if request.method == 'POST':
        search_username = request.form.get('search_username')
        if search_username:
            query = {"username": {"$regex": search_username, "$options": "i"}}

    all_users = list(users.find(query))
    return render_template('admin_users.html', users=all_users)

@app.route('/admin/delete_user/<user_id>')
def delete_user(user_id):
    if 'role' not in session or session['role'] != 'admin':
        return redirect('/login')
    user = users.find_one({"_id": ObjectId(user_id)})
    if user and user['username'] != 'admin':
        users.delete_one({"_id": ObjectId(user_id)})
        flash("User deleted successfully.")
    else:
        flash("Cannot delete this user.")
    return redirect('/admin/users')

# --------------------------
# Add Sample Courses
# --------------------------
@app.route('/add_course')
def add_course():
    # Python Course
    if not courses.find_one({"name": "Python"}):
        python_course = {
            "name": "Python",
            "videos": [
                {"title": "Python Basics", "link": "https://www.youtube.com/embed/dQw4w9WgXcQ"},
                {"title": "Advanced Python", "link": "https://www.youtube.com/embed/dQw4w9WgXcQ"}
            ],
            "interview_questions": [
                "What is Python?",
                "Explain list comprehension.",
                "Difference between list and tuple?",
                "Explain decorators.",
                "What are generators?"
            ]
        }
        courses.insert_one(python_course)

    # Java Course
    if not courses.find_one({"name": "Java"}):
        java_course = {
            "name": "Java",
            "videos": [
                {"title": "Java Basics", "link": "https://www.youtube.com/embed/dQw4w9WgXcQ"},
                {"title": "Advanced Java", "link": "https://www.youtube.com/embed/dQw4w9WgXcQ"}
            ],
            "interview_questions": [
                "What is Java?",
                "Difference between JDK, JRE, JVM?",
                "Explain inheritance in Java.",
                "What are Java collections?",
                "Explain Java exception handling."
            ]
        }
        courses.insert_one(java_course)

    return "Sample courses added!"

# --------------------------
# Run
# --------------------------
if __name__ == "__main__":
    app.run(debug=True)
