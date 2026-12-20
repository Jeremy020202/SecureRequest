"""Campos permitidos y validación de datos en el servidor."""
from flask_wtf import FlaskForm
from wtforms import PasswordField, SelectField, StringField, TextAreaField
from wtforms.fields.choices import SelectChoice
from wtforms.validators import DataRequired, Length, Regexp

USERNAME_PATTERN = r"^[a-z0-9][a-z0-9_.-]{2,39}$"


def strip(value):
    return value.strip() if isinstance(value, str) else value


class LoginForm(FlaskForm):
    username = StringField("Usuario", filters=[strip, lambda v: v.lower() if v else v],
                           validators=[DataRequired(), Length(min=3, max=40),
                                       Regexp(USERNAME_PATTERN)])
    password = PasswordField("Contraseña", validators=[DataRequired(), Length(max=128)])


class RequestForm(FlaskForm):
    title = StringField("Título", filters=[strip], validators=[DataRequired(), Length(min=3, max=100)])
    system = StringField("Software o sistema", filters=[strip], validators=[DataRequired(), Length(min=2, max=80)])
    description = TextAreaField("Descripción del cambio", filters=[strip],
                                validators=[DataRequired(), Length(min=10, max=2000)])


class DecisionForm(FlaskForm):
    decision = SelectField("Decisión", choices=[SelectChoice("approved", "Aprobar"), SelectChoice("rejected", "Rechazar")],
                           validators=[DataRequired()])
    observation = TextAreaField("Observación", filters=[strip],
                                validators=[DataRequired(), Length(min=3, max=500)])
