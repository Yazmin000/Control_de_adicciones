from config import obtener_conexion


class UsuarioModel:
    @staticmethod
    def obtener_por_correo(correo):
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)
        try:
            consulta = "SELECT * FROM usuario WHERE correo = %s"
            cursor.execute(consulta, (correo,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conexion.close()

    @staticmethod
    def crear(correo, contraseña, rol="cliente", activo=1):
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        try:
            consulta = """
                INSERT INTO usuario (correo, `contraseña`, fecha_de_registro, rol, activo)
                VALUES (%s, %s, CURDATE(), %s, %s)
            """
            cursor.execute(consulta, (correo, contraseña, rol, activo))
            conexion.commit()
            return cursor.lastrowid
        finally:
            cursor.close()
            conexion.close()