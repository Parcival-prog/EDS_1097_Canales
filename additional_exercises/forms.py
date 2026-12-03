from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SelectField, SubmitField
from wtforms.validators import InputRequired, Email, Length, Optional


class RegisterForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email(), Length(max=150)])
    password = PasswordField('Password', validators=[InputRequired(), Length(min=4)])
    role = SelectField(
        'Role',
        choices=[('viewer', 'Viewer (Read-Only)'), ('admin', 'Admin (Manage Students)')],
        default='viewer'
    )
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email()])
    password = PasswordField('Password', validators=[InputRequired()])
    submit = SubmitField('Login')

class ProfileForm(FlaskForm):
    display_name = StringField('Display Name', validators=[InputRequired(), Length(min=1, max=100)])
    profile_image = FileField(
        'Profile Picture (.jpg, .jpeg, .png)',
        validators=[
            Optional(),
            FileAllowed(['jpg', 'jpeg', 'png'], 'Only .jpg, .jpeg, and .png files are allowed.')
        ]
    )
    submit = SubmitField('Update Profile')