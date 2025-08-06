#!/usr/bin/env python3
import requests
import logging
import time
import random
from datetime import datetime, timedelta
from typing import Dict, Optional, List
import pandas as pd
from config import Config

class EnhancedStockFetcher:
    def __init__(self):
        self.config = Config()
        self.last_request_time = 0
        self.min_request_interval = 2  # seconds between requests
        
        # API endpoints
        self.apis = {
            'finnhub': {
                'base_url': 'https://finnhub.io/api/v1',
                'key': self.config.FINNHUB_API_KEY,
                'enabled': bool(self.config.FINNHUB_API_KEY)
            },
            'alpha_vantage': {
                'base_url': 'https://www.alphavantage.co/query',
                'key': self.config.ALPHA_VANTAGE_API_KEY,
                'enabled': bool(self.config.ALPHA_VANTAGE_API_KEY)
            },
            'polygon': {
                'base_url': 'https://api.polygon.io/v2',
                'key': self.config.POLYGON_API_KEY,
                'enabled': bool(self.config.POLYGON_API_KEY)
            },
            'iex': {
                'base_url': 'https://cloud.iexapis.com/stable',
                'key': self.config.IEX_API_KEY,
                'enabled': bool(self.config.IEX_API_KEY)
            }
        }
        
        logging.info("Enhanced Stock Fetcher initialized")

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
                'User-Agent': 'Take-Two-Monitor/1.0',
                'Accept': 'application/json'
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

    def get_finnhub_data(self, symbol: str) -> Optional[Dict]:
        """Get stock data from Finnhub"""
        if not self.apis['finnhub']['enabled']:
            return None
            
        try:
            # Get quote
            quote_url = f"{self.apis['finnhub']['base_url']}/quote"
            quote_params = {
                'symbol': symbol,
                'token': self.apis['finnhub']['key']
            }
            
            response = self._make_request(quote_url, params=quote_params)
            if not response:
                return None
                
            quote_data = response.json()
            
            # Get company profile
            profile_url = f"{self.apis['finnhub']['base_url']}/stock/profile2"
            profile_params = {
                'symbol': symbol,
                'token': self.apis['finnhub']['key']
            }
            
            profile_response = self._make_request(profile_url, params=profile_params)
            profile_data = profile_response.json() if profile_response else {}
            
            return {
                'source': 'finnhub',
                'price': quote_data.get('c', 0),
                'change': quote_data.get('dp', 0),
                'volume': quote_data.get('v', 0),
                'high': quote_data.get('h', 0),
                'low': quote_data.get('l', 0),
                'open': quote_data.get('o', 0),
                'market_cap': profile_data.get('marketCapitalization', 0),
                'company_name': profile_data.get('name', ''),
                'industry': profile_data.get('finnhubIndustry', ''),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logging.error(f"Error fetching Finnhub data: {e}")
            return None

    def get_alpha_vantage_data(self, symbol: str) -> Optional[Dict]:
        """Get stock data from Alpha Vantage"""
        if not self.apis['alpha_vantage']['enabled']:
            return None
            
        try:
            # Get quote
            quote_params = {
                'function': 'GLOBAL_QUOTE',
                'symbol': symbol,
                'apikey': self.apis['alpha_vantage']['key']
            }
            
            response = self._make_request(self.apis['alpha_vantage']['base_url'], params=quote_params)
            if not response:
                return None
                
            data = response.json()
            quote_data = data.get('Global Quote', {})
            
            if not quote_data:
                return None
            
            return {
                'source': 'alpha_vantage',
                'price': float(quote_data.get('05. price', 0)),
                'change': float(quote_data.get('09. change', 0)),
                'change_percent': float(quote_data.get('10. change percent', '0%').replace('%', '')),
                'volume': int(quote_data.get('06. volume', 0)),
                'high': float(quote_data.get('03. high', 0)),
                'low': float(quote_data.get('04. low', 0)),
                'open': float(quote_data.get('02. open', 0)),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logging.error(f"Error fetching Alpha Vantage data: {e}")
            return None

    def get_polygon_data(self, symbol: str) -> Optional[Dict]:
        """Get stock data from Polygon"""
        if not self.apis['polygon']['enabled']:
            return None
            
        try:
            # Get previous day close
            yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            url = f"{self.apis['polygon']['base_url']}/aggs/ticker/{symbol}/prev"
            params = {
                'adjusted': 'true',
                'apiKey': self.apis['polygon']['key']
            }
            
            response = self._make_request(url, params=params)
            if not response:
                return None
                
            data = response.json()
            results = data.get('results', [])
            
            if not results:
                return None
                
            result = results[0]
            
            return {
                'source': 'polygon',
                'price': result.get('c', 0),  # Close price
                'volume': result.get('v', 0),
                'high': result.get('h', 0),
                'low': result.get('l', 0),
                'open': result.get('o', 0),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logging.error(f"Error fetching Polygon data: {e}")
            return None

    def get_iex_data(self, symbol: str) -> Optional[Dict]:
        """Get stock data from IEX Cloud"""
        if not self.apis['iex']['enabled']:
            return None
            
        try:
            # Get quote
            url = f"{self.apis['iex']['base_url']}/stock/{symbol}/quote"
            params = {
                'token': self.apis['iex']['key']
            }
            
            response = self._make_request(url, params=params)
            if not response:
                return None
                
            data = response.json()
            
            return {
                'source': 'iex',
                'price': data.get('latestPrice', 0),
                'change': data.get('change', 0),
                'change_percent': data.get('changePercent', 0) * 100,
                'volume': data.get('latestVolume', 0),
                'high': data.get('high', 0),
                'low': data.get('low', 0),
                'open': data.get('open', 0),
                'market_cap': data.get('marketCap', 0),
                'pe_ratio': data.get('peRatio', 0),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logging.error(f"Error fetching IEX data: {e}")
            return None

    def get_enhanced_stock_data(self, symbol: str) -> Dict:
        """Get stock data from multiple sources and combine them"""
        all_data = []
        
        # Try all available APIs
        apis_to_try = [
            ('finnhub', self.get_finnhub_data),
            ('alpha_vantage', self.get_alpha_vantage_data),
            ('polygon', self.get_polygon_data),
            ('iex', self.get_iex_data)
        ]
        
        for api_name, api_func in apis_to_try:
            try:
                data = api_func(symbol)
                if data:
                    all_data.append(data)
                    logging.info(f"Successfully fetched data from {api_name}")
            except Exception as e:
                logging.warning(f"Failed to fetch data from {api_name}: {e}")
        
        if not all_data:
            logging.error("No data fetched from any API")
            return {}
        
        # Combine data from all sources
        combined_data = self._combine_data_sources(all_data)
        
        # Validate price accuracy
        combined_data = self._validate_price_accuracy(combined_data, all_data)
        
        logging.info(f"Combined data from {len(all_data)} sources")
        return combined_data

    def _validate_price_accuracy(self, combined_data: Dict, all_data: List[Dict]) -> Dict:
        """Validate and correct price accuracy"""
        try:
            # Get the primary source price
            primary_price = combined_data.get('price', 0)
            primary_source = combined_data.get('primary_source', 'unknown')
            
            # Check if we have multiple sources with prices
            prices = [d.get('price', 0) for d in all_data if d.get('price', 0) > 0]
            
            if len(prices) > 1:
                # Find the most recent/reliable price
                # Finnhub is usually the most accurate for real-time data
                finnhub_data = next((d for d in all_data if d.get('source') == 'finnhub'), None)
                if finnhub_data and finnhub_data.get('price', 0) > 0:
                    combined_data['price'] = finnhub_data['price']
                    combined_data['primary_source'] = 'finnhub'
                    logging.info(f"Using Finnhub price: ${finnhub_data['price']:.2f}")
                else:
                    # Use the highest price as it's likely the most current
                    max_price = max(prices)
                    if max_price > primary_price * 1.01:  # If max price is >1% higher
                        combined_data['price'] = max_price
                        logging.info(f"Updated price to highest available: ${max_price:.2f}")
            
            return combined_data
            
        except Exception as e:
            logging.error(f"Error validating price accuracy: {e}")
            return combined_data

    def _combine_data_sources(self, data_sources: List[Dict]) -> Dict:
        """Combine data from multiple sources, prioritizing the most reliable"""
        if not data_sources:
            return {}
        
        # Prioritize sources: finnhub > alpha_vantage > polygon > iex
        source_priority = ['finnhub', 'alpha_vantage', 'polygon', 'iex']
        
        # Find the highest priority source
        best_source = None
        for priority_source in source_priority:
            for data in data_sources:
                if data.get('source') == priority_source:
                    best_source = data
                    break
            if best_source:
                break
        
        # If no priority source found, use the first available
        if not best_source:
            best_source = data_sources[0]
        
        # Use the best source as base - ALWAYS use the best source price
        base_data = best_source.copy()
        
        # Use the best source price directly (no averaging to avoid discrepancies)
        base_data['price'] = best_source.get('price', 0)
        
        # Use the highest volume
        volumes = [d.get('volume', 0) for d in data_sources if d.get('volume', 0) > 0]
        if volumes:
            base_data['volume'] = max(volumes)
        
        # Use the highest market cap
        market_caps = [d.get('market_cap', 0) for d in data_sources if d.get('market_cap', 0) > 0]
        if market_caps:
            base_data['market_cap'] = max(market_caps)
        
        # Add source information
        base_data['sources_used'] = [d.get('source', 'unknown') for d in data_sources]
        base_data['data_quality'] = len(data_sources)
        base_data['primary_source'] = best_source.get('source', 'unknown')
        
        return base_data

if __name__ == "__main__":
    # Test the enhanced stock fetcher
    fetcher = EnhancedStockFetcher()
    data = fetcher.get_enhanced_stock_data('TTWO')
    print(f"Enhanced stock data: {data}") 