# db.py
import mysql.connector

DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'ASDA',
    'password': 'ASDA@2002',
    'database': 'supermarket_erp'
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)
