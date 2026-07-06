import os
import uuid
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Secret key
app.secret_key = "dev-secret-key-change-this"

# Database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///votingsystem.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Upload folder
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)


# ---------------- DATABASE MODEL ----------------
class UserData(db.Model):
    __tablename__ = 'userdata'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    mobile = db.Column(db.String(10), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    photo = db.Column(db.String(255), default="default.png")
    standard = db.Column(db.String(20), nullable=False)  # Voter / Candidate
    status = db.Column(db.Integer, default=0)  # 0 = not voted, 1 = voted
    votes = db.Column(db.Integer, default=0)


# ---------------- HOME ----------------
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


# ---------------- REGISTER ----------------
@app.route('/register', methods=['POST'])
def register():
    username = request.form.get('username')
    mobile = request.form.get('mobile')
    password = request.form.get('password')
    cpassword = request.form.get('cpassword')
    std = request.form.get('std')

    if password != cpassword:
        flash("Passwords do not match", "danger")
        return redirect(url_for('registration_page'))

    existing = UserData.query.filter_by(mobile=mobile).first()
    if existing:
        flash("User already exists with this mobile", "danger")
        return redirect(url_for('registration_page'))

    file = request.files.get('photo')
    filename = "default.png"

    if file and file.filename != "":
        filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

    hashed_password = generate_password_hash(password)

    user = UserData(
        username=username,
        mobile=mobile,
        password=hashed_password,
        photo=filename,
        standard=std
    )

    db.session.add(user)
    db.session.commit()

    flash("Registration successful!", "success")
    return redirect(url_for('index'))


# ---------------- LOGIN ----------------
@app.route('/login', methods=['POST'])
def login():
    mobile = request.form.get('mobile')
    password = request.form.get('password')
    std = request.form.get('std')

    user = UserData.query.filter_by(mobile=mobile).first()

    if user and user.standard == std and check_password_hash(user.password, password):
        session['user_id'] = user.id
        return redirect(url_for('dashboard'))

    flash("Invalid Credentials", "danger")
    return redirect(url_for('index'))


# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))

    user = db.session.get(UserData, session['user_id'])
    candidates = UserData.query.filter_by(standard='Candidate').all()

    return render_template('dashboard.html', user=user, candidates=candidates)


# ---------------- VOTE ----------------
@app.route('/vote', methods=['POST'])
def vote():
    if 'user_id' not in session:
        return redirect(url_for('index'))

    user = db.session.get(UserData, session['user_id'])
    candidate_id = request.form.get('candidateid')
    candidate = db.session.get(UserData, candidate_id)

    if user.standard != "Voter":
        flash("Only voters can vote", "danger")
        return redirect(url_for('dashboard'))

    if user.status == 1:
        flash("You have already voted", "warning")
        return redirect(url_for('dashboard'))

    if user.id == candidate.id:
        flash("You cannot vote for yourself", "danger")
        return redirect(url_for('dashboard'))

    if candidate:
        candidate.votes += 1
        user.status = 1
        db.session.commit()
        flash("Vote successful!", "success")
    else:
        flash("Candidate not found", "danger")

    return redirect(url_for('dashboard'))


# ---------------- RESULTS ----------------
@app.route('/results')
def results():
    candidates = UserData.query.filter_by(standard='Candidate') \
        .order_by(UserData.votes.desc()).all()

    return render_template('results.html', candidates=candidates)


# ---------------- REGISTRATION PAGE ----------------
@app.route('/registration')
def registration_page():
    return render_template('registration.html')


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


# ---------------- RUN APP ----------------
if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(debug=True)