# database.py
import pyodbc
import config

def get_connection():
    conn_str = (
        f"DRIVER={{{config.DB_DRIVER}}};"
        f"SERVER={config.DB_SERVER};"
        f"DATABASE={config.DB_NAME};"
        "Encrypt=yes;TrustServerCertificate=yes;"
    )

    if config.DB_TRUSTED:
        conn_str += "Trusted_Connection=yes;"
    else:
        conn_str += f"UID={config.DB_USER};PWD={config.DB_PASSWORD};"

    try:
        conn = pyodbc.connect(conn_str)
        return conn
    except pyodbc.Error:
        raise
