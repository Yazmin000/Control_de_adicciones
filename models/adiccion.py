from config import obtener_conexion


class AdiccionModel:
    @staticmethod
    def obtener_todas():
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)
        try:
            consulta = "SELECT * FROM `adicción` ORDER BY `idAdicción` DESC"
            cursor.execute(consulta)
            return cursor.fetchall()
        finally:
            cursor.close()
            conexion.close()

    @staticmethod
    def obtener_por_id(id_adiccion):
        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)
        try:
            consulta = "SELECT * FROM `adicción` WHERE `idAdicción` = %s"
            cursor.execute(consulta, (id_adiccion,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conexion.close()

    @staticmethod
    def crear(nombre, categoria, descripcion):
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        try:
            consulta = """
                INSERT INTO `adicción` (nombre, categoria, descripcion)
                VALUES (%s, %s, %s)
            """
            cursor.execute(consulta, (nombre, categoria, descripcion))
            conexion.commit()
            return cursor.lastrowid
        finally:
            cursor.close()
            conexion.close()

    @staticmethod
    def actualizar(id_adiccion, nombre, categoria, descripcion):
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        try:
            consulta = """
                UPDATE `adicción`
                SET nombre = %s, categoria = %s, descripcion = %s
                WHERE `idAdicción` = %s
            """
            cursor.execute(consulta, (nombre, categoria, descripcion, id_adiccion))
            conexion.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conexion.close()

    @staticmethod
    def eliminar(id_adiccion):
        conexion = obtener_conexion()
        cursor = conexion.cursor()
        try:
            consulta = "DELETE FROM `adicción` WHERE `idAdicción` = %s"
            cursor.execute(consulta, (id_adiccion,))
            conexion.commit()
            return cursor.rowcount
        finally:
            cursor.close()
            conexion.close()