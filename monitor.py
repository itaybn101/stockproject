import tweepy
import requests
import json
import logging
import random
import time
import schedule
import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from textblob import TextBlob
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import ta
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from social_monitor import SocialMediaMonitor
from enhanced_stock_fetcher import EnhancedStockFetcher
from enhanced_news_fetcher import EnhancedNewsFetcher
from config import Config

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('take_two_monitor.log'),
        logging.StreamHandler()
    ]
)

class TakeTwoMonitor:
    def __init__(self):
        self.ticker_symbol = "TTWO"
        self.company_name = "Take-Two Interactive"
        self.stock_data = []
        self.news_data = []
        self.social_sentiment = []
        self.alert_threshold = 0.10  # 10% increase threshold
        self.prediction_window = 10  # days
        
        # Initialize enhanced fetchers
        self.enhanced_stock_fetcher = EnhancedStockFetcher()
        self.enhanced_news_fetcher = EnhancedNewsFetcher()
        
        # Finnhub API configuration (fallback)
        self.finnhub_api_key = os.getenv('FINNHUB_API_KEY', 'd25n79pr01qhge4ddua0d25n79pr01qhge4dduag')
        self.finnhub_base_url = "https://finnhub.io/api/v1"
        
        # Initialize sentiment analyzer
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
        
        # Initialize ML model
        self.model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.scaler = StandardScaler()
        self.model_trained = False
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 2  # seconds between requests (Finnhub free tier: 60 calls/minute)
        
        # Company URLs to monitor
        self.urls = {
            'official': 'https://www.take2games.com/',
            'investor_relations': 'https://ir.take2games.com/',
            'press_releases': 'https://ir.take2games.com/news-events/press-releases'
        }
        
        # Social media handles
        self.social_media = {
            'twitter': '@Take2Games',
            'facebook': 'TakeTwoInteractive',
            'linkedin': 'take-two-interactive-software'
        }
        
        self.social_monitor = SocialMediaMonitor()
        
        logging.info(f"Initialized {self.company_name} Monitor with Enhanced Multi-API Support")

    def _rate_limit(self):
        """Ensure minimum time between requests"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last
            time.sleep(sleep_time)
        self.last_request_time = time.time()

    def _make_request(self, url: str, headers: Dict = None, params: Dict = None, max_retries: int = 3) -> Optional[requests.Response]:
        """Make HTTP request with retry logic and rate limiting"""
        if headers is None:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
        
        for attempt in range(max_retries):
            try:
                self._rate_limit()
                response = requests.get(url, headers=headers, params=params, timeout=15)
                
                if response.status_code == 429:
                    wait_time = (2 ** attempt) + random.uniform(0, 1)  # Exponential backoff
                    logging.warning(f"Rate limited (429). Waiting {wait_time:.1f} seconds before retry {attempt + 1}/{max_retries}")
                    time.sleep(wait_time)
                    continue
                elif response.status_code == 200:
                    return response
                else:
                    logging.warning(f"HTTP {response.status_code} for {url}")
                    if attempt == max_retries - 1:
                        return None
                    time.sleep(1)
                    
            except requests.exceptions.RequestException as e:
                logging.error(f"Request error for {url}: {e}")
                if attempt == max_retries - 1:
                    return None
                time.sleep(1)
        
        return None

    def calculate_technical_indicators(self, stock_entry: Dict) -> Dict:
        """Calculate technical indicators for stock data"""
        try:
            # Get historical prices for calculations
            prices = [d.get('price', 0) for d in self.stock_data[-30:]]  # Last 30 data points
            volumes = [d.get('volume', 0) for d in self.stock_data[-30:]]
            
            if len(prices) < 20:
                # Not enough data, use default values
                return {
                    'sma_20': stock_entry.get('price', 0),
                    'rsi': 50,
                    'macd': 0,
                    'bb_position': 0.5,
                    'price_volatility': 0,
                    'volume_trend': 0
                }
            
            # Calculate SMA 20
            sma_20 = sum(prices[-20:]) / 20 if len(prices) >= 20 else prices[-1]
            
            # Calculate RSI (simplified)
            if len(prices) >= 14:
                gains = []
                losses = []
                for i in range(1, len(prices)):
                    change = prices[i] - prices[i-1]
                    if change > 0:
                        gains.append(change)
                        losses.append(0)
                    else:
                        gains.append(0)
                        losses.append(abs(change))
                
                avg_gain = sum(gains[-14:]) / 14
                avg_loss = sum(losses[-14:]) / 14
                
                if avg_loss == 0:
                    rsi = 100
                else:
                    rs = avg_gain / avg_loss
                    rsi = 100 - (100 / (1 + rs))
            else:
                rsi = 50
            
            # Calculate MACD (simplified)
            if len(prices) >= 26:
                ema_12 = sum(prices[-12:]) / 12
                ema_26 = sum(prices[-26:]) / 26
                macd = ema_12 - ema_26
            else:
                macd = 0
            
            # Calculate Bollinger Band position
            if len(prices) >= 20:
                recent_prices = prices[-20:]
                bb_middle = sum(recent_prices) / len(recent_prices)
                bb_std = (sum((p - bb_middle) ** 2 for p in recent_prices) / len(recent_prices)) ** 0.5
                bb_upper = bb_middle + (2 * bb_std)
                bb_lower = bb_middle - (2 * bb_std)
                
                current_price = prices[-1]
                if bb_upper != bb_lower:
                    bb_position = (current_price - bb_lower) / (bb_upper - bb_lower)
                else:
                    bb_position = 0.5
            else:
                bb_position = 0.5
            
            # Calculate price volatility
            if len(prices) >= 10:
                recent_prices = prices[-10:]
                price_volatility = (sum((p - sum(recent_prices)/len(recent_prices)) ** 2 for p in recent_prices) / len(recent_prices)) ** 0.5
            else:
                price_volatility = 0
            
            # Calculate volume trend
            if len(volumes) >= 10:
                recent_volumes = volumes[-10:]
                volume_trend = (recent_volumes[-1] - recent_volumes[0]) / recent_volumes[0] if recent_volumes[0] > 0 else 0
            else:
                volume_trend = 0
            
            return {
                'sma_20': sma_20,
                'rsi': rsi,
                'macd': macd,
                'bb_position': bb_position,
                'price_volatility': price_volatility,
                'volume_trend': volume_trend
            }
            
        except Exception as e:
            logging.error(f"Error calculating technical indicators: {e}")
            return {
                'sma_20': stock_entry.get('price', 0),
                'rsi': 50,
                'macd': 0,
                'bb_position': 0.5,
                'price_volatility': 0,
                'volume_trend': 0
            }

    def get_stock_data(self) -> Dict:
        """Fetch current stock data using enhanced multi-API fetcher"""
        try:
            # Use enhanced stock fetcher for better data
            stock_entry = self.enhanced_stock_fetcher.get_enhanced_stock_data(self.ticker_symbol)
            
            if not stock_entry:
                logging.warning("Enhanced stock fetcher failed, falling back to Finnhub")
                # Fallback to original Finnhub method
                return self._get_stock_data_finnhub_fallback()
            
            # Calculate technical indicators
            technical_indicators = self.calculate_technical_indicators(stock_entry)
            stock_entry['technical_indicators'] = technical_indicators
            stock_entry['price_volatility'] = technical_indicators['price_volatility']
            stock_entry['volume_trend'] = technical_indicators['volume_trend']
            
            # Add to stock data list
            self.stock_data.append(stock_entry)
            
            # Keep only last 100 data points
            if len(self.stock_data) > 100:
                self.stock_data = self.stock_data[-100:]
            
            logging.info(f"Enhanced stock data updated: ${stock_entry.get('price', 0):.2f} (Sources: {stock_entry.get('sources_used', ['unknown'])})")
            return stock_entry
            
        except Exception as e:
            logging.error(f"Error fetching enhanced stock data: {e}")
            # Fallback to original method
            return self._get_stock_data_finnhub_fallback()

    def _get_stock_data_finnhub_fallback(self) -> Dict:
        """Fallback method using Finnhub API only"""
        try:
            # Get current quote (works with free tier)
            quote_url = f"{self.finnhub_base_url}/quote"
            quote_params = {
                'symbol': self.ticker_symbol,
                'token': self.finnhub_api_key
            }
            
            response = self._make_request(quote_url, params=quote_params)
            
            if not response:
                logging.error("Failed to get quote data from Finnhub")
                return {}
            
            quote_data = response.json()
            
            # Extract quote data
            current_price = quote_data.get('c', 0)
            current_volume = quote_data.get('v', 0)
            price_change_percent = quote_data.get('dp', 0)
            
            # Create stock data entry
            stock_entry = {
                'timestamp': datetime.now().isoformat(),
                'price': current_price,
                'change': price_change_percent,
                'volume': current_volume,
                'market_cap': 0,
                'pe_ratio': 0,
                'technical_indicators': {
                    'sma_20': current_price,
                    'rsi': 50,
                    'macd': 0,
                    'bb_position': 0.5
                },
                'price_volatility': 0,
                'volume_trend': 0,
                'sources_used': ['finnhub_fallback']
            }
            
            return stock_entry
            
        except Exception as e:
            logging.error(f"Error in Finnhub fallback: {e}")
            return {}

    def _get_stock_data_yahoo_fallback(self) -> Dict:
        """Fallback method using Yahoo Finance when Finnhub is rate limited"""
        try:
            logging.info("Using Yahoo Finance fallback for stock data")
            
            import yfinance as yf
            ticker = yf.Ticker(self.ticker_symbol)
            
            # Get current info
            info = ticker.info
            current_price = info.get('regularMarketPrice', 0)
            
            if not current_price:
                logging.error("No current price data available from Yahoo Finance")
                return {}
            
            # Get historical data for analysis
            hist = ticker.history(period='30d')
            
            if hist.empty:
                logging.error("No historical data available from Yahoo Finance")
                return {}
            
            # Calculate technical indicators
            hist['SMA_20'] = ta.trend.sma_indicator(hist['Close'], window=20)
            hist['RSI'] = ta.momentum.rsi(hist['Close'], window=14)
            hist['MACD'] = ta.trend.macd_diff(hist['Close'])
            
            # Fix Bollinger Bands calculation using correct ta functions
            hist['BB_upper'] = ta.volatility.bollinger_hband(hist['Close'])
            hist['BB_middle'] = ta.volatility.bollinger_mavg(hist['Close'])
            hist['BB_lower'] = ta.volatility.bollinger_lband(hist['Close'])
            
            # Calculate price changes
            hist['Price_Change'] = hist['Close'].pct_change()
            hist['Volume_Change'] = hist['Volume'].pct_change()
            
            latest_data = {
                'timestamp': datetime.now().isoformat(),
                'price': current_price,
                'change': info.get('regularMarketChangePercent', 0),
                'volume': info.get('regularMarketVolume', 0),
                'market_cap': info.get('marketCap', 0),
                'pe_ratio': info.get('trailingPE', 0),
                'technical_indicators': {
                    'sma_20': hist['SMA_20'].iloc[-1] if not hist['SMA_20'].isna().iloc[-1] else current_price,
                    'rsi': hist['RSI'].iloc[-1] if not hist['RSI'].isna().iloc[-1] else 50,
                    'macd': hist['MACD'].iloc[-1] if not hist['MACD'].isna().iloc[-1] else 0,
                    'bb_position': (current_price - hist['BB_lower'].iloc[-1]) / (hist['BB_upper'].iloc[-1] - hist['BB_lower'].iloc[-1]) if not hist['BB_upper'].isna().iloc[-1] else 0.5
                },
                'price_volatility': hist['Price_Change'].std(),
                'volume_trend': hist['Volume_Change'].rolling(5).mean().iloc[-1] if len(hist) >= 5 else 0
            }
            
            self.stock_data.append(latest_data)
            
            # Keep only last 100 data points
            if len(self.stock_data) > 100:
                self.stock_data = self.stock_data[-100:]
            
            logging.info(f"Yahoo Finance stock data updated: ${current_price:.2f} ({latest_data['change']:.2f}%)")
            return latest_data
            
        except Exception as e:
            logging.error(f"Error in Yahoo Finance fallback: {e}")
            return {}

    def scrape_company_news(self) -> List[Dict]:
        """Get news using enhanced news fetcher"""
        try:
            # Use enhanced news fetcher for better news coverage
            news_items = self.enhanced_news_fetcher.get_enhanced_news()
            
            if news_items:
                # Analyze sentiment for news items
                news_items = self.enhanced_news_fetcher.analyze_news_sentiment(news_items)
                
                # Add to news data list
                self.news_data.extend(news_items)
                
                # Keep only last 50 news items
                if len(self.news_data) > 50:
                    self.news_data = self.news_data[-50:]
                
                logging.info(f"Enhanced news fetched: {len(news_items)} articles from NewsAPI")
                return news_items
            else:
                logging.info("No enhanced news available, falling back to website scraping")
                return self._scrape_website_news_fallback()
                
        except Exception as e:
            logging.error(f"Error fetching enhanced news: {e}")
            return self._scrape_website_news_fallback()

    def _scrape_website_news_fallback(self) -> List[Dict]:
        """Fallback method for website scraping"""
        try:
            news_items = []
            
            # Scrape official website
            response = self._make_request(self.urls['official'])
            if response:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Look for news headlines
                headlines = soup.find_all(['h1', 'h2', 'h3'], limit=5)
                
                for headline in headlines:
                    text = headline.get_text().strip()
                    if text and len(text) > 10:
                        sentiment = self.analyze_sentiment(text)
                        
                        news_item = {
                            'source': 'Official Website',
                            'title': text,
                            'timestamp': datetime.now().isoformat(),
                            'sentiment': sentiment
                        }
                        news_items.append(news_item)
            
            logging.info(f"Scraped {len(news_items)} news items from website")
            return news_items
            
        except Exception as e:
            logging.error(f"Error scraping website news: {e}")
            return []

    def analyze_sentiment(self, text: str) -> Dict:
        """Analyze sentiment of text using multiple methods"""
        try:
            # VADER sentiment
            vader_scores = self.sentiment_analyzer.polarity_scores(text)
            
            # TextBlob sentiment
            blob = TextBlob(text)
            textblob_polarity = blob.sentiment.polarity
            textblob_subjectivity = blob.sentiment.subjectivity
            
            # Combined sentiment score
            combined_score = (vader_scores['compound'] + textblob_polarity) / 2
            
            return {
                'vader_compound': vader_scores['compound'],
                'vader_positive': vader_scores['pos'],
                'vader_negative': vader_scores['neg'],
                'vader_neutral': vader_scores['neu'],
                'textblob_polarity': textblob_polarity,
                'textblob_subjectivity': textblob_subjectivity,
                'combined_score': combined_score
            }
        except Exception as e:
            logging.error(f"Error analyzing sentiment: {e}")
            return {'combined_score': 0}

    def predict_stock_movement(self) -> Dict:
        """Predict stock price movement using ML model"""
        if len(self.stock_data) < 20:
            return {'prediction': 0, 'confidence': 0, 'model_trained': False}
        
        try:
            # Prepare features
            df = pd.DataFrame(self.stock_data)
            
            # Create features with comprehensive NaN handling
            features = []
            for i in range(len(df) - 5):
                feature_row = []
                for j in range(5):
                    idx = i + j
                    
                    # Handle NaN values in price, change, and volume with safe defaults
                    try:
                        price = float(df.iloc[idx]['price']) if pd.notna(df.iloc[idx]['price']) else 0.0
                    except (ValueError, TypeError):
                        price = 0.0
                        
                    try:
                        change = float(df.iloc[idx]['change']) if pd.notna(df.iloc[idx]['change']) else 0.0
                    except (ValueError, TypeError):
                        change = 0.0
                        
                    try:
                        volume = float(df.iloc[idx]['volume']) if pd.notna(df.iloc[idx]['volume']) else 0.0
                    except (ValueError, TypeError):
                        volume = 0.0
                    
                    # Safely get technical indicators with defaults
                    tech_indicators = df.iloc[idx].get('technical_indicators', {})
                    if not isinstance(tech_indicators, dict):
                        tech_indicators = {}
                    
                    try:
                        rsi = float(tech_indicators.get('rsi', 50)) if tech_indicators.get('rsi') is not None else 50.0
                    except (ValueError, TypeError):
                        rsi = 50.0
                        
                    try:
                        macd = float(tech_indicators.get('macd', 0)) if tech_indicators.get('macd') is not None else 0.0
                    except (ValueError, TypeError):
                        macd = 0.0
                        
                    try:
                        price_volatility = float(df.iloc[idx].get('price_volatility', 0)) if df.iloc[idx].get('price_volatility') is not None else 0.0
                    except (ValueError, TypeError):
                        price_volatility = 0.0
                        
                    try:
                        volume_trend = float(df.iloc[idx].get('volume_trend', 0)) if df.iloc[idx].get('volume_trend') is not None else 0.0
                    except (ValueError, TypeError):
                        volume_trend = 0.0
                    
                    feature_row.extend([
                        price,
                        change,
                        volume,
                        rsi,
                        macd,
                        price_volatility,
                        volume_trend
                    ])
                features.append(feature_row)
            
            # Create targets (future price change)
            targets = []
            for i in range(5, len(df)):
                future_price = df.iloc[i]['price']
                current_price = df.iloc[i-5]['price']
                price_change = (future_price - current_price) / current_price
                targets.append(price_change)
            
            if len(features) < 10:
                return {'prediction': 0, 'confidence': 0, 'model_trained': False}
            
            # Convert to numpy arrays and ensure no NaN values
            X = np.array(features[:-5])  # Use all but last 5 for training
            y = np.array(targets)
            
            # Final NaN check and replacement
            if np.isnan(X).any():
                logging.warning("NaN values found in features, replacing with 0")
                X = np.nan_to_num(X, nan=0.0)
            
            if np.isnan(y).any():
                logging.warning("NaN values found in targets, replacing with 0")
                y = np.nan_to_num(y, nan=0.0)
            
            X_scaled = self.scaler.fit_transform(X)
            self.model.fit(X_scaled, y)
            self.model_trained = True
            
            # Make prediction
            latest_features = np.array(features[-1:])
            latest_scaled = self.scaler.transform(latest_features)
            prediction = self.model.predict(latest_scaled)[0]
            
            # Calculate confidence based on model performance
            train_predictions = self.model.predict(X_scaled)
            mse = np.mean((train_predictions - y) ** 2)
            confidence = max(0, 1 - mse)
            
            return {
                'prediction': prediction,
                'confidence': confidence,
                'model_trained': True,
                'prediction_horizon': f'{self.prediction_window} days'
            }
            
        except Exception as e:
            logging.error(f"Error predicting stock movement: {e}")
            return {'prediction': 0, 'confidence': 0, 'model_trained': False}

    def check_exponential_growth_indicators(self) -> Dict:
        """Check for sophisticated alert conditions based on rapid price movements, SMA crossovers, and RSI"""
        if len(self.stock_data) < 20:  # Need more data for SMA 20
            return {'alert': False, 'reason': 'Insufficient data (need at least 20 data points)'}
        
        try:
            recent_data = self.stock_data[-20:]  # Use last 20 data points
            prices = [d['price'] for d in recent_data]
            volumes = [d['volume'] for d in recent_data]
            timestamps = [d['timestamp'] for d in recent_data]
            
            # Calculate time-based metrics
            current_price = prices[-1]
            current_time = timestamps[-1]
            
            # 1. RAPID PRICE MOVEMENT ALERTS (within different timeframes)
            alert_conditions = []
            alert_severity = 0
            
            # Check 1-hour rapid movement (if we have hourly data)
            if len(prices) >= 6:  # Assuming 10-minute intervals, 6 = 1 hour
                hour_ago_price = prices[-6]
                hour_change = (current_price - hour_ago_price) / hour_ago_price
                if abs(hour_change) > 0.02:  # 2% in 1 hour
                    alert_conditions.append(f"Rapid 1-hour movement: {hour_change:+.2%}")
                    alert_severity += 2 if abs(hour_change) > 0.03 else 1
            
            # Check 30-minute rapid movement
            if len(prices) >= 3:
                thirty_min_ago_price = prices[-3]
                thirty_min_change = (current_price - thirty_min_ago_price) / thirty_min_ago_price
                if abs(thirty_min_change) > 0.015:  # 1.5% in 30 minutes
                    alert_conditions.append(f"Rapid 30-min movement: {thirty_min_change:+.2%}")
                    alert_severity += 2 if abs(thirty_min_change) > 0.025 else 1
            
            # Check 10-minute rapid movement
            if len(prices) >= 1:
                ten_min_ago_price = prices[-1]  # Previous data point
                ten_min_change = (current_price - ten_min_ago_price) / ten_min_ago_price
                if abs(ten_min_change) > 0.01:  # 1% in 10 minutes
                    alert_conditions.append(f"Rapid 10-min movement: {ten_min_change:+.2%}")
                    alert_severity += 2 if abs(ten_min_change) > 0.015 else 1
            
            # 2. SMA 20 CROSSOVER ALERTS
            sma_values = []
            for i, data_point in enumerate(recent_data):
                tech_indicators = data_point.get('technical_indicators', {})
                sma_20 = tech_indicators.get('sma_20', 0)
                if sma_20 > 0:
                    sma_values.append(sma_20)
            
            if len(sma_values) >= 2:
                current_sma = sma_values[-1]
                previous_sma = sma_values[-2]
                
                # Price crossing above SMA 20 (bullish)
                if current_price > current_sma and prices[-2] <= previous_sma:
                    alert_conditions.append(f"Bullish SMA 20 crossover: Price ${current_price:.2f} > SMA ${current_sma:.2f}")
                    alert_severity += 2
                
                # Price crossing below SMA 20 (bearish)
                elif current_price < current_sma and prices[-2] >= previous_sma:
                    alert_conditions.append(f"Bearish SMA 20 crossover: Price ${current_price:.2f} < SMA ${current_sma:.2f}")
                    alert_severity += 2
                
                # Price significantly above/below SMA 20
                sma_distance = (current_price - current_sma) / current_sma
                if abs(sma_distance) > 0.02:  # 2% from SMA
                    direction = "above" if sma_distance > 0 else "below"
                    alert_conditions.append(f"Price {direction} SMA 20 by {abs(sma_distance):.2%}")
                    alert_severity += 1
            
            # 3. RSI ALERTS
            rsi_values = []
            for data_point in recent_data:
                tech_indicators = data_point.get('technical_indicators', {})
                rsi = tech_indicators.get('rsi', 50)
                if rsi > 0:
                    rsi_values.append(rsi)
            
            if len(rsi_values) >= 2:
                current_rsi = rsi_values[-1]
                previous_rsi = rsi_values[-2]
                
                # RSI overbought conditions
                if current_rsi > 70:
                    alert_conditions.append(f"RSI overbought: {current_rsi:.1f}")
                    alert_severity += 2
                elif current_rsi > 60 and previous_rsi <= 60:
                    alert_conditions.append(f"RSI entering overbought zone: {current_rsi:.1f}")
                    alert_severity += 1
                
                # RSI oversold conditions
                elif current_rsi < 30:
                    alert_conditions.append(f"RSI oversold: {current_rsi:.1f}")
                    alert_severity += 2
                elif current_rsi < 40 and previous_rsi >= 40:
                    alert_conditions.append(f"RSI entering oversold zone: {current_rsi:.1f}")
                    alert_severity += 1
                
                # RSI momentum
                rsi_change = current_rsi - previous_rsi
                if abs(rsi_change) > 10:  # Rapid RSI change
                    direction = "rising" if rsi_change > 0 else "falling"
                    alert_conditions.append(f"Rapid RSI {direction}: {abs(rsi_change):.1f} points")
                    alert_severity += 1
            
            # 4. VOLUME SPIKE ALERTS
            if len(volumes) >= 5:
                recent_avg_volume = sum(volumes[-5:]) / 5
                current_volume = volumes[-1]
                volume_ratio = current_volume / recent_avg_volume if recent_avg_volume > 0 else 1
                
                if volume_ratio > 2.0:  # 2x average volume
                    alert_conditions.append(f"Volume spike: {volume_ratio:.1f}x average")
                    alert_severity += 2
                elif volume_ratio > 1.5:  # 1.5x average volume
                    alert_conditions.append(f"High volume: {volume_ratio:.1f}x average")
                    alert_severity += 1
            
            # 5. PRICE MOMENTUM ALERTS
            if len(prices) >= 5:
                # Calculate price momentum (rate of change)
                price_momentum = (prices[-1] - prices[-5]) / prices[-5]
                if abs(price_momentum) > 0.03:  # 3% momentum
                    direction = "positive" if price_momentum > 0 else "negative"
                    alert_conditions.append(f"Strong {direction} momentum: {abs(price_momentum):.2%}")
                    alert_severity += 1
            
            # Determine alert level based on severity
            alert_level = "NONE"
            if alert_severity >= 5:
                alert_level = "HIGH"
            elif alert_severity >= 3:
                alert_level = "MEDIUM"
            elif alert_severity >= 1:
                alert_level = "LOW"
            
            # Trigger alert if severity is medium or high
            alert = alert_severity >= 3
            
            return {
                'alert': alert,
                'alert_level': alert_level,
                'severity_score': alert_severity,
                'reason': '; '.join(alert_conditions) if alert_conditions else 'No significant indicators',
                'metrics': {
                    'current_price': current_price,
                    'current_rsi': rsi_values[-1] if rsi_values else 50,
                    'current_sma': sma_values[-1] if sma_values else 0,
                    'price_momentum': price_momentum if len(prices) >= 5 else 0,
                    'volume_ratio': volume_ratio if len(volumes) >= 5 else 1
                }
            }
            
        except Exception as e:
            logging.error(f"Error checking exponential growth indicators: {e}")
            return {'alert': False, 'reason': f'Error: {e}', 'alert_level': 'ERROR'}

    def send_alert(self, alert_data: Dict):
        """Send alert when sophisticated market conditions are detected"""
        try:
            # Safely get technical indicators
            latest_data = self.stock_data[-1]
            tech_indicators = latest_data.get('technical_indicators', {})
            rsi = tech_indicators.get('rsi', 50)
            macd = tech_indicators.get('macd', 0)
            sma_20 = tech_indicators.get('sma_20', 0)
            
            # Get alert level and severity
            alert_level = alert_data.get('alert_level', 'UNKNOWN')
            severity_score = alert_data.get('severity_score', 0)
            
            alert_message = f"""
MARKET ALERT - {self.company_name} ({self.ticker_symbol})
Alert Level: {alert_level} (Severity: {severity_score})

Current Price: ${latest_data['price']:.2f}
Alert Reason: {alert_data['reason']}

Technical Indicators:
- RSI: {rsi:.1f}
- MACD: {macd:.4f}
- SMA 20: ${sma_20:.2f}
- Price vs SMA: {((latest_data['price'] - sma_20) / sma_20 * 100):+.2f}%

Market Metrics:
- Price Momentum: {alert_data['metrics'].get('price_momentum', 0):+.2%}
- Volume Ratio: {alert_data['metrics'].get('volume_ratio', 1):.1f}x average

Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            """
            
            # Save alert to file with UTF-8 encoding
            try:
                with open('alerts.log', 'a', encoding='utf-8') as f:
                    f.write(f"\n{datetime.now().isoformat()}\n{alert_message}\n{'='*50}\n")
            except Exception as e:
                logging.error(f"Error writing to alerts.log: {e}")
            
            # Print to console (without emoji)
            print(alert_message)
            logging.warning(f"MARKET ALERT ({alert_level}): {alert_data['reason']}")
            
            # Also log to a separate alert file with proper encoding
            try:
                with open('alerts.txt', 'a', encoding='utf-8') as f:
                    f.write(f"\n{datetime.now().isoformat()}\n{alert_message}\n{'='*50}\n")
            except Exception as e:
                logging.error(f"Error writing to alerts.txt: {e}")
            
            # Here you could add email, SMS, or webhook notifications
            # For now, we'll just log and print
            
        except Exception as e:
            logging.error(f"Error sending alert: {e}")

    def run_monitoring_cycle(self):
        """Run one complete monitoring cycle"""
        try:
            logging.info("Starting monitoring cycle...")
            
            # Get stock data
            stock_data = self.get_stock_data()
            if not stock_data:
                logging.warning("Failed to get stock data")
                return
            
            # Scrape news
            news_items = self.scrape_company_news()
            
            # Get social sentiment
            social_result = self.social_monitor.run_social_monitoring()
            if social_result:
                self.social_sentiment.append(social_result)
                # Keep only last 100 social sentiment entries
                if len(self.social_sentiment) > 100:
                    self.social_sentiment = self.social_sentiment[-100:]
            
            # Check for exponential growth
            alert_data = self.check_exponential_growth_indicators()
            
            if alert_data['alert']:
                self.send_alert(alert_data)
            
            # Save data to file
            self.save_data()
            
            # Print summary to console
            print("\n=== Monitoring Summary ===")
            print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"Current Price: ${stock_data['price']:.2f}")
            print(f"Price Change: {stock_data['change']:.2f}%")
            print(f"Volume: {stock_data['volume']:,}")
            if news_items:
                avg_sentiment = sum([n['sentiment']['combined_score'] for n in news_items if 'sentiment' in n and 'combined_score' in n['sentiment']]) / len(news_items)
                print(f"News Sentiment (avg): {avg_sentiment:.3f}")
            else:
                print("News Sentiment: No news items")
            if social_result and 'sentiment_summary' in social_result:
                ss = social_result['sentiment_summary']
                print(f"Social Sentiment: {ss.get('overall_sentiment', 0):.3f} (Pos: {ss.get('positive_posts', 0)}, Neg: {ss.get('negative_posts', 0)}, Neu: {ss.get('neutral_posts', 0)})")
            else:
                print("Social Sentiment: No data")
            print("==========================\n")
            logging.info("Monitoring cycle completed")
            
        except Exception as e:
            logging.error(f"Error in monitoring cycle: {e}")

    def save_data(self):
        """Save monitoring data to JSON file with proper encoding and error handling"""
        try:
            data = {
                'last_updated': datetime.now().isoformat(),
                'stock_data': self.stock_data,
                'news_data': self.news_data,
                'social_sentiment': self.social_sentiment
            }
            
            # Create a backup of the current file if it exists
            if os.path.exists('monitoring_data.json'):
                backup_name = f'monitoring_data_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
                try:
                    import shutil
                    shutil.copy2('monitoring_data.json', backup_name)
                except Exception as e:
                    logging.warning(f"Could not create backup: {e}")
            
            # Save with proper encoding and error handling
            with open('monitoring_data.json', 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str, ensure_ascii=False)
                
            logging.info(f"Data saved: {len(self.stock_data)} stock records, {len(self.news_data)} news items, {len(self.social_sentiment)} social posts")
                
        except Exception as e:
            logging.error(f"Error saving data: {e}")
            # Try to save a minimal version if the full save fails
            try:
                minimal_data = {
                    'last_updated': datetime.now().isoformat(),
                    'stock_data': self.stock_data[-10:] if self.stock_data else [],  # Keep only last 10 records
                    'news_data': self.news_data[-20:] if self.news_data else [],     # Keep only last 20 records
                    'social_sentiment': self.social_sentiment[-10:] if self.social_sentiment else []  # Keep only last 10 records
                }
                with open('monitoring_data.json', 'w', encoding='utf-8') as f:
                    json.dump(minimal_data, f, indent=2, default=str, ensure_ascii=False)
                logging.info("Saved minimal data backup")
            except Exception as backup_error:
                logging.error(f"Failed to save even minimal data: {backup_error}")

    def start_monitoring(self, interval_minutes: int = 10):
        """Start continuous monitoring"""
        logging.info(f"Starting {self.company_name} monitoring (interval: {interval_minutes} minutes)")
        
        # Run initial cycle
        self.run_monitoring_cycle()
        
        # Schedule regular monitoring
        schedule.every(interval_minutes).minutes.do(self.run_monitoring_cycle)
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logging.info("Monitoring stopped by user")
        except Exception as e:
            logging.error(f"Error in monitoring loop: {e}")

if __name__ == "__main__":
    monitor = TakeTwoMonitor()
    monitor.start_monitoring(interval_minutes=10) 