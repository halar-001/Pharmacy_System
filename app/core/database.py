# app/core/database.py
import pymysql
from flask import current_app

def get_db_connection():
    """Establishes a connection to the MySQL database."""
    return pymysql.connect(
        host=current_app.config['DB_HOST'],
        user=current_app.config['DB_USER'],
        password=current_app.config['DB_PASS'],
        database=current_app.config['DB_NAME'],
        cursorclass=pymysql.cursors.DictCursor
    )

def execute_query(query, params=None, fetch_one=False, fetch_all=False):
    """A global helper to run queries and handle commits/closures automatically."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            if fetch_one:
                result = cursor.fetchone()
            elif fetch_all:
                result = cursor.fetchall()
            else:
                result = None
        connection.commit()
        return result
    finally:
        connection.close()