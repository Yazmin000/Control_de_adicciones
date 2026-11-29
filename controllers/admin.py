from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.adiccion import AdiccionModel

admin_bp = Blueprint('admin', __name__)


def solo_admin(f):
    @wraps(f)
    def decorada(*args, **kwargs):
        if 'usuario_id' not in session and 'idusuario' not in session:
            return redirect(url_for('inicio'))
        if session.get('rol') != 'administrador':
            flash("No tienes permisos de administrador.")
            return redirect(url_for('adicciones.listar_adicciones'))
        return f(*args, **kwargs)
    return decorada


@admin_bp.route('/admin/dashboard')
@solo_admin
def dashboard_admin():
    adicciones = AdiccionModel.obtener_todas()
    return render_template(
        'admin/dashboard_admin.html',
        adicciones=adicciones,
        adiccion_editar=None
    )


@admin_bp.route('/admin/adicciones/crear', methods=['POST'])
@solo_admin
def crear_adiccion():
    nombre = request.form.get('nombre', '').strip()
    categoria = request.form.get('categoria', '').strip()
    descripcion = request.form.get('descripcion', '').strip()

    if not nombre or not categoria:
        flash("El nombre y la categoría son obligatorios.")
        return redirect(url_for('admin.dashboard_admin'))

    AdiccionModel.crear(nombre, categoria, descripcion)
    flash("Adicción creada correctamente.")
    return redirect(url_for('admin.dashboard_admin'))


@admin_bp.route('/admin/adicciones/editar/<int:id_adiccion>', methods=['GET', 'POST'])
@solo_admin
def editar_adiccion(id_adiccion):
    adiccion_editar = AdiccionModel.obtener_por_id(id_adiccion)
    if not adiccion_editar:
        flash("La adicción no existe.")
        return redirect(url_for('admin.dashboard_admin'))

    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        categoria = request.form.get('categoria', '').strip()
        descripcion = request.form.get('descripcion', '').strip()

        if not nombre or not categoria:
            flash("El nombre y la categoría son obligatorios.")
            return redirect(url_for('admin.editar_adiccion', id_adiccion=id_adiccion))

        AdiccionModel.actualizar(id_adiccion, nombre, categoria, descripcion)
        flash("Adicción actualizada correctamente.")
        return redirect(url_for('admin.dashboard_admin'))

    adicciones = AdiccionModel.obtener_todas()
    return render_template(
        'admin/dashboard_admin.html',
        adicciones=adicciones,
        adiccion_editar=adiccion_editar
    )


@admin_bp.route('/admin/adicciones/eliminar/<int:id_adiccion>', methods=['POST'])
@solo_admin
def eliminar_adiccion(id_adiccion):
    AdiccionModel.eliminar(id_adiccion)
    flash("Adicción eliminada correctamente.")
    return redirect(url_for('admin.dashboard_admin'))