import tweepy
import requests
import json
import logging
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from textblob import TextBlob
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from config import Config

class SocialMediaMonitor:
    def __init__(self):
        self.config = Config()
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
        self.twitter_api = None
        self.social_data = []
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 3  # seconds between requests
        
        # Initialize Twitter API if credentials are available
        if all([self.config.TWITTER_API_KEY, self.config.TWITTER_API_SECRET, 
                self.config.TWITTER_ACCESS_TOKEN, self.config.TWITTER_ACCESS_TOKEN_SECRET]):
            self._init_twitter_api()
        
        logging.info("Social Media Monitor initialized")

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
                'User-Agent': 'Take-Two-Monitor/1.0 (https://github.com/your-repo)',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }
        
        for attempt in range(max_retries):
            try:
                self._rate_limit()
                response = requests.get(url, headers=headers, params=params, timeout=15)
                
                if response.status_code == 429:
                    wait_time = (2 ** attempt) + random.uniform(1, 3)  # Exponential backoff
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

    def _init_twitter_api(self):
        """Initialize Twitter API client"""
        try:
            auth = tweepy.OAuthHandler(self.config.TWITTER_API_KEY, self.config.TWITTER_API_SECRET)
            auth.set_access_token(self.config.TWITTER_ACCESS_TOKEN, self.config.TWITTER_ACCESS_TOKEN_SECRET)
            self.twitter_api = tweepy.API(auth, wait_on_rate_limit=True)
            logging.info("Twitter API initialized successfully")
        except Exception as e:
            logging.error(f"Failed to initialize Twitter API: {e}")

    def get_twitter_sentiment(self) -> List[Dict]:
        """Get recent tweets about Take-Two Interactive and analyze sentiment"""
        if not self.twitter_api:
            logging.info("Twitter API not available - skipping Twitter sentiment")
            return []
        
        try:
            # Search for tweets mentioning Take-Two Interactive
            search_queries = [
                f"@{self.config.SOCIAL_MEDIA['twitter']}",
                "Take-Two Interactive",
                "Take2Games",
                "TTWO stock",
                "GTA 6",
                "Rockstar Games"
            ]
            
            all_tweets = []
            
            for query in search_queries:
                try:
                    # Add delay between queries
                    time.sleep(1)
                    
                    tweets = self.twitter_api.search_tweets(
                        q=query,
                        lang="en",
                        count=20,  # Reduced from 50 to avoid rate limits
                        tweet_mode="extended"
                    )
                    
                    for tweet in tweets:
                        # Skip retweets
                        if hasattr(tweet, 'retweeted_status'):
                            continue
                        
                        sentiment = self.analyze_sentiment(tweet.full_text)
                        
                        tweet_data = {
                            'platform': 'Twitter',
                            'username': tweet.user.screen_name,
                            'text': tweet.full_text,
                            'timestamp': tweet.created_at.isoformat(),
                            'likes': tweet.favorite_count,
                            'retweets': tweet.retweet_count,
                            'followers': tweet.user.followers_count,
                            'sentiment': sentiment,
                            'query': query
                        }
                        
                        all_tweets.append(tweet_data)
                        
                except tweepy.RateLimitError:
                    logging.warning(f"Twitter rate limit reached for query '{query}'")
                    break
                except Exception as e:
                    logging.error(f"Error fetching tweets for query '{query}': {e}")
                    continue
            
            # Remove duplicates based on tweet text
            unique_tweets = []
            seen_texts = set()
            
            for tweet in all_tweets:
                text_hash = hash(tweet['text'][:100])  # Use first 100 chars as hash
                if text_hash not in seen_texts:
                    seen_texts.add(text_hash)
                    unique_tweets.append(tweet)
            
            logging.info(f"Collected {len(unique_tweets)} unique tweets")
            return unique_tweets
            
        except Exception as e:
            logging.error(f"Error in Twitter sentiment analysis: {e}")
            return []

    def get_reddit_sentiment(self) -> List[Dict]:
        """Get Reddit posts about Take-Two Interactive"""
        try:
            subreddits = ['investing', 'stocks', 'wallstreetbets', 'gaming', 'GTA6']
            all_posts = []
            
            for subreddit in subreddits:
                try:
                    url = f"https://www.reddit.com/r/{subreddit}/search.json"
                    params = {
                        'q': 'Take-Two Interactive OR TTWO OR Take2Games',
                        'restrict_sr': 'on',
                        'sort': 'new',
                        't': 'day',
                        'limit': 15  # Reduced from 25 to avoid rate limits
                    }
                    
                    response = self._make_request(url, params=params)
                    
                    if response:
                        data = response.json()
                        
                        for post in data.get('data', {}).get('children', []):
                            post_data = post['data']
                            
                            sentiment = self.analyze_sentiment(post_data.get('title', '') + ' ' + post_data.get('selftext', ''))
                            
                            reddit_post = {
                                'platform': 'Reddit',
                                'subreddit': subreddit,
                                'username': post_data.get('author', 'Unknown'),
                                'title': post_data.get('title', ''),
                                'text': post_data.get('selftext', ''),
                                'timestamp': datetime.fromtimestamp(post_data.get('created_utc', 0)).isoformat(),
                                'upvotes': post_data.get('ups', 0),
                                'downvotes': post_data.get('downs', 0),
                                'comments': post_data.get('num_comments', 0),
                                'sentiment': sentiment
                            }
                            
                            all_posts.append(reddit_post)
                            
                except Exception as e:
                    logging.error(f"Error fetching Reddit posts from r/{subreddit}: {e}")
                    continue
            
            logging.info(f"Collected {len(all_posts)} Reddit posts")
            return all_posts
            
        except Exception as e:
            logging.error(f"Error in Reddit sentiment analysis: {e}")
            return []

    def get_youtube_sentiment(self) -> List[Dict]:
        """Get YouTube videos about Take-Two Interactive"""
        try:
            # This would require YouTube Data API v3
            # For now, we'll return a placeholder
            logging.info("YouTube monitoring requires YouTube Data API v3 setup")
            return []
            
        except Exception as e:
            logging.error(f"Error in YouTube sentiment analysis: {e}")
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

    def calculate_social_sentiment_score(self, social_posts: List[Dict]) -> Dict:
        """Calculate overall social sentiment score"""
        if not social_posts:
            return {
                'overall_sentiment': 0,
                'positive_posts': 0,
                'negative_posts': 0,
                'neutral_posts': 0,
                'total_posts': 0,
                'engagement_score': 0
            }
        
        total_sentiment = 0
        positive_count = 0
        negative_count = 0
        neutral_count = 0
        total_engagement = 0
        
        for post in social_posts:
            sentiment_score = post.get('sentiment', {}).get('combined_score', 0)
            total_sentiment += sentiment_score
            
            if sentiment_score > 0.1:
                positive_count += 1
            elif sentiment_score < -0.1:
                negative_count += 1
            else:
                neutral_count += 1
            
            # Calculate engagement (likes, retweets, comments, etc.)
            engagement = 0
            if post.get('platform') == 'Twitter':
                engagement = post.get('likes', 0) + post.get('retweets', 0) * 2
            elif post.get('platform') == 'Reddit':
                engagement = post.get('upvotes', 0) + post.get('comments', 0) * 2
            
            total_engagement += engagement
        
        total_posts = len(social_posts)
        overall_sentiment = total_sentiment / total_posts if total_posts > 0 else 0
        avg_engagement = total_engagement / total_posts if total_posts > 0 else 0
        
        return {
            'overall_sentiment': overall_sentiment,
            'positive_posts': positive_count,
            'negative_posts': negative_count,
            'neutral_posts': neutral_count,
            'total_posts': total_posts,
            'engagement_score': avg_engagement,
            'sentiment_distribution': {
                'positive': positive_count / total_posts if total_posts > 0 else 0,
                'negative': negative_count / total_posts if total_posts > 0 else 0,
                'neutral': neutral_count / total_posts if total_posts > 0 else 0
            }
        }

    def run_social_monitoring(self) -> Dict:
        """Run complete social media monitoring cycle"""
        try:
            logging.info("Starting social media monitoring cycle...")
            
            # Collect data from different platforms
            twitter_posts = self.get_twitter_sentiment()
            reddit_posts = self.get_reddit_sentiment()
            youtube_posts = self.get_youtube_sentiment()
            
            # Combine all social posts
            all_social_posts = twitter_posts + reddit_posts + youtube_posts
            
            # Calculate overall sentiment
            sentiment_summary = self.calculate_social_sentiment_score(all_social_posts)
            
            # Create monitoring data
            monitoring_data = {
                'timestamp': datetime.now().isoformat(),
                'platforms': {
                    'twitter': len(twitter_posts),
                    'reddit': len(reddit_posts),
                    'youtube': len(youtube_posts)
                },
                'posts': all_social_posts,
                'sentiment_summary': sentiment_summary
            }
            
            # Store in memory
            self.social_data.append(monitoring_data)
            
            # Keep only last 50 monitoring cycles
            if len(self.social_data) > 50:
                self.social_data = self.social_data[-50:]
            
            logging.info(f"Social monitoring completed: {len(all_social_posts)} posts analyzed")
            return monitoring_data
            
        except Exception as e:
            logging.error(f"Error in social monitoring cycle: {e}")
            return {}

    def get_social_trends(self) -> Dict:
        """Analyze social media trends over time"""
        if len(self.social_data) < 2:
            return {}
        
        try:
            # Get recent sentiment trends
            recent_data = self.social_data[-10:]  # Last 10 monitoring cycles
            
            sentiment_trends = []
            engagement_trends = []
            post_volume_trends = []
            
            for data in recent_data:
                sentiment_summary = data.get('sentiment_summary', {})
                sentiment_trends.append(sentiment_summary.get('overall_sentiment', 0))
                engagement_trends.append(sentiment_summary.get('engagement_score', 0))
                post_volume_trends.append(sentiment_summary.get('total_posts', 0))
            
            # Calculate trends
            if len(sentiment_trends) >= 2:
                sentiment_change = sentiment_trends[-1] - sentiment_trends[0]
                engagement_change = engagement_trends[-1] - engagement_trends[0]
                volume_change = post_volume_trends[-1] - post_volume_trends[0]
            else:
                sentiment_change = engagement_change = volume_change = 0
            
            return {
                'sentiment_trend': sentiment_change,
                'engagement_trend': engagement_change,
                'volume_trend': volume_change,
                'current_sentiment': sentiment_trends[-1] if sentiment_trends else 0,
                'current_engagement': engagement_trends[-1] if engagement_trends else 0,
                'current_volume': post_volume_trends[-1] if post_volume_trends else 0
            }
            
        except Exception as e:
            logging.error(f"Error calculating social trends: {e}")
            return {}

if __name__ == "__main__":
    # Test the social media monitor
    monitor = SocialMediaMonitor()
    result = monitor.run_social_monitoring()
    print(json.dumps(result, indent=2, default=str)) 