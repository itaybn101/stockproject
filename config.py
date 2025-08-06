import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # Company Information
    COMPANY_NAME = "Take-Two Interactive"
    TICKER_SYMBOL = "TTWO"
    
    # API Keys (optional - for enhanced features)
    # TODO: Move these to .env file for production use
    NEWS_API_KEY = os.getenv('NEWS_API_KEY', '4429442372884e5383a1cf1449580217')
    FINNHUB_API_KEY = os.getenv('FINNHUB_API_KEY', 'd25n79pr01qhge4ddua0d25n79pr01qhge4dduag')
    ALPHA_VANTAGE_API_KEY = os.getenv('ALPHA_VANTAGE_API_KEY', '7K4TCO1RMO0CDUK8')
    POLYGON_API_KEY = os.getenv('POLYGON_API_KEY', 'Brbs0QADmE3pqgtVDsml_KLXdL1MbMC7')
    IEX_API_KEY = os.getenv('IEX_API_KEY')
    RAPIDAPI_KEY = os.getenv('RAPIDAPI_KEY')
    TWITTER_API_KEY = os.getenv('TWITTER_API_KEY')
    TWITTER_API_SECRET = os.getenv('TWITTER_API_SECRET')
    TWITTER_ACCESS_TOKEN = os.getenv('TWITTER_ACCESS_TOKEN')
    TWITTER_ACCESS_TOKEN_SECRET = os.getenv('TWITTER_ACCESS_TOKEN_SECRET')
    
    # Email Alert Settings (optional)
    SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    EMAIL_USERNAME = os.getenv('EMAIL_USERNAME')
    EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')
    ALERT_EMAIL = os.getenv('ALERT_EMAIL')
    
    # Monitoring Configuration
    ALERT_THRESHOLD = float(os.getenv('ALERT_THRESHOLD', '0.10'))  # 10% increase threshold
    MONITORING_INTERVAL_MINUTES = int(os.getenv('MONITORING_INTERVAL_MINUTES', '10'))
    PREDICTION_WINDOW_DAYS = int(os.getenv('PREDICTION_WINDOW_DAYS', '10'))
    
    # Company URLs to monitor
    URLS = {
        'official': 'https://www.take2games.com/',
        'investor_relations': 'https://ir.take2games.com/',
        'press_releases': 'https://www.take2games.com/ir/press-releases',
        'earnings': 'https://ir.take2games.com/financial-information/quarterly-results'
    }
    
    # Social media handles
    SOCIAL_MEDIA = {
        'twitter': '@2K',
        'facebook': 'TakeTwoInteractive',
        'linkedin': 'take-two-interactive-software',
        'youtube': 'UC-TakeTwoInteractive'
    }
    
    # Technical Analysis Parameters
    RSI_PERIOD = 14
    SMA_PERIOD = 20
    MACD_FAST = 12
    MACD_SLOW = 26
    MACD_SIGNAL = 9
    
    # Alert Conditions
    VOLUME_SPIKE_THRESHOLD = 2.0  # 200% volume increase
    RSI_OVERBOUGHT = 70
    RSI_OVERSOLD = 30
    BB_POSITION_THRESHOLD = 0.8
    
    # Data Storage
    MAX_STOCK_DATA_POINTS = 100
    MAX_NEWS_ITEMS = 50
    MAX_SOCIAL_POSTS = 100 