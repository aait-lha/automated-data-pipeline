import sqlite3
import json
import pandas as pd
import streamlit as st
from typing import List, Dict, Any, Set

DB_PATH = "data.db"

def save_and_close(conn):
    conn.commit()
    conn.close()


def init_db(table_name: str = "articles", drop_table: bool = False):
    """Initialize the SQLite database and create the expected tables."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    if drop_table:
        cursor.execute(f"DROP TABLE IF EXISTS {table_name}")
        
    cursor.execute(f'''
        CREATE TABLE IF NOT EXISTS {table_name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT,
            title TEXT UNIQUE,
            url TEXT,
            timestamp TEXT,
            sentiment TEXT,
            risk_score INTEGER,
            key_entities TEXT,
            summary TEXT
        )
    ''')
    save_and_close(conn)

def save_processed_data(processed_data: List[Dict[str, Any]], table_name: str = "articles"):
    """Save processed dictionaries into the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    for item in processed_data:
        insights = item.get("insights", {})
        try:
            cursor.execute(f'''
                INSERT OR IGNORE INTO {table_name} 
                (source, title, url, timestamp, sentiment, risk_score, key_entities, summary)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                item.get("source"),
                item.get("title"),
                item.get("url"),
                item.get("timestamp"),
                insights.get("sentiment"),
                insights.get("risk_score"),
                json.dumps(insights.get("key_entities", [])),
                insights.get("summary")
            ))
        except Exception as e:
            print(f"Error inserting {item.get('title')}: {e}")
            
    save_and_close(conn)

def get_existing_titles(table_name: str = "articles") -> Set[str]:
    """Fetch all existing article titles from the database to prevent duplicates."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute(f"SELECT title FROM {table_name}")
        titles = {row[0] for row in cursor.fetchall()}
    except sqlite3.OperationalError:
        titles = set() # Table might not exist yet
    conn.close()
    return titles

def get_all_articles_df(search_term: str = None, table_name: str = "articles") -> pd.DataFrame:
    """Fetch all processed articles as a Pandas DataFrame for Streamlit."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table_name}';")
    if not cursor.fetchone():
        conn.close()
        return pd.DataFrame()
        
    if search_term:
        query = f"""
            SELECT * FROM {table_name} 
            WHERE title LIKE ? OR summary LIKE ? OR key_entities LIKE ?
            ORDER BY timestamp DESC
        """
        like_term = f"%{search_term}%"
        df = pd.read_sql_query(query, conn, params=(like_term, like_term, like_term))
    else:
        query = f"SELECT * FROM {table_name} ORDER BY timestamp DESC"
        df = pd.read_sql_query(query, conn)
    conn.close()
    return df
