
from flask_wtf import FlaskForm

from wtforms import (
    StringField,
    PasswordField,
    SubmitField,
    TextAreaField
)

from wtforms.validators import (
    InputRequired,
    Email,
    Length
)


class RegisterForm(FlaskForm):
    email = StringField(
        'Email',
        validators=[
            InputRequired(),
            Email(),
            Length(max=150)
        ]
    )

    password = PasswordField(
        'Password',
        validators=[
            InputRequired(),
            Length(min=8, max=256)
        ]
    )

    submit = SubmitField('Register')


class LoginForm(FlaskForm):
    email = StringField(
        'Email',
        validators=[
            InputRequired(),
            Email(),
            Length(max=150)
        ]
    )

    password = PasswordField(
        'Password',
        validators=[
            InputRequired()
        ]
    )

    submit = SubmitField('Login')


class ContactForm(FlaskForm):
    full_name = StringField(
        'Full Name',
        validators=[
            InputRequired(),
            Length(min=2, max=150)
        ]
    )

    email = StringField(
        'Email Address',
        validators=[
            InputRequired(),
            Email(),
            Length(max=150)
        ]
    )

    subject = StringField(
        'Subject',
        validators=[
            InputRequired(),
            Length(min=3, max=200)
        ]
    )

    message = TextAreaField(
        'Message',
        validators=[
            InputRequired(),
            Length(min=10, max=5000)
        ]
    )

    submit = SubmitField('Submit Inquiry')
