import mysql.connector
from dotenv import load_dotenv
import os

load_dotenv()

class Database:
    def __init__(self):
        self.connection = None
    
    def connect(self):
        try:
            self.connection = mysql.connector.connect(
                host=os.getenv("DB_HOST"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD"),
                database=os.getenv("DB_NAME")
            )
            print("Database connected")

        except mysql.connector.Error as err:
            print(f"Error: {err}")
            self.connection = None
    
    def get_cursor(self, dictionary=True):
        if not self.connection:
            self.connect()
        return self.connection.cursor(dictionary=dictionary)

    def execute(self, query, params=()):
        cursor = self.get_cursor()
        try:
            cursor.execute(query, params)
            self.connection.commit()
            return cursor
        except mysql.connector.Error as err:
            print(f"Error: {err}")
            self.connection.rollback()
            return None

    def close(self):
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("Database disconnected")