import os
import mysql.connector
from mysql.connector import Error

def create_database():
    try:
        # Connect to MySQL server
        connection = mysql.connector.connect(
            host='localhost',
            user='root',
            password=os.getenv('DB_PASSWORD', '')
        )
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            # Create database
            cursor.execute("CREATE DATABASE IF NOT EXISTS infoswift CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print("✓ Database 'infoswift' created successfully or already exists")
            
            cursor.close()
            connection.close()
            print("✓ MySQL connection closed")
            
    except Error as e:
        print(f"✗ Error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    create_database()
