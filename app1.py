from flask import Flask, request, redirect, session
import sqlite3
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "student_planner_secret_key"

def connect_db():
    return sqlite3.connect("study_planner.db")

def create_db():
    con = connect_db()
    cur = con.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            user_id INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            done INTEGER DEFAULT 0,
            user_id INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS timetable (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            study_time TEXT NOT NULL,
            user_id INTEGER
        )
    """)

    for table in ["subjects", "tasks", "timetable"]:
        columns = [
            row[1] for row in cur.execute(
                f"PRAGMA table_info({table})"
            ).fetchall()
        ]

        if "user_id" not in columns:
            cur.execute(
                f"ALTER TABLE {table} ADD COLUMN user_id INTEGER"
            )

    con.commit()
    con.close()

def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        return func(*args, **kwargs)
    return wrapper

def page(content):
    return f"""
    <html>
    <head>
        <title>Student Study Planner</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">

        <style>
            * {{
                box-sizing: border-box;
            }}

            body {{
                margin: 0;
                font-family: Arial, sans-serif;
                background: linear-gradient(135deg, #dbeafe, #eef2ff);
                color: #1e293b;
                min-height: 100vh;
            }}

            .box {{
                background: white;
                padding: 30px;
                border-radius: 20px;
                max-width: 800px;
                margin: 35px auto;
                box-shadow: 0 8px 30px #1e40af20;
            }}

            h1 {{
                color: #3730a3;
                text-align: center;
            }}

            h2 {{
                color: #4338ca;
                border-bottom: 2px solid #dbeafe;
                padding-bottom: 10px;
            }}

            h3 {{
                background: #eff6ff;
                padding: 12px;
                border-radius: 10px;
                color: #1e40af;
            }}

            a, button {{
                display: inline-block;
                background: #4f46e5;
                color: white;
                padding: 12px 18px;
                border: none;
                border-radius: 10px;
                text-decoration: none;
                cursor: pointer;
                margin: 6px;
                font-size: 14px;
            }}

            a:hover, button:hover {{
                background: #312e81;
            }}

            input {{
                padding: 12px;
                border: 1px solid #cbd5e1;
                border-radius: 9px;
                margin: 7px;
                max-width: 100%;
            }}

            li {{
                margin: 15px 0;
                padding: 12px;
                background: #f8fafc;
                border-radius: 10px;
            }}

            @media (max-width: 600px) {{
                .box {{
                    margin: 12px;
                    padding: 18px;
                }}

                input {{
                    width: 100%;
                    margin: 7px 0;
                }}

                a, button {{
                    padding: 11px 14px;
                }}
            }}
        </style>
    </head>

    <body>
        <div class="box">
            {content}
        </div>
    </body>
    </html>
    """

@app.route("/")
@login_required
def home():
    con = connect_db()
    uid = session["user_id"]

    total_subjects = con.execute(
        "SELECT COUNT(*) FROM subjects WHERE user_id=?",
        (uid,)
    ).fetchone()[0]

    total_tasks = con.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id=?",
        (uid,)
    ).fetchone()[0]

    completed = con.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id=? AND done=1",
        (uid,)
    ).fetchone()[0]

    con.close()

    percentage = round(completed / total_tasks * 100) if total_tasks else 0

    return page(f"""
    <h1>🎓 Student Study Planner</h1>
    <h3>Welcome, {session['username']}!</h3>

    <h3>📚 Total Subjects: {total_subjects}</h3>
    <h3>📝 Total Tasks: {total_tasks}</h3>
    <h3>✅ Completed Tasks: {completed}</h3>
    <h3>📊 Overall Progress: {percentage}%</h3>
    <div style="background-color: #dddddd;
            width: 100%;
            height: 25px;
            border-radius: 15px;
            overflow: hidden;">

    <div style="background-color: blue;
                width: {percentage}%;
                height: 25px;">
    </div>

</div>
    <a href="/subjects">📚 My Subjects</a>
    <a href="/tasks">📝 Daily Tasks</a>
    <a href="/timetable">🕒 Timetable</a>
    <a href="/progress">📊 My Progress</a>
    <br>
    <a href="/logout">Logout</a>
    """)
@app.route("/register", methods=["GET","POST"])
def register():

    message = ""

    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","")

        if not username or not password:
            message = "Enter all details"
        elif len(password) < 8:
            message = "Password must be at least 8 characters"
        else:
            create_db
            con = connect_db()
            try:
                con.execute(
                    "INSERT INTO users(username,password) VALUES(?,?)",
                    (username,generate_password_hash(password))
                )
                con.commit()
                con.close()
                return redirect("/login")
            except sqlite3.IntegrityError:
                con.close()
                message = "Username already exists"

    return page(f"""
    <h2>Register</h2>
    <p>{message}</p>
    <form method="POST">
    <input name="username" placeholder="Username" required><br>
    <input name="password" type="password" placeholder="Password (8 characters minimum)" required><br>
    <button>Register</button>
    </form>
    <p>Already registered? <a href="/login">Login</a></p>
    """)

@app.route("/login", methods=["GET","POST"])
def login():
    message = ""

    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","")

        con = connect_db()
        user = con.execute(
            "SELECT id,username,password FROM users WHERE username=?",
            (username,)
        ).fetchone()
        con.close()

        if user and check_password_hash(user[2],password):
            session.clear()
            session["user_id"] = user[0]
            session["username"] = user[1]
            return redirect("/")
        else:
            message = "Invalid username or password"

    return page(f"""
    <h2>Login</h2>
    <p>{message}</p>
    <form method="POST">
    <input name="username" placeholder="Username" required><br>
    <input name="password" type="password" placeholder="Password" required><br>
    <button>Login</button>
    </form>
    <p>New student? <a href="/register">Register</a></p>
    """)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")
@app.route("/subjects", methods=["GET","POST"])
@login_required
def subjects():
    con = connect_db()
    uid = session["user_id"]

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name:
            con.execute(
                "INSERT INTO subjects(name, user_id) VALUES(?, ?)",
                (name, uid)
            )
            con.commit()

    rows = con.execute(
        "SELECT id, name FROM subjects WHERE user_id=?",
        (uid,)
    ).fetchall()

    con.close()

    items = ""
    for r in rows:
        items += f"""
        <li>
            {r[1]}
            <a href="/edit_subject/{r[0]}">Edit</a>
            <a href="/delete_subject/{r[0]}"
               onclick="return confirm('Delete this subject?')">Delete</a>
        </li>
        """

    return page(f"""
    <h2>My Subjects</h2>
    <form method="POST">
        <input name="name" placeholder="Enter subject" required>
        <button>Add Subject</button>
    </form>
    <ul>{items}</ul>
    <a href="/">Home</a>
    """)
@app.route("/edit_subject/<int:subject_id>", methods=["GET", "POST"])
@login_required
def edit_subject(subject_id):
    con = connect_db()
    uid = session["user_id"]

    subject = con.execute(
        "SELECT name FROM subjects WHERE id=? AND user_id=?",
        (subject_id, uid)
    ).fetchone()

    if subject is None:
        con.close()
        return redirect("/subjects")

    if request.method == "POST":
        name = request.form.get("name", "").strip()

        if name:
            con.execute(
                "UPDATE subjects SET name=? WHERE id=? AND user_id=?",
                (name, subject_id, uid)
            )
            con.commit()

        con.close()
        return redirect("/subjects")

    con.close()

    return page(f"""
    <h2>Edit Subject</h2>
    <form method="POST">
        <input name="name" value="{subject[0]}" required>
        <button>Update Subject</button>
    </form>
    <a href="/subjects">Back</a>
    """)


@app.route("/delete_subject/<int:subject_id>")
@login_required
def delete_subject(subject_id):
    con = connect_db()
    uid = session["user_id"]

    con.execute(
        "DELETE FROM subjects WHERE id=? AND user_id=?",
        (subject_id, uid)
    )

    con.commit()
    con.close()

    return redirect("/subjects")
@app.route("/tasks", methods=["GET","POST"])
@login_required

def tasks():
    con = connect_db()
    uid = session["user_id"]

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name:
            con.execute(
                "INSERT INTO tasks(name,user_id) VALUES(?,?)",
                (name, uid)
            )
            con.commit()

    rows = con.execute(
        "SELECT id,name,done FROM tasks WHERE user_id=?",
        (uid,)
    ).fetchall()

    total = len(rows)
    completed = sum(1 for r in rows if r[2])
    pending = total - completed

    con.close()

    items = ""
    for task_id, name, done in rows:
        status = "Completed" if done else "Pending"
        items += f"""
        <li>
            {name} - {status}
            <a href="/complete/{task_id}">Mark Complete</a>
            <a href="/edit_task/{task_id}">Edit</a>
            <a href="/delete_task/{task_id}"
               onclick="return confirm('Delete this task?')">Delete</a>
        </li>
        """

    return page(f"""
    <h2>Daily Study Tasks</h2>
    <h3>Total Tasks: {total}</h3>
    <h3>Completed: {completed}</h3>
    <h3>Pending: {pending}</h3>

    <form method="POST">
        <input name="name" placeholder="Enter task" required>
        <button>Add Task</button>
    </form>

    <ul>{items}</ul>
    <a href="/">Home</a>
    """)
@app.route("/edit_task/<int:task_id>", methods=["GET", "POST"])
@login_required
def edit_task(task_id):
    con = connect_db()
    uid = session["user_id"]

    task = con.execute(
        "SELECT name FROM tasks WHERE id=? AND user_id=?",
        (task_id, uid)
    ).fetchone()

    if task is None:
        con.close()
        return redirect("/tasks")

    if request.method == "POST":
        name = request.form.get("name", "").strip()

        if name:
            con.execute(
                "UPDATE tasks SET name=? WHERE id=? AND user_id=?",
                (name, task_id, uid)
            )
            con.commit()

        con.close()
        return redirect("/tasks")

    con.close()

    return page(f"""
    <h2>Edit Task</h2>
    <form method="POST">
        <input name="name" value="{task[0]}" required>
        <button>Update Task</button>
    </form>
    <a href="/tasks">Back</a>
    """)


@app.route("/delete_task/<int:task_id>")
@login_required
def delete_task(task_id):
    con = connect_db()
    uid = session["user_id"]

    con.execute(
        "DELETE FROM tasks WHERE id=? AND user_id=?",
        (task_id, uid)
    )

    con.commit()
    con.close()

    return redirect("/tasks")
@app.route("/complete/<int:task_id>")
@login_required
def complete(task_id):
    con = connect_db()
    con.execute(
        "UPDATE tasks SET done=1 WHERE id=? AND user_id=?",
        (task_id,session["user_id"])
    )
    con.commit()
    con.close()
    return redirect("/tasks")

@app.route("/timetable", methods=["GET","POST"])
@login_required

def timetable():
    con = connect_db()
    uid = session["user_id"]

    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        study_time = request.form.get("study_time", "").strip()

        if subject and study_time:
            con.execute(
                "INSERT INTO timetable(subject,study_time,user_id) VALUES(?,?,?)",
                (subject, study_time, uid)
            )
            con.commit()

    rows = con.execute(
        "SELECT id,subject,study_time FROM timetable WHERE user_id=?",
        (uid,)
    ).fetchall()

    con.close()

    items = ""
    for timetable_id, subject, study_time in rows:
        items += f"""
        <li>
            {subject} - {study_time}
            <a href="/edit_timetable/{timetable_id}">Edit</a>
            <a href="/delete_timetable/{timetable_id}"
               onclick="return confirm('Delete this timetable?')">Delete</a>
        </li>
        """

    return page(f"""
    <h2>My Timetable</h2>
    <form method="POST">
        <input name="subject" placeholder="Subject" required>
        <input name="study_time" placeholder="Study time" required>
        <button>Add Timetable</button>
    </form>
    <ul>{items}</ul>
    <a href="/">Home</a>
    """)
@app.route("/edit_timetable/<int:timetable_id>", methods=["GET", "POST"])
@login_required
def edit_timetable(timetable_id):
    con = connect_db()
    uid = session["user_id"]

    item = con.execute(
        "SELECT subject,study_time FROM timetable WHERE id=? AND user_id=?",
        (timetable_id, uid)
    ).fetchone()

    if item is None:
        con.close()
        return redirect("/timetable")

    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        study_time = request.form.get("study_time", "").strip()

        if subject and study_time:
            con.execute(
                "UPDATE timetable SET subject=?, study_time=? WHERE id=? AND user_id=?",
                (subject, study_time, timetable_id, uid)
            )
            con.commit()

        con.close()
        return redirect("/timetable")

    con.close()

    return page(f"""
    <h2>Edit Timetable</h2>
    <form method="POST">
        <input name="subject" value="{item[0]}" required>
        <input name="study_time" value="{item[1]}" required>
        <button>Update Timetable</button>
    </form>
    <a href="/timetable">Back</a>
    """)


@app.route("/delete_timetable/<int:timetable_id>")
@login_required
def delete_timetable(timetable_id):
    con = connect_db()
    uid = session["user_id"]

    con.execute(
        "DELETE FROM timetable WHERE id=? AND user_id=?",
        (timetable_id, uid)
    )

    con.commit()
    con.close()

    return redirect("/timetable")

@app.route("/progress")
@login_required
def progress():
    con = connect_db()
    uid = session["user_id"]

    total = con.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id=?",(uid,)
    ).fetchone()[0]

    completed = con.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id=? AND done=1",
        (uid,)
    ).fetchone()[0]

    con.close()

    percentage = round(completed/total*100) if total else 0

    return page(f"""
    <h2>Study Progress</h2>
    <h3>Completed: {completed}/{total}</h3>
    <h3>Progress: {percentage}%</h3>
    <a href="/">Home</a>
    """)

create_db()

if __name__ == "__main__":
    app.run()