# Take-Two Interactive Stock Monitor

A comprehensive monitoring application that tracks Take-Two Interactive's stock price, web presence, and social media sentiment to predict exponential growth opportunities.

## 🚀 Enhanced Features

### 📈 Multi-Source Stock Data
- **Finnhub API**: Real-time quotes and company profiles
- **Alpha Vantage**: Historical data and technical indicators
- **Polygon.io**: Real-time market data
- **IEX Cloud**: Comprehensive financial data
- **Combined Analysis**: Data from multiple sources for accuracy

### 🌐 Enhanced News Monitoring
- **NewsAPI**: Real-time news articles with sentiment analysis
- **Multiple Search Terms**: Take-Two, Rockstar Games, GTA 6, etc.
- **Sentiment Analysis**: VADER and TextBlob analysis
- **Duplicate Removal**: Smart filtering of duplicate articles

### 📱 Social Media Monitoring
- Twitter sentiment analysis
- Reddit post monitoring
- Social media trend analysis
- Engagement metrics tracking

### 🚨 Alert System
- Exponential growth detection
- Multi-factor alert conditions
- Real-time notifications
- Historical alert logging

### 📊 Web Dashboard
- Real-time stock charts
- Technical indicator visualization
- News sentiment tracking
- Alert status display

## Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Create a `.env` file in the project directory:**
   ```env
   # Stock Data APIs (Free tiers available)
   FINNHUB_API_KEY=your_finnhub_api_key_here
   ALPHA_VANTAGE_API_KEY=your_alpha_vantage_api_key_here
   POLYGON_API_KEY=your_polygon_api_key_here
   IEX_API_KEY=your_iex_api_key_here
   
   # News API (Free tier: 1,000 requests/day)
   NEWS_API_KEY=your_news_api_key_here
   
   # Twitter API Keys (required for Twitter sentiment)
   TWITTER_API_KEY=your_twitter_api_key_here
   TWITTER_API_SECRET=your_twitter_api_secret_here
   TWITTER_ACCESS_TOKEN=your_twitter_access_token_here
   TWITTER_ACCESS_TOKEN_SECRET=your_twitter_access_token_secret_here
   
   # Email Alert Settings (optional)
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   EMAIL_USERNAME=your_email@gmail.com
   EMAIL_PASSWORD=your_app_password_here
   ALERT_EMAIL=your_alert_email@example.com
   
   # Monitoring Configuration
   ALERT_THRESHOLD=0.10
   MONITORING_INTERVAL_MINUTES=10
   PREDICTION_WINDOW_DAYS=10
   ```

3. **Get Free API Keys:**

   ### 📊 Stock Data APIs
   - **Finnhub**: https://finnhub.io/register (Free: 60 calls/minute)
   - **Alpha Vantage**: https://www.alphavantage.co/support/#api-key (Free: 25 calls/day)
   - **Polygon.io**: https://polygon.io/ (Free: 5 calls/minute)
   - **IEX Cloud**: https://iexcloud.io/ (Free: 50,000 messages/month)

   ### 📰 News API
   - **NewsAPI**: https://newsapi.org/register (Free: 1,000 requests/day)

   ### 🐦 Social Media APIs
   - **Twitter**: https://developer.twitter.com/ (Free tier available)

## Usage

### Running the Monitor

1. **Start the monitoring service**
   ```bash
   python monitor.py
   ```
   This will start continuous monitoring with alerts every 10 minutes.

2. **Launch the web dashboard**
   ```bash
   python dashboard.py
   ```
   Open your browser to `http://localhost:8050` to view the dashboard.

### Enhanced Data Sources

The app now supports multiple data sources for better accuracy:

- **Stock Data**: Combines data from Finnhub, Alpha Vantage, Polygon, and IEX Cloud
- **News**: Fetches news from NewsAPI with multiple search terms
- **Sentiment Analysis**: Uses both VADER and TextBlob for comprehensive sentiment analysis

### Configuration Options

You can modify the monitoring behavior by editing `config.py`:

- **Alert Threshold**: Minimum percentage increase to trigger alerts (default: 10%)
- **Monitoring Interval**: How often to check for updates (default: 10 minutes)
- **Data Sources**: Enable/disable specific APIs based on your available keys 