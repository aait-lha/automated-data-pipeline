"""
AI Processing & Extraction
Objective: Transform unstructured text into structured insights using an LLM.
"""
import os
import json
import re
from typing import List, Dict, Any
from pydantic import BaseModel
import streamlit as st
from openai import OpenAI, OpenAIError, RateLimitError, APIConnectionError
from dotenv import load_dotenv

# Ensure collection is imported correctly
from collection import NormalizedArticle, collect
from database import init_db, save_processed_data, get_existing_titles

load_dotenv()

class ArticleInsights(BaseModel):
    sentiment: str # bearish bullish neutral
    risk_score: int # 1 to 10
    key_entities: List[str]
    summary: str

def filter_articles(articles: List[NormalizedArticle], keywords: List[str]) -> List[NormalizedArticle]:
    if not keywords:
        return articles
        
    pattern = re.compile(f"\\b({'|'.join(map(re.escape, keywords))})\\b", re.IGNORECASE)
    
    relevant_articles = []
    for article in articles:
        combined_text = f"{article.title} {article.content}"
        if pattern.search(combined_text):
            relevant_articles.append(article)
            
    return relevant_articles

def analyze_article_with_llm(article: NormalizedArticle, client: OpenAI) -> Dict[str, Any]:
    if not client:
        return {
            "source": article.source,
            "title": article.title,
            "url": article.url,
            "timestamp": article.timestamp.isoformat(),
            "insights": {
                "sentiment": "Neutral",
                "risk_score": 5,
                "key_entities": ["MOCK", "No API Key"],
                "summary": "MOCK SUMMARY: Bypassed LLM processing because no OpenAI API key was provided."
            }
        }

    prompt = f"""
    You are an expert geopolitical and financial analyst.
    Read the following article text and extract structured insights.
    
    Article Title: {article.title}
    Article Content: {article.content}
    
    Determine the 'sentiment' (Bullish, Bearish, or Neutral for markets), 
    assign a geopolitical or market 'risk_score' (1-10),
    list the 'key_entities' (Countries, Commodities, Organizations), 
    and provide a 1-sentence 'summary'.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
                response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "article_insights",
                    "schema": {
                        "type": "object",
                        "properties": {
                            "sentiment": {
                                "type": "string",
                                "enum": ["Bullish", "Bearish", "Neutral"]
                            },
                            "risk_score": {
                                "type": "integer",
                                "minimum": 0,
                                "maximum": 10
                            },
                            "key_entities": {
                                "type": "array",
                                "items": { "type": "string" }
                            },
                            "summary": {
                                "type": "string"
                            }
                        },
                        "required": ["sentiment", "risk_score", "key_entities", "summary"]
                    }
                }
            },
            messages=[
                {
                    "role": "system", 
                    "content": "You are a data extraction assistant"
                },
                {"role": "user", "content": prompt}
            ]
        )
        
        raw_json = json.loads(response.choices[0].message.content)
        validated_data = ArticleInsights(**raw_json)
        
        return {
            "source": article.source,
            "title": article.title,
            "url": article.url,
            "timestamp": article.timestamp.isoformat(),
            "insights": validated_data.model_dump()
        }
    except (RateLimitError, APIConnectionError) as e:
        # Fallback for when API credits are exhausted or connection is lost
        print(f"API Error ({type(e).__name__}) for '{article.title}'. Falling back to mock insights.")
        return {
            "source": article.source,
            "title": article.title,
            "url": article.url,
            "timestamp": article.timestamp.isoformat(),
            "insights": {
                "sentiment": "Neutral",
                "risk_score": 5,
                "key_entities": ["Data Unavailable", "MOCK"],
                "summary": "MOCK SUMMARY: Processed without LLM due to API limits or connection errors."
            }
        }
    except OpenAIError as e:
        print(f"OpenAI error for article '{article.title}': {e}")
        return None
    except Exception as e:
        print(f"Failed to process article '{article.title}': {e}")
        return None

def process(articles, table_name = "articles") -> List[Dict[str, Any]]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    client = OpenAI(api_key=api_key) if api_key else None

    if client is None:
        st.info("No Api key is provided will mock the collected articles.")

    if articles is None:
        articles = collect()
    # Filter out articles that are already in the database
    existing_titles = get_existing_titles(table_name)
    articles_to_process = [art for art in articles if art.title not in existing_titles]
    
    if not articles_to_process:
        print("No new articles to process.")
        return []
        
    print(f"Collected {len(articles)} articles. {len(existing_titles)} already exist. Processing {len(articles_to_process)} new articles...")
    
    processed_results = []
    for art in articles_to_process:
        insight = analyze_article_with_llm(art, client)
        if insight:
            processed_results.append(insight)
            
    return processed_results

if __name__ == "__main__":
    init_db()
    final_data = process(None, "articles")
    
    # Save the structured knowledge to SQLite DB
    if final_data:
        save_processed_data(final_data)
        print(f"\n--- SUCCESS: Saved {len(final_data)} articles to the database ---")
    else:
        print("\n--- NO DATA PROCESSED ---")
