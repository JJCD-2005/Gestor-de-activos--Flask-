# =================================================================
# src/anuncio/forms.py (VERSION CON STATUS DUE DATE)
# =================================================================
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, FloatField, SelectField, IntegerField, DateField 
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, NumberRange, Optional 
from .models import User, Asset 
from slugify import slugify 
from datetime import date 

# Formulario de Login (código omitido por brevedad)
class LoginForm(FlaskForm):
    username = StringField('Usuario', validators=[
        DataRequired(message="El nombre de usuario es obligatorio"), 
        Length(min=4, max=25)
    ])
    password = PasswordField('Contraseña', validators=[
        DataRequired(message="La contraseña es obligatoria")
    ])
    submit = SubmitField('Iniciar Sesión')

# Formulario de Registro (código omitido por brevedad)
class SignupForm(FlaskForm):
    username = StringField('Usuario', validators=[
        DataRequired(message="El nombre de usuario es obligatorio"), 
        Length(min=4, max=25)
    ])
    email = StringField('Email', validators=[
        DataRequired(message="El Email es obligatorio"), 
        Email(message="Formato de Email inválido")
    ])
    nit = StringField('NIT', validators=[
        DataRequired(message="El NIT es obligatorio"), 
        Length(min=5, max=20)
    ])
    password = PasswordField('Contraseña', validators=[
        DataRequired(message="La contraseña es obligatoria"),
        Length(min=6, message="La contraseña debe tener al menos 6 caracteres")
    ])
    confirm_password = PasswordField('Confirmar Contraseña', validators=[
        DataRequired(message="Confirma la contraseña"),
        EqualTo('password', message='Las contraseñas no coinciden')
    ])
    submit = SubmitField('Registrar Cuenta')


# Formulario de Registro de Activo 
class AssetForm(FlaskForm):
    title = StringField('Título del Activo', validators=[
        DataRequired(message="El título es obligatorio"), 
        Length(max=100)
    ])
    
    purchase_date = DateField('Fecha de Compra', format='%Y-%m-%d', default=date.today, validators=[
        DataRequired(message="La fecha de compra es obligatoria")
    ])
    location = StringField('Ubicación del Activo', validators=[
        DataRequired(message="La ubicación es obligatoria"), 
        Length(max=100)
    ])
    
    description = TextAreaField('Descripción Detallada', validators=[
        DataRequired(message="La descripción es obligatoria")
    ])
    purchase_value = FloatField('Valor de Compra ($)', validators=[
        DataRequired(message="El valor es obligatorio"),
        NumberRange(min=0.01, message="El valor debe ser positivo")
    ])
    life_expectancy_years = IntegerField('Vida Útil Estimada (Años)', validators=[
        DataRequired(message="La vida útil es obligatoria"),
        NumberRange(min=1, max=100, message="La vida útil debe estar entre 1 y 100 años")
    ])
    current_status = SelectField('Estado Actual', choices=[
        ('Activo', 'Activo'),
        ('Remodelación', 'Remodelación'),
        ('Reparación', 'Reparación'),
        ('Venta', 'Venta'),
        ('Baja', 'Baja')
    ], validators=[DataRequired()])
    
    submit = SubmitField('Registrar Activo')

# Formulario para Cambiar el Estado 
class ChangeStatusForm(FlaskForm):
    new_status = SelectField('Nuevo Estado', choices=[
        ('Activo', 'Activo'),
        ('Remodelación', 'Remodelación'),
        ('Reparación', 'Reparación'),
        ('Venta', 'Venta'),
        ('Baja', 'Baja')
    ], validators=[DataRequired(message="Debe seleccionar un estado")])
    
    # ***********************************
    # * NUEVO CAMPO DE FECHA LÍMITE *
    # ***********************************
    status_due_date = DateField('Fecha Límite (Opcional)', format='%Y-%m-%d', validators=[Optional()])

    submit = SubmitField('Cambiar Estado')