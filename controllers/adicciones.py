from datetime import date, datetime, timedelta
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from models.adiccion import AdiccionModel
from config import obtener_conexion

adicciones_bp = Blueprint('adicciones', __name__)


def _id_usuario_actual():
    return session.get('idusuario') or session.get('usuario_id')


def _usuario_tiene_motivo(idusuario):
    conn = obtener_conexion()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT idmotivo
        FROM motivo_inicio_usuario
        WHERE idusuario = %s
        LIMIT 1
        """,
        (idusuario,),
    )
    existente = cursor.fetchone()
    cursor.close()
    conn.close()
    return bool(existente)


@adicciones_bp.route('/por-que-adiccion', methods=['GET', 'POST'])
def por_que_adiccion():
    idusuario = _id_usuario_actual()
    if not idusuario:
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        por_que = request.form.get('motivo_inicio', '').strip()
        if not por_que:
            flash('Escribe por qué quieres dejar tu adicción antes de continuar.')
            return redirect(url_for('adicciones.por_que_adiccion'))

        try:
            conn = obtener_conexion()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO motivo_inicio_usuario (idusuario, por_que_empezo)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE por_que_empezo = VALUES(por_que_empezo)
                """,
                (idusuario, por_que),
            )
            conn.commit()
            cursor.close()
            conn.close()
            flash('Tu motivo quedó guardado. Ya puedes continuar al catálogo.')
            return redirect(url_for('adicciones.listar_adicciones'))
        except Exception as e:
            flash(f'Error al guardar tu motivo: {e}')
            return redirect(url_for('adicciones.por_que_adiccion'))

    try:
        if _usuario_tiene_motivo(idusuario):
            return redirect(url_for('adicciones.listar_adicciones'))
    except Exception as e:
        flash(f'No se pudo verificar tu registro inicial: {e}')

    return render_template('cliente/por_que_adiccion.html')


@adicciones_bp.route('/guardar-motivo-inicio', methods=['POST'])
def guardar_motivo_inicio():
    return por_que_adiccion()


@adicciones_bp.route('/adicciones', methods=['GET', 'POST'])
def listar_adicciones():
    idusuario = _id_usuario_actual()
    if not idusuario:
        return redirect(url_for('auth.login'))

    try:
        if not _usuario_tiene_motivo(idusuario):
            return redirect(url_for('adicciones.por_que_adiccion'))
    except Exception as e:
        flash(f'No se pudo verificar tu motivo inicial: {e}')

    if request.method == 'POST':
        id_adiccion = request.form.get('id_adiccion', '').strip()
        unidad_tiempo = request.form.get('unidad_tiempo', 'dias').strip()
        tiempo_raw = request.form.get('tiempo_valor', '').strip()
        motivo_form = request.form.get('motivo_inicio', '').strip()

        if not id_adiccion or not tiempo_raw:
            flash('Selecciona una adicción e indica el tiempo.')
            return redirect(url_for('adicciones.listar_adicciones'))

        try:
            cantidad = int(tiempo_raw)
            if cantidad < 0:
                flash('El tiempo no puede ser negativo.')
                return redirect(url_for('adicciones.listar_adicciones'))

            hoy = date.today()
            if unidad_tiempo == 'años':
                fecha_calc = hoy - timedelta(days=cantidad * 365)
            else:
                unidad_tiempo = 'dias'
                fecha_calc = hoy - timedelta(days=cantidad)

            conn = obtener_conexion()
            cursor = conn.cursor(dictionary=True)

            # Actualizar/guardar motivo si viene del formulario
            if motivo_form:
                cursor_motivo = conn.cursor()
                cursor_motivo.execute(
                    """
                    INSERT INTO motivo_inicio_usuario (idusuario, por_que_empezo)
                    VALUES (%s, %s)
                    ON DUPLICATE KEY UPDATE por_que_empezo = VALUES(por_que_empezo)
                    """,
                    (idusuario, motivo_form),
                )
                cursor_motivo.close()

            # Evitar que el mismo usuario registre dos veces la misma adicción
            cursor.execute(
                """
                SELECT idmetas_del_usuario
                FROM metas_del_usuario
                WHERE usuario_idusuario = %s AND `Adicción_idAdicción` = %s
                LIMIT 1
                """,
                (idusuario, int(id_adiccion)),
            )
            existente = cursor.fetchone()
            cursor.close()

            if existente:
                conn.close()
                flash('Ya tienes registrada esa adicción.')
                return redirect(url_for('adicciones.listar_adicciones'))

            cursor = conn.cursor()

            # 1) Insertar en fecha_de_inicio
            cursor.execute(
                """
                INSERT INTO fecha_de_inicio (dia_de_inicio, mes_de_inidio, `año_de_inicio`)
                VALUES (%s, %s, %s)
                """,
                (fecha_calc, fecha_calc, fecha_calc),
            )

            # 2) Insertar en metas_del_usuario
            cursor.execute(
                """
                INSERT INTO metas_del_usuario (
                    fecha_de_inicio, estado, usuario_idusuario, `Adicción_idAdicción`
                )
                VALUES (%s, %s, %s, %s)
                """,
                (fecha_calc, 'activa', idusuario, int(id_adiccion)),
            )

            conn.commit()
            cursor.close()
            conn.close()

            flash('Adicción y tiempo guardados correctamente.')
        except Exception as e:
            flash(f'Error al guardar: {e}')

        return redirect(url_for('adicciones.listar_adicciones'))

    adicciones = AdiccionModel.obtener_todas()
    mis_adicciones = []
    registros_recientes = []
    ids_registrados = []
    motivo_inicio = None
    dias_limpio = 0

    try:
        conn = obtener_conexion()
        cursor = conn.cursor(dictionary=True)

        # Obtener el motivo inicial guardado por el usuario
        cursor.execute(
            """
            SELECT por_que_empezo
            FROM motivo_inicio_usuario
            WHERE idusuario = %s
            LIMIT 1
            """,
            (idusuario,),
        )
        fila_motivo = cursor.fetchone()
        if fila_motivo:
            motivo_inicio = fila_motivo.get('por_que_empezo')

        # Contar días distintos con consumo_evitado = 1 en registros_diarios para el usuario
        cursor.execute(
            """
            SELECT COUNT(DISTINCT rd.fecha) AS total_dias_limpio
            FROM registros_diarios rd
            INNER JOIN metas_del_usuario m
                ON rd.id_de_la_meta = m.idmetas_del_usuario
            WHERE m.usuario_idusuario = %s
              AND rd.consumo_evitado = 1
            """,
            (idusuario,),
        )
        fila_limpio = cursor.fetchone()
        if fila_limpio:
            dias_limpio = int(fila_limpio.get('total_dias_limpio') or 0)

        cursor.execute(
            """
            SELECT m.idmetas_del_usuario, m.fecha_de_inicio, m.estado,
                   m.`Adicción_idAdicción` AS id_adiccion,
                   a.nombre, a.categoria, a.descripcion
            FROM metas_del_usuario m
            INNER JOIN `adicción` a ON m.`Adicción_idAdicción` = a.`idAdicción`
            WHERE m.usuario_idusuario = %s
            ORDER BY m.idmetas_del_usuario DESC
            """,
            (idusuario,),
        )
        filas = cursor.fetchall()
        hoy = date.today()
        for f in filas:
            if f.get('id_adiccion') is not None:
                ids_registrados.append(f['id_adiccion'])
            fecha_ini = f.get('fecha_de_inicio')
            if isinstance(fecha_ini, date):
                dias_transcurridos = max((hoy - fecha_ini).days, 0)
                if dias_transcurridos >= 365:
                    f['tiempo_texto'] = f"{dias_transcurridos // 365} año(s)"
                else:
                    f['tiempo_texto'] = f"{dias_transcurridos} día(s)"
            else:
                f['tiempo_texto'] = "Sin fecha"
            mis_adicciones.append(f)

        # Cargar los últimos registros diarios del usuario para mostrarlos en /adicciones
        cursor.execute(
            """
            SELECT rd.idregistros_diarios, rd.fecha, rd.consumo_evitado, rd.id_de_la_meta,
                   a.nombre, a.categoria, bd.como_se_sintio
            FROM registros_diarios rd
            INNER JOIN metas_del_usuario m ON rd.id_de_la_meta = m.idmetas_del_usuario
            INNER JOIN `adicción` a ON m.`Adicción_idAdicción` = a.`idAdicción`
            LEFT JOIN bitacora_diaria bd ON bd.idregistro_diario = rd.idregistros_diarios
            WHERE m.usuario_idusuario = %s
            ORDER BY rd.fecha DESC, rd.idregistros_diarios DESC
            LIMIT 8
            """,
            (idusuario,),
        )
        registros_recientes = cursor.fetchall()

        cursor.close()
        conn.close()
    except Exception as e:
        flash(f'No se pudieron cargar tus adicciones: {e}')

    return render_template(
        'cliente/catalogo_adicciones.html',
        adicciones=adicciones,
        mis_adicciones=mis_adicciones,
        registros_recientes=registros_recientes,
        ids_registrados=ids_registrados,
        motivo_inicio=motivo_inicio,
        dias_limpio=dias_limpio,
    )


@adicciones_bp.route('/metas', methods=['GET', 'POST'])
def mis_metas():
    idusuario = _id_usuario_actual()
    if not idusuario:
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        id_meta = request.form.get('id_meta', '').strip()
        tipo_meta = request.form.get('tipo_meta', '').strip()
        detalle_meta = request.form.get('detalle_meta', '').strip()

        if not id_meta or not tipo_meta:
            flash('Selecciona un objetivo para tu meta.')
            return redirect(url_for('adicciones.mis_metas'))

        estado_final = f"{tipo_meta}: {detalle_meta}" if detalle_meta else tipo_meta
        estado_final = estado_final[:100]

        try:
            conn = obtener_conexion()
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE metas_del_usuario
                SET estado = %s
                WHERE idmetas_del_usuario = %s AND usuario_idusuario = %s
                """,
                (estado_final, int(id_meta), idusuario),
            )
            conn.commit()
            cursor.close()
            conn.close()
            flash('Tu meta se actualizó correctamente.')
        except Exception as e:
            flash(f'Error al actualizar la meta: {e}')

        return redirect(url_for('adicciones.mis_metas'))

    metas = []
    try:
        conn = obtener_conexion()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT m.idmetas_del_usuario, m.fecha_de_inicio, m.estado,
                   a.nombre, a.categoria, a.descripcion
            FROM metas_del_usuario m
            INNER JOIN `adicción` a ON m.`Adicción_idAdicción` = a.`idAdicción`
            WHERE m.usuario_idusuario = %s
            ORDER BY m.idmetas_del_usuario DESC
            """,
            (idusuario,),
        )
        filas = cursor.fetchall()
        hoy = date.today()
        for f in filas:
            fecha_ini = f.get('fecha_de_inicio')
            if isinstance(fecha_ini, date):
                dias = max((hoy - fecha_ini).days, 0)
                f['tiempo_texto'] = f"{dias // 365} año(s)" if dias >= 365 else f"{dias} día(s)"
            else:
                f['tiempo_texto'] = "Sin fecha"
            metas.append(f)

        cursor.close()
        conn.close()
    except Exception as e:
        flash(f'Error al cargar tus metas: {e}')

    return render_template('cliente/mis_metas.html', metas=metas)


@adicciones_bp.route('/recaidas', methods=['GET', 'POST'])
def recaidas():
    idusuario = _id_usuario_actual()
    if not idusuario:
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        id_meta_raw = request.form.get('id_meta', '').strip()
        fecha_hora_raw = request.form.get('fecha_hora', '').strip()

        if not id_meta_raw:
            flash('Selecciona la meta o adicción de la recaída.')
            return redirect(url_for('adicciones.recaidas'))

        try:
            id_meta = int(id_meta_raw)

            if fecha_hora_raw:
                fecha_recaida = datetime.fromisoformat(fecha_hora_raw).date()
            else:
                fecha_recaida = date.today()

            conn = obtener_conexion()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT idmetas_del_usuario
                FROM metas_del_usuario
                WHERE idmetas_del_usuario = %s AND usuario_idusuario = %s
                LIMIT 1
                """,
                (id_meta, idusuario),
            )
            meta_valida = cursor.fetchone()
            cursor.close()

            if not meta_valida:
                conn.close()
                flash('Esa meta no corresponde a tu usuario.')
                return redirect(url_for('adicciones.recaidas'))

            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO `recaídas` (fecha_hora, metas_del_usuario_idmetas_del_usuario)
                VALUES (%s, %s)
                """,
                (fecha_recaida, id_meta),
            )
            conn.commit()
            cursor.close()
            conn.close()

            flash('Recaída registrada correctamente.')
        except Exception as e:
            flash(f'Error al registrar la recaída: {e}')

        return redirect(url_for('adicciones.recaidas'))

    metas_usuario = []
    historial = []

    try:
        conn = obtener_conexion()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT m.idmetas_del_usuario, m.estado, a.nombre, a.categoria
            FROM metas_del_usuario m
            INNER JOIN `adicción` a ON m.`Adicción_idAdicción` = a.`idAdicción`
            WHERE m.usuario_idusuario = %s
            ORDER BY m.idmetas_del_usuario DESC
            """,
            (idusuario,),
        )
        metas_usuario = cursor.fetchall()

        cursor.execute(
            """
            SELECT r.`idrecaídas`, r.fecha_hora, r.metas_del_usuario_idmetas_del_usuario,
                   m.estado, a.nombre, a.categoria
            FROM `recaídas` r
            INNER JOIN metas_del_usuario m
                ON r.metas_del_usuario_idmetas_del_usuario = m.idmetas_del_usuario
            INNER JOIN `adicción` a
                ON m.`Adicción_idAdicción` = a.`idAdicción`
            WHERE m.usuario_idusuario = %s
            ORDER BY r.fecha_hora DESC, r.`idrecaídas` DESC
            """,
            (idusuario,),
        )
        historial = cursor.fetchall()

        cursor.close()
        conn.close()
    except Exception as e:
        flash(f'Error al cargar recaídas: {e}')

    return render_template(
        'cliente/recaidas.html',
        metas_usuario=metas_usuario,
        historial=historial,
    )


@adicciones_bp.route('/registros-diarios', methods=['GET', 'POST'])
def registros_diarios():
    idusuario = _id_usuario_actual()
    if not idusuario:
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        id_meta_raw = request.form.get('id_meta', '').strip()
        consumo_evitado = request.form.get('consumo_evitado', '1').strip()
        como_se_sintio = request.form.get('como_se_sintio', '').strip()
        que_mejorar = request.form.get('que_mejorar', '').strip()
        estrategia_ayuda = request.form.get('estrategia_ayuda', '').strip()

        if not id_meta_raw or not como_se_sintio:
            flash('Selecciona la meta y escribe cómo te sentiste hoy.')
            return redirect(url_for('adicciones.registros_diarios'))

        try:
            id_meta = int(id_meta_raw)
            evitado_val = 1 if consumo_evitado == '1' else 0
            hoy = date.today()

            conn = obtener_conexion()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT idmetas_del_usuario
                FROM metas_del_usuario
                WHERE idmetas_del_usuario = %s AND usuario_idusuario = %s
                LIMIT 1
                """,
                (id_meta, idusuario),
            )
            meta_valida = cursor.fetchone()
            cursor.close()

            if not meta_valida:
                conn.close()
                flash('Esa meta no corresponde a tu usuario.')
                return redirect(url_for('adicciones.registros_diarios'))

            cursor = conn.cursor()

            # 1) Guardar en registros_diarios
            cursor.execute(
                """
                INSERT INTO registros_diarios (fecha, consumo_evitado, id_de_la_meta)
                VALUES (%s, %s, %s)
                """,
                (hoy, evitado_val, id_meta),
            )
            id_reg_diario = cursor.lastrowid

            # 2) Guardar las notas de la bitácora en bitacora_diaria
            cursor.execute(
                """
                INSERT INTO bitacora_diaria (
                    idregistro_diario, id_de_la_meta, fecha,
                    como_se_sintio, que_mejorar, estrategia_ayuda
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    id_reg_diario,
                    id_meta,
                    hoy,
                    como_se_sintio[:255],
                    que_mejorar[:255] if que_mejorar else None,
                    estrategia_ayuda[:255] if estrategia_ayuda else None,
                ),
            )

            conn.commit()
            cursor.close()
            conn.close()

            flash('Entrada guardada en tu diario.')
        except Exception as e:
            flash(f'Error al guardar en la bitácora: {e}')

        return redirect(url_for('adicciones.registros_diarios'))

    metas_usuario = []
    bitacora = []

    try:
        conn = obtener_conexion()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT m.idmetas_del_usuario, m.estado, a.nombre, a.categoria
            FROM metas_del_usuario m
            INNER JOIN `adicción` a ON m.`Adicción_idAdicción` = a.`idAdicción`
            WHERE m.usuario_idusuario = %s
            ORDER BY m.idmetas_del_usuario DESC
            """,
            (idusuario,),
        )
        metas_usuario = cursor.fetchall()

        cursor.execute(
            """
            SELECT rd.idregistros_diarios, rd.fecha, rd.consumo_evitado, rd.id_de_la_meta,
                   a.nombre, a.categoria,
                   bd.como_se_sintio, bd.que_mejorar, bd.estrategia_ayuda
            FROM registros_diarios rd
            INNER JOIN metas_del_usuario m ON rd.id_de_la_meta = m.idmetas_del_usuario
            INNER JOIN `adicción` a ON m.`Adicción_idAdicción` = a.`idAdicción`
            LEFT JOIN bitacora_diaria bd ON bd.idregistro_diario = rd.idregistros_diarios
            WHERE m.usuario_idusuario = %s
            ORDER BY rd.fecha DESC, rd.idregistros_diarios DESC
            """,
            (idusuario,),
        )
        bitacora = cursor.fetchall()

        cursor.close()
        conn.close()
    except Exception as e:
        flash(f'Error al cargar la bitácora diaria: {e}')

    return render_template(
        'cliente/registros_diarios.html',
        metas_usuario=metas_usuario,
        bitacora=bitacora,
    )