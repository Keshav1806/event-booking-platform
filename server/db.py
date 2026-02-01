# server/db.py
import os
import psycopg2
from config import Config

def get_db_connection():
    return psycopg2.connect(Config.DB_URL)

def execute_query(query, params=(), fetch=False, fetchone=False):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(query, params)
    data = None
    conn.commit()
    if fetch:
        data = cur.fetchall()
    elif fetchone:
        data = cur.fetchone()
    
    cur.close()
    conn.close()
    return data