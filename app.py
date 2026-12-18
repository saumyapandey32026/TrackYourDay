# python -m pip freeze > requirements.txt     ignore it, command yaad karne ke liye likha

import os
os.environ['DISABLE_SQLALCHEMY_CEXT'] = '1'

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from models import db, User, StudyLog

# 1. Flask App Initialize karna
app = Flask(__name__)

# Secret Key: Sessions, login cookies, aur flash messages ko secure rakhne ke liye zaroori hai
app.config['SECRET_KEY'] = 'trackyourday_super_secret_key'

# Database Configuration: SQLite file ka naam 'trackyourday.db' hoga
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///trackyourday.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Database ko Flask app se jodne ke liye
db.init_app(app)

# 2. Flask-Login Setup (User sessions manage karne ke liye)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login' # Agar bina login ke koi dashboard khole, toh usko 'login' page par bhej do

# Yeh function har page load par database se current logged-in user ko dhundh kar lata hai
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# App start hone se pehle database tables create karna (agar pehle se nahi bani hain)
with app.app_context():
    db.create_all()


# ==========================================
# 3. ROUTES (Website ke alag-alag pages)
# ==========================================

# ROUTE 1: Home / Landing Page (Bina login wale users ke liye)
@app.route('/')
def home():
    # Agar user pehle se logged-in hai, toh usko landing page ki jagah seedha dashboard par bhej do
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('home.html')


# ROUTE 2: Register (Naya account banane ke liye)
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')

        # Check karo ki email pehle se registered toh nahi hai
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Yeh email pehle se registered hai! Login karo.', 'danger')
            return redirect(url_for('register'))

        # Password ko hash (encrypt) karke save karna (Security ke liye)
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, email=email, password=hashed_password)
        
        db.session.add(new_user) # Database mein add karne ke liye ready karo
        db.session.commit()      # Permanently database mein save karo

        flash('Account ban gaya! Ab login karo.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


# ROUTE 3: Login Page
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        # Database mein email dhundho
        user = User.query.filter_by(email=email).first()

        # Check karo ki user exist karta hai aur password match hota hai
        if user and check_password_hash(user.password, password):
            login_user(user) # User ka session start karo
            return redirect(url_for('dashboard'))
        else:
            flash('Galat email ya password!', 'danger')

    return render_template('login.html')


# ROUTE 4: Logout
@app.route('/logout')
@login_required # Sirf logged-in user hi logout kar sakta hai
def logout():
    logout_user()
    return redirect(url_for('home'))


# ROUTE 5: Dashboard (Current Week ka Form + Table + Graph)
@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    # Agar user ne naya study log submit kiya hai (POST request)
    if request.method == 'POST':
        date_str = request.form.get('date') # Form se date string (YYYY-MM-DD) aayegi
        hours = float(request.form.get('hours'))
        what_i_learned = request.form.get('what_i_learned')

        # String date ko Python Date object mein badalna
        date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()

        # Magic Logic: Date se automatically Year, Month, aur ISO Week Number nikalna
        iso_year, iso_week, _ = date_obj.isocalendar()
        month = date_obj.month

        # Naya StudyLog object banana (sirf current_user.id ke liye)
        new_log = StudyLog(
            date=date_obj,
            year=iso_year,
            month=month,
            week_number=iso_week,
            hours=hours,
            what_i_learned=what_i_learned,
            user_id=current_user.id
        )

        db.session.add(new_log)
        db.session.commit()
        flash('Study log save ho gaya!', 'success')
        return redirect(url_for('dashboard'))

    # GET Request: Aaj ki date se current year aur current week nikalna
    today = datetime.today().date()
    current_year, current_week, _ = today.isocalendar()

    # Database se SIRF current user ke aur SIRF current week ke logs nikalna (Date ke hisab se sorted)
    current_week_logs = StudyLog.query.filter_by(
        user_id=current_user.id,
        year=current_year,
        week_number=current_week
    ).order_by(StudyLog.date.asc()).all()

    # Graph ke liye data prepare karna (Dates ki list aur Hours ki list)
    chart_labels = [log.date.strftime('%d %b (%a)') for log in current_week_logs]
    chart_data = [log.hours for log in current_week_logs]

    return render_template(
        'dashboard.html',
        logs=current_week_logs,
        current_week=current_week,
        current_year=current_year,
        chart_labels=chart_labels,
        chart_data=chart_data,
        today_date=today.strftime('%Y-%m-%d')
    )


# ROUTE 6: History Page (Saalon ka data Month-wise aur Week-wise filter + Graph)
@app.route('/history')
@login_required
def history():
    today = datetime.today().date()
    current_year, current_week, _ = today.isocalendar()

    # URL se filter parameters lena (e.g., /history?year=2026&month=12&week=50)
    selected_year = request.args.get('year', default=current_year, type=int)
    selected_month = request.args.get('month', default=0, type=int) # 0 matlab All Months
    selected_week = request.args.get('week', default=0, type=int)   # 0 matlab All Weeks

    # Base query: Sirf logged-in user ka data aur selected year
    query = StudyLog.query.filter_by(user_id=current_user.id, year=selected_year)

    # Agar user ne specific month select kiya hai
    if selected_month != 0:
        query = query.filter_by(month=selected_month)

    # Agar user ne specific week select kiya hai
    if selected_week != 0:
        query = query.filter_by(week_number=selected_week)

    # Logs ko date ke order mein fetch karna
    filtered_logs = query.order_by(StudyLog.date.asc()).all()

    # Logs ko Week-wise group karna taaki HTML mein har week ka alag table dikhe
    grouped_weeks = {}
    for log in filtered_logs:
        if log.week_number not in grouped_weeks:
            grouped_weeks[log.week_number] = []
        grouped_weeks[log.week_number].append(log)

    # History Graph ke liye data (Selected filter ke logs ka graph)
    chart_labels = [log.date.strftime('%d %b') for log in filtered_logs]
    chart_data = [log.hours for log in filtered_logs]

    # Dropdown mein dikhane ke liye available years nikalna
    all_user_logs = StudyLog.query.filter_by(user_id=current_user.id).all()
    available_years = sorted(list({log.year for log in all_user_logs} | {current_year}), reverse=True)

    return render_template(
        'history.html',
        grouped_weeks=grouped_weeks,
        available_years=available_years,
        selected_year=selected_year,
        selected_month=selected_month,
        selected_week=selected_week,
        chart_labels=chart_labels,
        chart_data=chart_data
    )


# Server run karne ke liye
if __name__ == '__main__':
    app.run(debug=True)
