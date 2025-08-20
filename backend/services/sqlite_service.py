import logging
import sqlite3
import sqlite3
from datetime import datetime

# Connect
def connect():
    try:
        conn = sqlite3.connect('chat_database.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        return conn, cursor
    except sqlite3.Error as e:
        logging.error(f"Database connection error: {e}")
        return None, None

# Commit
def commit(conn):
    if conn:
        conn.commit()
        conn.close()

# Create
def create(table, data):
    conn, cursor = connect()
    # Prepare parameterized insert
    keys = list(data.keys())
    placeholders = ','.join('?' for _ in keys)
    columns = ','.join(keys)
    # Convert datetime to ISO format strings
    values = []
    for key in keys:
        val = data[key]
        if isinstance(val, datetime):
            values.append(val.isoformat())
        else:
            values.append(val)
    command = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
    cursor.execute(command, values)
    commit(conn)

# Retrieve 
def retrieve(table, where=None, sortField=None, desc=True):
    conn, cursor = connect()
    command = f"SELECT * FROM {table}"
    
    if where:
        command += f" WHERE {where}"
    
    if sortField:
        command += f" ORDER BY {sortField} {desc and 'DESC' or 'ASC'};"
        
    cursor.execute(command)
    rows = cursor.fetchall()
    return [dict(row) for row in rows]

# Update
def update(table, data, id):
    conn, cursor = connect()
    # Prepare parameterized update
    assignments = []
    values = []
    for key, val in data.items():
        if key == "id":
            continue
        assignments.append(f"{key} = ?")
        if isinstance(val, datetime):
            values.append(val.isoformat())
        else:
            values.append(val)
    # Add id for WHERE clause
    values.append(id)
    command = f"UPDATE {table} SET {', '.join(assignments)} WHERE id = ?"
    cursor.execute(command, values)
    commit(conn)
    
# Delete
def delete(table, id):
    conn, cursor = connect()
    cursor.execute(f"DELETE FROM {table} WHERE id={id}")
    commit(conn)
    
# Build values
def build_values(data, ignore_keys=[]):
    columns = []
    values = []
    
    for key, value in data.items():
        if key in ignore_keys:
            continue
        
        columns.append(key)
        
        if (isinstance(value, int)):
            values.append(str(value))
        elif isinstance(value, datetime):
            values.append(f"'{value.isoformat()}'")
        else:
            values.append(f"'{value}'")
            
    return columns,values

# Setup
def setup():
    conn, cursor = connect()
    
    # Create chat_sessions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_session (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            suggestion TEXT NULL,
            created_at TIMESTAMP NOT NULL
        )
    ''')

    # Create chat_history table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            role CHAR(30) NOT NULL,
            created_at TIMESTAMP NOT NULL,
            FOREIGN KEY (session_id) REFERENCES chat_sessions(id)
        )
    ''')
    
    commit(conn)

# if __name__ == "__main__":
#     setup()
#     print("Database setup complete.")