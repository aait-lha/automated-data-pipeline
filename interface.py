"""
User Interface & Visualization
Objective: Create a secure interface for analysts to explore and operate the pipeline.
"""
import os
import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from processing import process
import database
import time
import json

load_dotenv()

# Basic authentication
APP_USERNAME = os.getenv("APP_USERNAME")
APP_PASSWORD = os.getenv("APP_PASSWORD")

def login():
    st.markdown("Login")
    
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submit_button = st.form_submit_button("Login")
        
        if submit_button:
            if username == APP_USERNAME and password == APP_PASSWORD:
                st.session_state["authenticated"] = True
                st.rerun()
            else:
                st.error("Invalid credentials.")

def run_live_pipeline(target_table):
    with st.spinner("Fetching and processing data... This may take a moment."):
        final_data = process(articles=None, table_name=target_table)
        if final_data:
            database.save_processed_data(final_data, table_name=target_table)
            st.sidebar.success(f"Successfully processed {len(final_data)} articles!")
            st.rerun()
        else:
            st.sidebar.warning("No new articles processed.")

def run_test_pipeline(target_table):
    with st.spinner("Initializing Test Environment..."):
        database.init_db(table_name=target_table, drop_table=True)
        mock_file = os.path.join(os.path.dirname(__file__), "test_data", "mock_data.json")
        try:
            with open(mock_file, "r") as f:
                raw_mock_json = json.load(f)
                
            from datetime import datetime
            from collection import NormalizedArticle
            
            # Convert raw JSON into NormalizedArticles
            mock_articles = []
            for item in raw_mock_json:
                mock_articles.append(NormalizedArticle(
                    source=item.get("source", "Mock"),
                    title=item.get("title", "No Title"),
                    content=item.get("content", ""),
                    timestamp=datetime.fromisoformat(item.get("timestamp").replace("Z", "+00:00")),
                    url=item.get("url")
                ))
            
            # Pass the mocked inputs directly into the pipeline!
            final_data = process(articles=mock_articles, table_name=target_table)
            
            if final_data:
                database.save_processed_data(final_data, table_name=target_table)
                st.sidebar.success(f"Successfully processed {len(final_data)} mock articles through the pipeline!")
                st.rerun()
            else:
                st.sidebar.warning("No mock articles processed.")
        except Exception as e:
            st.sidebar.error(f"Failed to run mock pipeline: {e}")

def render_metrics(df):
    st.subheader("Overview")
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Processed Articles", len(df))
    col2.metric("Average Risk Score", round(df['risk_score'].mean(), 2) if 'risk_score' in df.columns else 0)
    
    sentiment_counts = df['sentiment'].value_counts()
    most_common_sentiment = sentiment_counts.idxmax() if not sentiment_counts.empty else "N/A"
    col3.metric("Primary Sentiment", most_common_sentiment)

def render_charts(df):
    st.subheader("Analytics")
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        st.markdown("**Sentiment Distribution**")
        sentiment_counts = df['sentiment'].value_counts()
        st.line_chart(sentiment_counts)
        
    with chart_col2:
        st.markdown("**Risk Score Distribution**")
        risk_counts = df['risk_score'].value_counts().sort_index()
        st.bar_chart(risk_counts)

def render_paginated_table(df):
    st.subheader("Explore Raw Data")
    
    # Format the timestamp to be human readable
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'], format='mixed', errors='coerce').dt.strftime('%B %d, %Y, %I:%M %p')
    
    # Filtering
    source_filter = st.selectbox("Filter by Source", ["All"] + list(df['source'].unique()))
    if source_filter != "All":
        df = df[df['source'] == source_filter]
        
    # Pagination
    PAGE_SIZE = 10
    total_rows = len(df)
    total_pages = max(1, (total_rows - 1) // PAGE_SIZE + 1)
    
    page_number = st.number_input(f"Page (1 to {total_pages})", min_value=1, max_value=total_pages, step=1)
    
    start_idx = (page_number - 1) * PAGE_SIZE
    end_idx = start_idx + PAGE_SIZE
    
    paginated_df = df.iloc[start_idx:end_idx]
        
    st.dataframe(
        paginated_df[['timestamp', 'source', 'title', 'sentiment', 'risk_score', 'summary', 'url']],
                column_config={
            "url": st.column_config.LinkColumn(
                "Link",
                help="Click to open original article",
                display_text="🔗"
            )
        },
        use_container_width=True
    )

def render_dashboard():
    st.title("Dashboard")
    st.sidebar.header("Pipeline Controls")
    
    # Environment Toggle
    mode = st.sidebar.radio("Environment", ["Live Data", "Mock Testing"])
    target_table = "articles" if mode == "Live Data" else "mock_articles"
    
    # Initialize DB for current mode
    database.init_db(table_name=target_table)
    
    # --- Triggering Actions ---
    btn_label = "Run Live Pipeline" if mode == "Live Data" else "Run Test Pipeline"
    if st.sidebar.button(btn_label):
        if mode == "Live Data":
            run_live_pipeline(target_table)
        else:
            run_test_pipeline(target_table)
                
    # --- Exploration & Visualizations ---
    search_term = st.text_input("Search Articles")
    df = database.get_all_articles_df(search_term, table_name=target_table)
    
    if df.empty:
        st.info("The database is currently empty. Run the pipeline to collect data.")
    else:
        render_metrics(df)
        render_charts(df)
        render_paginated_table(df)

def main():
    st.set_page_config(page_title="Knowledge Pipeline", page_icon="🌎", layout="wide")
    
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
        
    if not st.session_state["authenticated"]:
        login()
    else:
        render_dashboard()
        if st.sidebar.button("Logout"):
            st.session_state["authenticated"] = False
            st.rerun()

if __name__ == "__main__":
    main()
