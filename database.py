import sqlite3
import os

PATH = os.path.dirname(os.path.abspath(__file__))
BOOKSTORE_DB = os.path.join(PATH, "bookstore.db")

def get_db_connection():
    """
    This method creates and returns a connection to 
    the SQLite bookstore database.
    """
    conn = sqlite3.connect(BOOKSTORE_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """
    This method initializes the database if it does not exist.
    """
    schema_path = os.path.join(PATH, "create_schema.sql")
    data_path = os.path.join(PATH, "initialize_data.sql")
    
    db_exists = os.path.exists(BOOKSTORE_DB)
    conn = get_db_connection()
    
    if not db_exists:
        try:
            # Read and execute schema.sql
            with open(schema_path, "r", encoding="utf-8") as f:
                conn.executescript(f.read())
            
            # Read and execute data.sql
            with open(data_path, "r", encoding="utf-8") as f:
                conn.executescript(f.read())
                
            conn.commit()
            print("Database successfully initialized from create_schema.sql and initialize_data.sql!")
        except Exception as e:
            print(f"Error executing SQL files: {e}")
            raise e
            
    conn.close()

def query_db(query, args=(), one=False):
    """
    This method executes a query operation (SELECT), and returns all matching rows as a list
    or a single row if 'one' is set to True
    """
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, args)
        rows = cur.fetchall()
        # if one=True, returns the first row or None if empty
        # if one=False, returns the full list of rows
        return (rows[0] if rows else None) if one else rows
    finally:
        conn.close()

def execute_db(query, args=()):
    """
    This method executes update operations (INSERT, UPDATE, DELETE),
    and commit the transaction to the database.
    """
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute(query, args)
        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()