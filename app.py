from flask import Flask, render_template, request, redirect, url_for, flash
from models.usuario import UsuarioModel
from controllers.auth import auth_bp
from controllers.adicciones import adicciones_bp
from controllers.admin import admin_bp

app = Flask(__name__, template_folder='view')
app.secret_key = 'clave-secreta-dev'

app.register_blueprint(auth_bp)
app.register_blueprint(adicciones_bp)
app.register_blueprint(admin_bp)


@app.route('/')
def root():
    return redirect(url_for('auth.login'))


@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        correo = request.form.get('correo', '').strip().lower()
        contraseña = request.form.get('contrasena') or request.form.get('contraseña', '')

        if not correo or not contraseña:
            flash('Completa todos los campos.')
            return redirect(url_for('registro'))

        try:
            if UsuarioModel.obtener_por_correo(correo):
                flash('Ese correo ya está registrado.')
                return redirect(url_for('registro'))

            UsuarioModel.crear(correo=correo, contraseña=contraseña, rol='cliente', activo=1)
            flash('Cuenta creada correctamente. Ya puedes iniciar sesión.')
            return redirect(url_for('auth.login'))
        except Exception as e:
            flash(f'No se pudo guardar en la base de datos: {e}')
            return redirect(url_for('registro'))

    return render_template('registro.html')


if __name__ == '__main__':
    app.run(debug=True)