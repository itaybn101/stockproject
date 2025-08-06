#!/usr/bin/env python3
import requests
import logging
import time
import random
from datetime import datetime, timedelta
from typing import Dict, Optional, List
from bs4 import BeautifulSoup
from config import Config

class EnhancedNewsFetcher:
    def __init__(self):
        self.config = Config()
        self.last_request_time = 0
        self.min_request_interval = 2  # seconds between requests
        
        # News APIs
        self.news_apis = {
            'newsapi': {
                'base_url': 'https://newsapi.org/v2',
                'key': self.config.NEWS_API_KEY,
                'enabled': bool(self.config.NEWS_API_KEY)
            }
        }
        
        # News sources to scrape
        self.news_sources = {
            'take_two_official': {
                'url': 'https://www.take2games.com/',
                'name': 'Take-Two Official',
                'enabled': True
            },
            'take_two_ir': {
                'url': 'https://ir.take2games.com/',
                'name': 'Take-Two IR',
                'enabled': True
            },
            'take_two_press': {
                'url': 'https://ir.take2games.com/',
                'name': 'Take-Two IR',
                'enabled': True
            },
            'rockstar_games': {
                'url': 'https://www.rockstargames.com/',
                'name': 'Rockstar Games',
                'enabled': True
            },
            '2k_games': {
                'url': 'https://2k.com/',
                'name': '2K Games',
                'enabled': True
            }
        }
        
        # Search terms for Take-Two Interactive
        self.search_terms = [
            'Take-Two Interactive',
            'Take2Games',
            'TTWO',
            'Rockstar Games',
            '2K Games',
            'GTA 6',
            'Grand Theft Auto',
            'Red Dead Redemption',
            'Civilization',
            'NBA 2K',
            'WWE 2K'
        ]
        
        logging.info("Enhanced News Fetcher initialized with multiple sources")

    def _rate_limit(self):
        """Ensure minimum time between requests"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last
            time.sleep(sleep_time)
        self.last_request_time = time.time()

    def _make_request(self, url: str, params: Dict = None, headers: Dict = None, max_retries: int = 3) -> Optional[requests.Response]:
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
                response = requests.get(url, params=params, headers=headers, timeout=15)
                
                if response.status_code == 429:
                    wait_time = (2 ** attempt) + random.uniform(1, 3)
                    logging.warning(f"Rate limited (429). Waiting {wait_time:.1f} seconds before retry {attempt + 1}/{max_retries}")
                    time.sleep(wait_time)
                    continue
                elif response.status_code == 200:
                    return response
                else:
                    logging.warning(f"HTTP {response.status_code} for {url}")
                    if attempt == max_retries - 1:
                        return None
                    time.sleep(2)
                    
            except requests.exceptions.RequestException as e:
                logging.error(f"Request error for {url}: {e}")
                if attempt == max_retries - 1:
                    return None
                time.sleep(2)
        
        return None

    def get_newsapi_news(self, query: str, max_articles: int = 10) -> List[Dict]:
        """Get news from NewsAPI"""
        if not self.news_apis['newsapi']['enabled']:
            return []
            
        try:
            url = f"{self.news_apis['newsapi']['base_url']}/everything"
            params = {
                'q': query,
                'apiKey': self.news_apis['newsapi']['key'],
                'language': 'en',
                'sortBy': 'publishedAt',
                'pageSize': max_articles,
                'from': (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            }
            
            response = self._make_request(url, params=params)
            if not response:
                return []
                
            data = response.json()
            articles = data.get('articles', [])
            
            news_items = []
            for article in articles:
                news_item = {
                    'source': 'NewsAPI',
                    'title': article.get('title', ''),
                    'description': article.get('description', ''),
                    'url': article.get('url', ''),
                    'published_at': article.get('publishedAt', ''),
                    'source_name': article.get('source', {}).get('name', ''),
                    'query': query,
                    'timestamp': datetime.now().isoformat()
                }
                news_items.append(news_item)
            
            logging.info(f"Fetched {len(news_items)} news articles for query: {query}")
            return news_items
            
        except Exception as e:
            logging.error(f"Error fetching NewsAPI data: {e}")
            return []

    def scrape_take_two_official(self) -> List[Dict]:
        """Scrape news from Take-Two official website"""
        try:
            response = self._make_request(self.news_sources['take_two_official']['url'])
            if not response:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            news_items = []
            
            # Look for news headlines, press releases, announcements
            headlines = soup.find_all(['h1', 'h2', 'h3', 'h4'], limit=10)
            
            for headline in headlines:
                text = headline.get_text().strip()
                if text and len(text) > 10 and any(term.lower() in text.lower() for term in ['game', 'release', 'announce', 'update', 'news']):
                    # Try to find description from nearby elements
                    description = ''
                    parent = headline.parent
                    if parent:
                        # Look for paragraph or div with description
                        desc_elem = parent.find(['p', 'div', 'span'])
                        if desc_elem:
                            desc_text = desc_elem.get_text().strip()
                            if desc_text and desc_text != text:
                                description = desc_text[:200]  # Limit description length
                    
                    # If no description found, use title as description for sentiment analysis
                    if not description:
                        description = text
                    
                    news_item = {
                        'source': 'Take-Two Official',
                        'title': text,
                        'description': description,
                        'url': self.news_sources['take_two_official']['url'],
                        'published_at': datetime.now().isoformat(),
                        'source_name': 'Take-Two Interactive',
                        'query': 'official_website',
                        'timestamp': datetime.now().isoformat()
                    }
                    news_items.append(news_item)
            
            logging.info(f"Scraped {len(news_items)} items from Take-Two official website")
            return news_items
            
        except Exception as e:
            logging.error(f"Error scraping Take-Two official website: {e}")
            return []

    def scrape_take_two_press_releases(self) -> List[Dict]:
        """Scrape news from Take-Two IR site"""
        try:
            response = self._make_request(self.news_sources['take_two_press']['url'])
            if not response:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            news_items = []
            
            # Look for news links and titles
            news_links = soup.find_all('a', href=True, limit=15)
            
            for link in news_links:
                text = link.get_text().strip()
                href = link.get('href', '')
                
                if text and len(text) > 10 and any(term.lower() in text.lower() for term in ['release', 'announce', 'report', 'earnings', 'quarterly', 'news', 'update']):
                    # Try to find description from nearby elements
                    description = ''
                    parent = link.parent
                    if parent:
                        # Look for paragraph or div with description
                        desc_elem = parent.find(['p', 'div', 'span'])
                        if desc_elem:
                            desc_text = desc_elem.get_text().strip()
                            if desc_text and desc_text != text:
                                description = desc_text[:200]  # Limit description length
                    
                    # If no description found, use title as description for sentiment analysis
                    if not description:
                        description = text
                    
                    news_item = {
                        'source': 'Take-Two IR',
                        'title': text,
                        'description': description,
                        'url': href if href.startswith('http') else f"https://ir.take2games.com{href}",
                        'published_at': datetime.now().isoformat(),
                        'source_name': 'Take-Two Interactive',
                        'query': 'ir_news',
                        'timestamp': datetime.now().isoformat()
                    }
                    news_items.append(news_item)
            
            logging.info(f"Scraped {len(news_items)} news items from Take-Two IR")
            return news_items
            
        except Exception as e:
            logging.error(f"Error scraping Take-Two IR: {e}")
            return []

    def scrape_rockstar_games(self) -> List[Dict]:
        """Scrape news from Rockstar Games website"""
        try:
            response = self._make_request(self.news_sources['rockstar_games']['url'])
            if not response:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            news_items = []
            
            # Look for news headlines and announcements
            headlines = soup.find_all(['h1', 'h2', 'h3', 'h4'], limit=10)
            
            for headline in headlines:
                text = headline.get_text().strip()
                if text and len(text) > 10 and any(term.lower() in text.lower() for term in ['gta', 'red dead', 'announce', 'update', 'release', 'news']):
                    # Try to find description from nearby elements
                    description = ''
                    parent = headline.parent
                    if parent:
                        # Look for paragraph or div with description
                        desc_elem = parent.find(['p', 'div', 'span'])
                        if desc_elem:
                            desc_text = desc_elem.get_text().strip()
                            if desc_text and desc_text != text:
                                description = desc_text[:200]  # Limit description length
                    
                    # If no description found, use title as description for sentiment analysis
                    if not description:
                        description = text
                    
                    news_item = {
                        'source': 'Rockstar Games',
                        'title': text,
                        'description': description,
                        'url': self.news_sources['rockstar_games']['url'],
                        'published_at': datetime.now().isoformat(),
                        'source_name': 'Rockstar Games',
                        'query': 'rockstar_news',
                        'timestamp': datetime.now().isoformat()
                    }
                    news_items.append(news_item)
            
            logging.info(f"Scraped {len(news_items)} items from Rockstar Games")
            return news_items
            
        except Exception as e:
            logging.error(f"Error scraping Rockstar Games: {e}")
            return []

    def scrape_2k_games(self) -> List[Dict]:
        """Scrape news from 2K Games website"""
        try:
            response = self._make_request(self.news_sources['2k_games']['url'])
            if not response:
                return []
            
            soup = BeautifulSoup(response.content, 'html.parser')
            news_items = []
            
            # Look for news headlines and announcements
            headlines = soup.find_all(['h1', 'h2', 'h3', 'h4'], limit=10)
            
            for headline in headlines:
                text = headline.get_text().strip()
                if text and len(text) > 10 and any(term.lower() in text.lower() for term in ['nba', 'wwe', 'civilization', 'announce', 'update', 'release', 'news']):
                    # Try to find description from nearby elements
                    description = ''
                    parent = headline.parent
                    if parent:
                        # Look for paragraph or div with description
                        desc_elem = parent.find(['p', 'div', 'span'])
                        if desc_elem:
                            desc_text = desc_elem.get_text().strip()
                            if desc_text and desc_text != text:
                                description = desc_text[:200]  # Limit description length
                    
                    # If no description found, use title as description for sentiment analysis
                    if not description:
                        description = text
                    
                    news_item = {
                        'source': '2K Games',
                        'title': text,
                        'description': description,
                        'url': self.news_sources['2k_games']['url'],
                        'published_at': datetime.now().isoformat(),
                        'source_name': '2K Games',
                        'query': '2k_news',
                        'timestamp': datetime.now().isoformat()
                    }
                    news_items.append(news_item)
            
            logging.info(f"Scraped {len(news_items)} items from 2K Games")
            return news_items
            
        except Exception as e:
            logging.error(f"Error scraping 2K Games: {e}")
            return []

    def scrape_gaming_news_sites(self) -> List[Dict]:
        """Scrape gaming news sites for Take-Two related news"""
        news_items = []
        
        # Use more reliable gaming news sources
        gaming_sites = [
            {
                'name': 'IGN',
                'url': 'https://www.ign.com/',
                'selectors': ['h1', 'h2', 'h3', '.article-title', '.headline']
            },
            {
                'name': 'GameSpot',
                'url': 'https://www.gamespot.com/',
                'selectors': ['h1', 'h2', 'h3', '.card-title', '.headline']
            }
        ]
        
        for site in gaming_sites[:1]:  # Limit to 1 site to avoid rate limits
            try:
                response = self._make_request(site['url'])
                if not response:
                    continue
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Look for headlines
                for selector in site['selectors']:
                    headlines = soup.select(selector)
                    for headline in headlines[:3]:  # Limit to 3 headlines per site
                        text = headline.get_text().strip()
                        if text and len(text) > 10 and any(term.lower() in text.lower() for term in ['take-two', 'rockstar', 'gta', '2k', 'grand theft']):
                            news_item = {
                                'source': site['name'],
                                'title': text,
                                'description': '',
                                'url': site['url'],
                                'published_at': datetime.now().isoformat(),
                                'source_name': site['name'],
                                'query': 'gaming_news',
                                'timestamp': datetime.now().isoformat()
                            }
                            news_items.append(news_item)
                
                time.sleep(2)  # Be respectful to gaming sites
                
            except Exception as e:
                logging.error(f"Error scraping {site['name']}: {e}")
                continue
        
        logging.info(f"Scraped {len(news_items)} items from gaming news sites")
        return news_items

    def get_enhanced_news(self) -> List[Dict]:
        """Get news from multiple sources"""
        all_news = []
        
        # 1. Get news from NewsAPI
        for term in self.search_terms[:3]:  # Limit to first 3 terms to avoid rate limits
            try:
                newsapi_news = self.get_newsapi_news(term, max_articles=5)
                all_news.extend(newsapi_news)
                time.sleep(1)  # Add delay between queries
            except Exception as e:
                logging.warning(f"Error fetching news for term '{term}': {e}")
                continue
        
        # 2. Scrape Take-Two official website
        try:
            official_news = self.scrape_take_two_official()
            all_news.extend(official_news)
        except Exception as e:
            logging.warning(f"Error scraping official website: {e}")
        
        # 3. Scrape Take-Two IR news
        try:
            ir_news = self.scrape_take_two_press_releases()
            all_news.extend(ir_news)
        except Exception as e:
            logging.warning(f"Error scraping IR news: {e}")
        
        # 4. Scrape Rockstar Games website
        try:
            rockstar_news = self.scrape_rockstar_games()
            all_news.extend(rockstar_news)
        except Exception as e:
            logging.warning(f"Error scraping Rockstar Games: {e}")
        
        # 5. Scrape 2K Games website
        try:
            twok_news = self.scrape_2k_games()
            all_news.extend(twok_news)
        except Exception as e:
            logging.warning(f"Error scraping 2K Games: {e}")
        
        # 6. Scrape gaming news sites
        try:
            gaming_news = self.scrape_gaming_news_sites()
            all_news.extend(gaming_news)
        except Exception as e:
            logging.warning(f"Error scraping gaming news sites: {e}")
        
        # Remove duplicates based on title
        unique_news = []
        seen_titles = set()
        
        for news in all_news:
            title_hash = hash(news.get('title', '')[:50])
            if title_hash not in seen_titles:
                seen_titles.add(title_hash)
                unique_news.append(news)
        
        logging.info(f"Total unique news articles from all sources: {len(unique_news)}")
        return unique_news

    def analyze_news_sentiment(self, news_items: List[Dict]) -> List[Dict]:
        """Analyze sentiment for news items"""
        from textblob import TextBlob
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        
        sentiment_analyzer = SentimentIntensityAnalyzer()
        
        for news in news_items:
            # Get title and description
            title = news.get('title', '')
            description = news.get('description', '')
            
            # Combine title and description for sentiment analysis
            # If description is empty or same as title, just use title
            if not description or description == title:
                text = title
            else:
                text = f"{title} {description}"
            
            # Ensure we have some text to analyze
            if not text.strip():
                # Fallback to title if no text available
                text = title if title else "neutral"
            
            # VADER sentiment
            vader_scores = sentiment_analyzer.polarity_scores(text)
            
            # TextBlob sentiment
            blob = TextBlob(text)
            textblob_polarity = blob.sentiment.polarity
            textblob_subjectivity = blob.sentiment.subjectivity
            
            # Combined sentiment score
            combined_score = (vader_scores['compound'] + textblob_polarity) / 2
            
            # Add some context-based sentiment for gaming terms
            gaming_positive_terms = ['release', 'announce', 'update', 'new', 'exclusive', 'trailer', 'gameplay']
            gaming_negative_terms = ['delay', 'cancel', 'bug', 'glitch', 'crash', 'broken', 'disappointing']
            
            title_lower = title.lower()
            context_bonus = 0
            
            # Add small positive bonus for gaming-related positive terms
            for term in gaming_positive_terms:
                if term in title_lower:
                    context_bonus += 0.1
                    break
            
            # Add small negative bonus for gaming-related negative terms
            for term in gaming_negative_terms:
                if term in title_lower:
                    context_bonus -= 0.1
                    break
            
            # Apply context bonus (but keep within reasonable bounds)
            combined_score = max(-1.0, min(1.0, combined_score + context_bonus))
            
            news['sentiment'] = {
                'vader_compound': vader_scores['compound'],
                'vader_positive': vader_scores['pos'],
                'vader_negative': vader_scores['neg'],
                'vader_neutral': vader_scores['neu'],
                'textblob_polarity': textblob_polarity,
                'textblob_subjectivity': textblob_subjectivity,
                'combined_score': combined_score
            }
        
        return news_items

if __name__ == "__main__":
    # Test the enhanced news fetcher
    fetcher = EnhancedNewsFetcher()
    news = fetcher.get_enhanced_news()
    news_with_sentiment = fetcher.analyze_news_sentiment(news)
    print(f"Enhanced news data from multiple sources: {len(news_with_sentiment)} articles")
    for item in news_with_sentiment[:5]:
        print(f"- {item['source']}: {item['title'][:60]}... (Sentiment: {item['sentiment']['combined_score']:.3f})") 