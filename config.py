import mysql.connector

def obtener_conexion():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="jaz1234",
        database="registro_de_adicciones"
    )