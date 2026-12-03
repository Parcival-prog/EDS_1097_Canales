import os
import mimetypes
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from forms import RegisterForm, LoginForm, ProfileForm
from models import db, User, Student

app = Flask(__name__, instance_relative_config=True)

UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}
ALLOWED_MIME_TYPES = {'image/jpeg', 'image/png'}

app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024  # 2 MB limit

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def is_valid_image_upload(file_storage):
    if not file_storage or not file_storage.filename:
        return False, None

    safe_name = secure_filename(file_storage.filename)
    if not safe_name or not allowed_file(safe_name):
        return False, "Invalid file extension. Only .jpg, .jpeg, and .png are allowed."

    mime_type = file_storage.mimetype
    guessed_mime, _ = mimetypes.guess_type(safe_name)
    if mime_type not in ALLOWED_MIME_TYPES or guessed_mime not in ALLOWED_MIME_TYPES:
        return False, "Invalid image MIME type detected."

    return True, None


@app.route('/')
def home():
    return render_template('home.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact')
def contact():
    return render_template('contact.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data.strip()).first()
        if existing_user:
            flash("Email already registered.")
            return redirect(url_for('register'))

        hashed_pw = generate_password_hash(form.password.data)
        default_display = form.email.data.split('@')[0]
        user = User(
            email=form.email.data.strip(),
            password=hashed_pw,
            role=form.role.data,
            display_name=default_display
        )
        db.session.add(user)
        db.session.commit()
        flash(f"Registration successful! Role assigned: {user.role}.")
        return redirect(url_for('login'))

    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip()).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash(f"Logged in successfully as {user.email} ({user.role}).")
            return redirect(url_for('students'))
        flash("Invalid email or password.")

    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('home'))


@app.route('/students')
@login_required
def students():
    student_list = Student.query.order_by(Student.full_name).all()
    return render_template('students.html', students=student_list, user=current_user)


@app.route('/add-student', methods=['POST'])
@login_required
def add_student():
    if current_user.role != 'admin':
        flash("Permission denied: Only admin users can add student records.")
        return redirect(url_for('students'))

    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()

    if not name or not email:
        flash("Full name and email are required.")
        return redirect(url_for('students'))

    if Student.query.filter_by(email=email).first():
        flash("A student with that email already exists.")
        return redirect(url_for('students'))

    student = Student(full_name=name, email=email)
    db.session.add(student)
    db.session.commit()
    flash("Student added successfully.")
    return redirect(url_for('students'))


@app.route('/delete-student/<int:id>')
@login_required
def delete_student(id):
    if current_user.role != 'admin':
        flash("Permission denied: Only admin users can delete student records.")
        return redirect(url_for('students'))

    student = Student.query.get_or_404(id)
    db.session.delete(student)
    db.session.commit()
    flash("Student deleted successfully.")
    return redirect(url_for('students'))


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = User.query.get_or_404(current_user.id)
    form = ProfileForm(obj=user)

    if form.validate_on_submit():
        user.display_name = form.display_name.data.strip()

        uploaded_file = form.profile_image.data
        if uploaded_file and uploaded_file.filename:
            is_valid, error_msg = is_valid_image_upload(uploaded_file)
            if not is_valid:
                flash(error_msg)
                return render_template('profile.html', form=form, user=user)

            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            safe_filename = secure_filename(uploaded_file.filename)
            unique_filename = f"user_{user.id}_{safe_filename}"
            save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            uploaded_file.save(save_path)
            user.image_filename = unique_filename

        db.session.commit()
        flash("Profile updated successfully!")
        return redirect(url_for('profile'))

    return render_template('profile.html', form=form, user=user)


if __name__ == '__main__':
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    with app.app_context():
        db.create_all()
    app.run(debug=True)