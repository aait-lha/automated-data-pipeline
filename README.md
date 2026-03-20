# Automated Data Extraction & Analyze Pipeline

## About

The Knowledge Pipeline is an automated intelligence tool designed for analysts. It collects raw news articles and social media posts, processes them using AI to extract Sentiments, Risk Scores, Key Entities, and Summaries, and visualizes the results on an interactive dashboard.

## How It Works

The system follows a simple four-step process:

1. **Data Collection**: Reads RSS feeds and Subreddits configured in `sources_config.json` to scrape the latest raw text.
2. **AI Processing**: Checks for duplicates, then passes the text to OpenAI's GPT model to extract structured geopolitical and market insights.
3. **Storage**: Saves the AI-generated insights securely into a local SQLite database.
4. **Visualization**: A secure Streamlit web dashboard serves as the command center to trigger the pipeline and explore the resulting analytics.

## How to Use (via Makefile)

The application is fully containerized with Docker.

**Prerequisite:** Create a `.env` file in the main folder with your credentials:

```env
OPENAI_API_KEY=your_openai_api_key
APP_USERNAME=""
APP_PASSWORD=""
```

**Commands:**

- `make run` : Starts the app. Open [http://localhost:8555](http://localhost:8555) in your browser.
- `make stop` : Temporarily stops the app.
- `make start` : Resumes the app if stopped.
- `make remove` : Fully deletes the container and cleans up.

## Testing

To test the app without using live data or API credits, toggle the Environment to **"Mock Testing"** in the dashboard. This will process the dummy articles located in `test_data/mock_data.json`.
