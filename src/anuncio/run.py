# =================================================================
# src/anuncio/run.py (VERSION CON STATUS DUE DATE Y AUTORESTORE)
# =================================================================
from datetime import datetime, date
from flask import render_template, redirect, url_for, flash, request 
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from slugify import slugify 
from werkzeug.security import generate_password_hash, check_password_hash
import os

from . import db, create_app 
from .forms import LoginForm, SignupForm, AssetForm, ChangeStatusForm
from .models import User, Asset, AssetHistory

# 1. Crea la instancia de la aplicación
app = create_app()

# 2. Inicializa LoginManager (código omitido por brevedad)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'
login_manager.login_message = 'Por favor, inicia sesión para acceder a esta página.'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id)) 

# **********************************************
# * FUNCIÓN DE CHEQUEO AUTOMÁTICO DE FECHAS *
# **********************************************
def check_status_due_dates():
    """
    Verifica los activos con fecha límite de estado vencida y los cambia a 'Activo'.
    """
    today = date.today()
    
    # Busca activos cuyo status_due_date sea menor o igual a hoy
    # y cuyo estado actual NO sea 'Activo' ni 'Baja' ni 'Venta'
    expired_assets = Asset.query.filter(
        Asset.status_due_date <= today,
        Asset.current_status.notin_(['Activo', 'Baja', 'Venta'])
    ).all()
    
    if not expired_assets:
        return 0 # No hay cambios que hacer
        
    count = 0
    
    # Intentamos usar el primer usuario (ID 1) para el registro de historial, si existe
    system_user = User.query.first()
    # Usar el ID del primer usuario si existe, de lo contrario, asumir ID 1 para el sistema
    user_id_for_history = system_user.id if system_user else 1 
        
    for asset in expired_assets:
        # 1. Registrar el cambio en el historial (el sistema como usuario)
        new_history = AssetHistory(
            asset_id=asset.id,
            user_id=user_id_for_history, 
            old_status=asset.current_status,
            new_status='Activo',
        )
        db.session.add(new_history)
        
        # 2. Actualizar el activo principal
        asset.current_status = 'Activo'
        asset.status_due_date = None # Limpiamos la fecha límite después de la restauración
        
        count += 1
        app.logger.info(f"Activo ID {asset.id} restaurado a Activo por fecha límite vencida.")
        
    if count > 0:
        db.session.commit()
        flash(f'¡El sistema ha restaurado {count} activo(s) a "Activo" por haber expirado su fecha límite!', 'success')
        
    return count


# **********************************************
# * RUTAS DE LA APLICACIÓN *
# **********************************************

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm() 
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            flash(f'¡Bienvenido, {user.username}!', 'success')
            next_page = request.args.get('next') 
            # solo rutas internas, para no redirigir a otros sitios
            if not next_page or not next_page.startswith('/') or next_page.startswith(('//', '/\\')):
                next_page = url_for('index')
            return redirect(next_page)
        flash('Nombre de usuario o contraseña incorrectos.', 'danger')
    return render_template('login_form.html', form=form) 

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if app.config['DEMO_MODE']:
        flash('El registro está desactivado en la demo. Usa el usuario de prueba.', 'info')
        return redirect(url_for('login'))
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = SignupForm()
    if form.validate_on_submit():
        new_user = User(
            username=form.username.data,
            email=form.email.data,
            nit=form.nit.data,
            password_hash=generate_password_hash(form.password.data)
        )
        db.session.add(new_user)
        db.session.commit()
        flash('¡Tu cuenta ha sido creada exitosamente! Por favor, inicia sesión.', 'success')
        return redirect(url_for('login'))
    return render_template('signup_form.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Has cerrado sesión exitosamente.', 'info')
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    # ***********************************
    # * EJECUTAR CHEQUEO AUTOMÁTICO *
    # ***********************************
    check_status_due_dates() 
    # ***********************************
    
    assets = Asset.query.all() 
    summary = {
        'total_assets': len(assets),
        'total_value': sum(a.purchase_value for a in assets if a.purchase_value is not None),
        'active_assets': 0,
        'active_value': 0.0,
        'repair_remodel_assets': 0, 
        'repair_remodel_value': 0.0,
    }
    for asset in assets:
        value = float(asset.purchase_value) if asset.purchase_value is not None else 0.0
        status = asset.current_status.lower().replace(' ', '').replace('ó', 'o') if asset.current_status else ''
        if status == 'activo':
            summary['active_assets'] += 1
            summary['active_value'] += value
        elif status in ['reparacion', 'remodelacion']:
            summary['repair_remodel_assets'] += 1
            summary['repair_remodel_value'] += value
    return render_template('index.html', assets=assets, summary=summary)


@app.route('/register-asset', methods=['GET', 'POST'])
@login_required
def register_asset():
    form = AssetForm()
    
    if form.validate_on_submit():
        new_slug = slugify(form.title.data)
        initial_status = form.current_status.data 
        
        try:
            new_asset = Asset(
                title=form.title.data,
                slug=new_slug, 
                description=form.description.data, 
                life_expectancy_years=form.life_expectancy_years.data, 
                current_status=initial_status,
                purchase_value=form.purchase_value.data,
                
                purchase_date=form.purchase_date.data, 
                location=form.location.data,
                
                user_id=current_user.id,
                registration_date=datetime.utcnow()
            )
            db.session.add(new_asset)
            db.session.flush() 

            # Registrar el estado inicial en el historial 
            initial_history = AssetHistory(
                asset_id=new_asset.id,
                user_id=current_user.id,
                old_status=None, 
                new_status=initial_status
            )
            db.session.add(initial_history)
            
            db.session.commit()
            flash(f'¡Activo "{form.title.data}" registrado con éxito! Estado inicial: {initial_status}', 'success')
            return redirect(url_for('asset_view', slug=new_slug))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(e)
            flash('No se pudo registrar el activo. Revisa que no exista otro con el mismo título.', 'danger')
            
    return render_template('ad_form.html', form=form) 


@app.route('/asset/<slug>')
@login_required
def asset_view(slug):
    asset = Asset.query.filter_by(slug=slug).first_or_404()
    # Inicializamos el formulario de cambio de estado
    form = ChangeStatusForm()
    # Rellenar el campo de fecha límite en la vista si ya existe un valor
    if asset.status_due_date:
        form.status_due_date.data = asset.status_due_date

    return render_template('asset_view.html', asset=asset, form=form)


@app.route('/asset/<slug>/change-status', methods=['POST'])
@login_required
def change_status(slug):
    asset = Asset.query.filter_by(slug=slug).first_or_404()
    form = ChangeStatusForm()
    
    if form.validate_on_submit():
        new_status = form.new_status.data
        due_date = form.status_due_date.data 
        old_status = asset.current_status
        
        # Comprobar si realmente hubo un cambio en el estado O en la fecha límite
        if new_status == old_status and due_date == asset.status_due_date:
            flash('No se detectaron cambios en el estado o la fecha límite.', 'warning')
            return redirect(url_for('asset_view', slug=slug))
            
        try:
            # 1. Actualizar el estado y la fecha límite del activo principal
            asset.current_status = new_status
            
            # Guardar la fecha límite. Si el nuevo estado es 'Activo', la fecha límite debe ser NULL.
            asset.status_due_date = due_date if new_status != 'Activo' else None
            
            # 2. Registrar el cambio en el historial
            # Solo registrar cambio en historial si el estado *realmente* cambió
            if new_status != old_status:
                new_history = AssetHistory(
                    asset_id=asset.id,
                    user_id=current_user.id,
                    old_status=old_status,
                    new_status=new_status
                )
                db.session.add(new_history)
                flash_message = f'Estado del activo "{asset.title}" cambiado a "{new_status}" con éxito.'
            else:
                flash_message = f'Fecha límite del activo "{asset.title}" actualizada con éxito.'

            db.session.commit()
            flash(flash_message, 'success')
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(e)
            flash('No se pudo cambiar el estado.', 'danger')
            
    # Redirigir siempre a la vista del activo después de la acción
    return redirect(url_for('asset_view', slug=slug))


# **********************************************
# * Inicialización de la Aplicación *
# **********************************************

def seed_demo():
    """Usuario y activos ficticios para la demo pública."""
    if User.query.first():
        return
    user = User(username='demo', password_hash=generate_password_hash('demo1234'))
    db.session.add(user)
    db.session.flush()
    samples = [
        ('Portátil de oficina', 'Bodega A', 2800000, 'Activo'),
        ('Switch de 48 puertos', 'Cuarto de redes', 3500000, 'Activo'),
        ('Impresora multifunción', 'Recepción', 900000, 'Reparación'),
    ]
    for title, location, value, status in samples:
        db.session.add(Asset(title=title, slug=slugify(title), description='Activo de ejemplo.',
                             location=location, purchase_value=value, current_status=status,
                             user_id=user.id))
    db.session.commit()


with app.app_context():
    db.create_all()
    if app.config['DEMO_MODE']:
        seed_demo()
            
if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')