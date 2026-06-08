from flask import Flask, render_template, request, redirect, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from google.oauth2 import id_token
from google.auth.transport import requests

app = Flask(__name__)

app.secret_key = "your_secret_key_here"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

GOOGLE_CLIENT_ID = "532780691636-ob23u4jmm69r508kthhg1bjcrmcclamc.apps.googleusercontent.com"


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    google_id = db.Column(db.String(100), nullable=True)

    name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True)

    picture = db.Column(
        db.String(500),
        default="https://ui-avatars.com/api/?name=User"
    )
class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200))
    category = db.Column(db.String(100))
    priority = db.Column(db.String(20))
    status = db.Column(db.String(20), default="Pending")

    user_email = db.Column(db.String(120))


@app.route("/")
def login_page():
    return render_template("login.html")


@app.route("/register")
def register_page():
    return render_template("register.html")


@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect("/")

    email = session["user"]

    user = User.query.filter_by(email=email).first()

    tasks = Task.query.filter_by(
        user_email=email
    ).all()

    total = len(tasks)

    completed = len([
        t for t in tasks
        if t.status == "Completed"
    ])

    pending = total - completed

    return render_template(
        "dashboard.html",
        user=user,
        tasks=tasks,
        total=total,
        completed=completed,
        pending=pending
    )


@app.route("/save-user", methods=["POST"])
def save_user():

    name = request.form["name"]
    email = request.form["email"]

    existing = User.query.filter_by(
        email=email
    ).first()

    if existing:
        return "Email already registered"

    avatar = (
        f"https://ui-avatars.com/api/"
        f"?name={name.replace(' ','+')}"
        f"&background=random"
    )

    user = User(
        google_id=None,
        name=name,
        email=email,
        picture=avatar
    )

    db.session.add(user)
    db.session.commit()

    return redirect("/")


@app.route("/login-user", methods=["POST"])
def login_user():

    email = request.form.get("email")

    user = User.query.filter_by(email=email).first()

    if not user:
        return "User not found"

    session["user"] = user.email

    return redirect("/dashboard")



@app.route("/google-login", methods=["POST"])
def google_login():

    try:

        token = request.json["token"]

        user_info = id_token.verify_oauth2_token(
            token,
            requests.Request(),
            GOOGLE_CLIENT_ID
        )

        email = user_info["email"]
        name = user_info["name"]
        picture = user_info.get("picture", "")
        google_id = user_info["sub"]

        user = User.query.filter_by(email=email).first()

        if not user:
            user = User(
                google_id=google_id,
                name=name,
                email=email,
                picture=picture
            )

            db.session.add(user)
            db.session.commit()

        session["user"] = email

        return jsonify({
            "success": True
        })

    except Exception as e:

        print(e)

        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route("/add-task", methods=["POST"])
def add_task():

    if "user" not in session:
        return redirect("/")

    task = Task(
        title=request.form["title"],
        category=request.form["category"],
        priority=request.form["priority"],
        user_email=session["user"]
    )

    db.session.add(task)
    db.session.commit()

    return redirect("/dashboard")

@app.route("/complete-task/<int:id>")
def complete_task(id):

    task = Task.query.get_or_404(id)

    task.status = "Completed"

    db.session.commit()

    return redirect("/dashboard")

@app.route("/delete-task/<int:id>")
def delete_task(id):

    task = Task.query.get_or_404(id)

    db.session.delete(task)

    db.session.commit()

    return redirect("/dashboard")


@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")



with app.app_context():
    db.create_all()



if __name__ == "__main__":
    app.run(debug=True)