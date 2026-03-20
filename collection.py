"""
Data Collection & Normalization
Objective: Implement a robust way to collect unstructured data from multiple public sources.
"""
import os
import json
import requests
import feedparser
import praw
from pydantic import BaseModel, HttpUrl
from typing import List, Optional
from datetime import datetime
from tenacity import retry, wait_fixed, stop_after_attempt
from dotenv import load_dotenv

load_dotenv()

class NormalizedArticle(BaseModel):
    source: str
    title: str
    content: str
    timestamp: datetime
    url: Optional[str] = None

@retry(stop=stop_after_attempt(3), wait=wait_fixed(2))
def fetch_with_retry(url: str, headers: dict = None) -> requests.Response:
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    return response

def fetch_rss(url: str) -> List[NormalizedArticle]:
    articles = []
    response = fetch_with_retry(url)
    feed = feedparser.parse(response.content)
    for entry in feed.entries[:10]:
        content = entry.get('summary', entry.get('description', ''))
        # Parse timestamp safely
        timestamp = datetime.now()
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            timestamp = datetime(*entry.published_parsed[:6])
            
        articles.append(NormalizedArticle(
            source=f"RSS: {feed.feed.get('title', url)}",
            title=entry.get('title', 'No Title'),
            content=content,
            timestamp=timestamp,
            url=entry.get('link')
        ))
    return articles

def fetch_reddit(subreddit_name: str) -> List[NormalizedArticle]:
    """Uses Reddit's frontend JSON API as a simple example of web scraping/API collection without keys."""
    articles = []
    try:
        url = f"https://www.reddit.com/r/{subreddit_name}/hot.json?limit=5"
        # Reddit requires a custom User-Agent to avoid 429 Too Many Requests blocks
        headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
        response = fetch_with_retry(url, headers=headers)
        data = response.json()
        
        children = data.get("data", {}).get("children", [])
        for item in children:
            post = item.get("data", {})
            title = post.get("title", "No Title")
            content = post.get("selftext", "") or post.get("url", "")
            timestamp = datetime.fromtimestamp(post.get("created_utc", datetime.now().timestamp()))
            permalink = post.get("permalink", "")
            
            articles.append(NormalizedArticle(
                source=f"Reddit: r/{subreddit_name}",
                title=title,
                content=content,
                timestamp=timestamp,
                url=f"https://reddit.com{permalink}"
            ))
    except Exception as e:
        print(f"Error fetching from Reddit {subreddit_name}: {e}")
    return articles

def collect() -> List[NormalizedArticle]:
    all_articles = []
    config_path = os.path.join(os.path.dirname(__file__), "sources_config.json")
    
    if not os.path.exists(config_path):
        print(f"Config file not found at {config_path}")
        return all_articles
        
    with open(config_path, "r") as f:
        config = json.load(f)
    
    # fetch rss feed articles
    for rss_url in config.get("rss_feeds", []):
        try:
            all_articles.extend(fetch_rss(rss_url))
        except Exception as e:
            print(f"Failed to fetch RSS {rss_url}: {e}")
            
    # fetch subreddits using Reddit's open JSON API
    for sub in config.get("subreddits", []):
        try:
            all_articles.extend(fetch_reddit(sub))
        except Exception as e:
            print(f"Failed to fetch Reddit {sub}: {e}")

    return all_articles

if __name__ == "__main__":
    results = collect()
    if results:
        print("Data collected.")
