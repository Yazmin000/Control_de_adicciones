from pathlib import Path
from flask import (
    Blueprint,
    render_template,
    render_template_string,
    request,
    redirect,
    url_for,
    session,
    flash,
)
from models.usuario import UsuarioModel

auth_bp = Blueprint('auth', __name__)

_VISTA_REGISTRO = Path(__file__).resolve().parent.parent / 'view' / 'registro.html'


def _render_registro():
    contenido = _VISTA_REGISTRO.read_text(encoding='utf-8')
    return render_template_string(contenido)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        correo = request.form.get('correo', '').strip()
        contrasena = request.form.get('contrasena') or request.form.get('contraseña', '')

        usuario = UsuarioModel.obtener_por_correo(correo)

        if usuario and usuario.get('contraseña') == contrasena:
            if usuario.get('activo') == 0:
                flash("Tu cuenta está inactiva.")
                return redirect(url_for('auth.login'))

            rol = str(usuario.get('rol') or 'cliente').strip().lower()
            es_admin = (rol == 'administrador')

            session['usuario_id'] = usuario['idusuario']
            session['idusuario'] = usuario['idusuario']
            session['correo'] = usuario['correo']
            session['rol'] = rol
            session['es_admin'] = es_admin

            if es_admin:
                return redirect(url_for('admin.dashboard_admin'))
            return redirect(url_for('adicciones.listar_adicciones'))

        flash("Correo o contraseña incorrectos.")
        return redirect(url_for('auth.login'))

    return render_template('login.html')


@auth_bp.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        correo = request.form.get('correo', '').strip()
        contrasena = request.form.get('contrasena') or request.form.get('contraseña', '')

        if not correo or not contrasena:
            flash("Completa tu correo y contraseña para registrarte.")
            return redirect(url_for('auth.registro'))

        try:
            existente = UsuarioModel.obtener_por_correo(correo)
            if existente:
                flash("Ese correo ya está registrado.")
                return redirect(url_for('auth.registro'))

            nuevo_id = UsuarioModel.crear(correo, contrasena, rol='cliente', activo=1)

            session['usuario_id'] = nuevo_id
            session['idusuario'] = nuevo_id
            session['correo'] = correo
            session['rol'] = 'cliente'
            session['es_admin'] = False

            flash("Cuenta creada. Cuéntanos por qué quieres dejar tu adicción.")
            return redirect(url_for('adicciones.por_que_adiccion'))
        except Exception as e:
            flash(f"Error al crear la cuenta: {e}")
            return redirect(url_for('auth.registro'))

    return _render_registro()


@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))