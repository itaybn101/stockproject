import dash
from dash import dcc, html, Input, Output, callback
import dash_bootstrap_components as dbc
import plotly.graph_objs as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import json
import os
from datetime import datetime, timedelta
import numpy as np
from monitor import TakeTwoMonitor

# Initialize the Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "Take-Two Interactive Monitor"

# Initialize monitor
monitor = TakeTwoMonitor()

def load_monitoring_data():
    """Load monitoring data from JSON file"""
    try:
        if os.path.exists('monitoring_data.json'):
            with open('monitoring_data.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                # Clean up NaN values in stock data
                if 'stock_data' in data:
                    for stock_item in data['stock_data']:
                        # Replace NaN values with 0
                        if 'price_volatility' in stock_item and (stock_item['price_volatility'] is None or str(stock_item['price_volatility']) == 'NaN'):
                            stock_item['price_volatility'] = 0
                        if 'volume_trend' in stock_item and (stock_item['volume_trend'] is None or str(stock_item['volume_trend']) == 'NaN'):
                            stock_item['volume_trend'] = 0
                
                print(f"Successfully loaded data: {len(data.get('stock_data', []))} stock records")
                return data
    except Exception as e:
        print(f"Error loading data: {e}")
        import traceback
        traceback.print_exc()
    return {'stock_data': [], 'news_data': [], 'social_sentiment': []}

def create_stock_chart(stock_data):
    """Create stock price chart with technical indicators"""
    if not stock_data:
        return go.Figure().add_annotation(
            text="No data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
    
    df = pd.DataFrame(stock_data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Convert pandas datetime to Python datetime to avoid deprecation warning
    timestamps = [ts.to_pydatetime() for ts in df['timestamp']]
    
    # Create subplots
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        subplot_titles=('Stock Price', 'Volume', 'Technical Indicators'),
        row_heights=[0.5, 0.25, 0.25]
    )
    
    # Stock price
    fig.add_trace(
        go.Scatter(
            x=timestamps,
            y=df['price'],
            mode='lines+markers',
            name='Price',
            line=dict(color='#1f77b4', width=2)
        ),
        row=1, col=1
    )
    
    # Add SMA line
    if 'technical_indicators' in df.columns:
        sma_values = [d.get('sma_20', 0) for d in df['technical_indicators']]
        fig.add_trace(
            go.Scatter(
                x=timestamps,
                y=sma_values,
                mode='lines',
                name='SMA 20',
                line=dict(color='orange', width=1, dash='dash')
            ),
            row=1, col=1
        )
    
    # Volume
    fig.add_trace(
        go.Bar(
            x=timestamps,
            y=df['volume'],
            name='Volume',
            marker_color='lightblue'
        ),
        row=2, col=1
    )
    
    # RSI
    if 'technical_indicators' in df.columns:
        rsi_values = [d.get('rsi', 50) for d in df['technical_indicators']]
        fig.add_trace(
            go.Scatter(
                x=timestamps,
                y=rsi_values,
                mode='lines',
                name='RSI',
                line=dict(color='purple', width=2)
            ),
            row=3, col=1
        )
        
        # Add RSI overbought/oversold lines
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=3, col=1)
    
    fig.update_layout(
        height=600,
        showlegend=True,
        title_text="Take-Two Interactive Stock Analysis"
    )
    
    return fig

def create_sentiment_chart(news_data):
    """Create sentiment analysis chart"""
    if not news_data:
        return go.Figure().add_annotation(
            text="No news data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
    
    df = pd.DataFrame(news_data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Convert pandas datetime to Python datetime to avoid deprecation warning
    timestamps = [ts.to_pydatetime() for ts in df['timestamp']]
    
    # Extract sentiment scores
    sentiment_scores = []
    for item in news_data:
        if 'sentiment' in item and 'combined_score' in item['sentiment']:
            sentiment_scores.append(item['sentiment']['combined_score'])
        else:
            sentiment_scores.append(0)
    
    df['sentiment_score'] = sentiment_scores
    
    # Add color coding based on sentiment
    colors = []
    for score in sentiment_scores:
        if score > 0.1:
            colors.append('green')
        elif score < -0.1:
            colors.append('red')
        else:
            colors.append('gray')
    
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=timestamps,
            y=df['sentiment_score'],
            mode='lines+markers',
            name='News Sentiment',
            line=dict(color='blue', width=2),
            marker=dict(color=colors, size=8)
        )
    )
    
    # Add sentiment zones
    fig.add_hline(y=0.3, line_dash="dash", line_color="green", annotation_text="Positive")
    fig.add_hline(y=-0.3, line_dash="dash", line_color="red", annotation_text="Negative")
    fig.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="Neutral")
    
    fig.update_layout(
        title_text="News Sentiment Analysis",
        xaxis_title="Time",
        yaxis_title="Sentiment Score (-1 to +1)",
        height=400,
        yaxis=dict(range=[-1, 1])
    )
    return fig

def create_social_sentiment_chart(social_data):
    if not social_data:
        return go.Figure().add_annotation(
            text="No social sentiment data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
    df = pd.DataFrame(social_data)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Convert pandas datetime to Python datetime to avoid deprecation warning
    timestamps = [ts.to_pydatetime() for ts in df['timestamp']]
    
    scores = [d.get('sentiment_summary', {}).get('overall_sentiment', 0) for d in social_data]
    df['overall_sentiment'] = scores
    
    # Add color coding based on sentiment
    colors = []
    for score in scores:
        if score > 0.1:
            colors.append('green')
        elif score < -0.1:
            colors.append('red')
        else:
            colors.append('gray')
    
    # Calculate trend direction
    if len(scores) >= 2:
        recent_avg = sum(scores[-3:]) / min(3, len(scores))  # Last 3 points average
        overall_avg = sum(scores) / len(scores)
        trend_direction = "🟢 Positive" if recent_avg > 0.1 else "🔴 Negative" if recent_avg < -0.1 else "⚪ Neutral"
        trend_strength = "Strong" if abs(recent_avg) > 0.3 else "Moderate" if abs(recent_avg) > 0.1 else "Weak"
    else:
        trend_direction = "⚪ Insufficient Data"
        trend_strength = ""
    
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=timestamps,
            y=df['overall_sentiment'],
            mode='lines+markers',
            name='Social Sentiment',
            line=dict(color='blue', width=3),
            marker=dict(color=colors, size=10)
        )
    )
    
    # Add sentiment zones
    fig.add_hline(y=0.3, line_dash="dash", line_color="green", annotation_text="Positive Zone")
    fig.add_hline(y=-0.3, line_dash="dash", line_color="red", annotation_text="Negative Zone")
    fig.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="Neutral")
    
    # Add trend summary as annotation
    fig.add_annotation(
        text=f"Trend: {trend_direction} {trend_strength}",
        xref="paper", yref="paper",
        x=0.02, y=0.98,
        showarrow=False,
        bgcolor="rgba(255,255,255,0.8)",
        bordercolor="black",
        borderwidth=1,
        font=dict(size=14, color="black")
    )
    
    fig.update_layout(
        title_text="Social Media Sentiment Trend",
        xaxis_title="Time",
        yaxis_title="Overall Sentiment (-1 to +1)",
        height=400,
        yaxis=dict(range=[-1, 1]),
        showlegend=True
    )
    return fig

def create_alert_status():
    """Create alert status indicator"""
    try:
        alert_data = monitor.check_exponential_growth_indicators()
        
        if alert_data['alert']:
            alert_level = alert_data.get('alert_level', 'MEDIUM')
            severity_score = alert_data.get('severity_score', 0)
            
            # Choose color based on alert level
            if alert_level == 'HIGH':
                color = "danger"
                icon = "🚨"
            elif alert_level == 'MEDIUM':
                color = "warning"
                icon = "⚠️"
            else:
                color = "info"
                icon = "ℹ️"
            
            return dbc.Alert(
                [
                    html.H4(f"{icon} MARKET ALERT - {alert_level}", className="alert-heading"),
                    html.P(f"Severity Score: {severity_score}"),
                    html.P(alert_data['reason']),
                    html.Hr(),
                    html.P(f"Current Price: ${monitor.stock_data[-1]['price']:.2f}" if monitor.stock_data else "No price data"),
                ],
                color=color,
                dismissable=True,
            )
        else:
            return dbc.Alert(
                [
                    html.H4("✅ No Alerts", className="alert-heading"),
                    html.P("No significant market movements detected at this time."),
                ],
                color="success",
                dismissable=True,
            )
    except Exception as e:
        return dbc.Alert(
            [
                html.H4("⚠️ Error", className="alert-heading"),
                html.P(f"Error checking alerts: {e}"),
            ],
            color="warning",
            dismissable=True,
        )

# App layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H1("Take-Two Interactive Monitor", className="text-center mb-4"),
            html.Hr()
        ])
    ]),
    
    # Alert Status
    dbc.Row([
        dbc.Col([
            html.Div(id='alert-status')
        ])
    ], className="mb-4"),
    
    # Key Metrics
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Current Price", className="card-title"),
                    html.H2(id="current-price", className="text-primary")
                ])
            ])
        ], width=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Price Change", className="card-title"),
                    html.H2(id="price-change")
                ])
            ])
        ], width=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Volume", className="card-title"),
                    html.H2(id="volume", className="text-info")
                ])
            ])
        ], width=3),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("RSI", className="card-title"),
                    html.H2(id="rsi", className="text-warning")
                ])
            ])
        ], width=3),
    ], className="mb-4"),
    
    # Charts
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Stock Analysis", className="card-title"),
                    dcc.Graph(id='stock-chart')
                ])
            ])
        ], width=8),
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("News Sentiment", className="card-title"),
                    dcc.Graph(id='sentiment-chart')
                ])
            ])
        ], width=4),
    ], className="mb-4"),
    
    # News Feed
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Latest News", className="card-title"),
                    html.Div(id="news-feed")
                ])
            ])
        ])
    ]),
    
    # Social Sentiment Chart
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Social Sentiment", className="card-title"),
                    dcc.Graph(id='social-sentiment-chart')
                ])
            ])
        ], width=12),
    ], className="mb-4"),
    
    # Hidden div for storing data
    dcc.Store(id='monitoring-data'),
    
    # Interval component for updates
    dcc.Interval(
        id='interval-component',
        interval=30*1000,  # 30 seconds
        n_intervals=0
    )
], fluid=True)

# Callbacks
@app.callback(
    Output('monitoring-data', 'data'),
    Input('interval-component', 'n_intervals')
)
def update_data(n):
    """Update monitoring data"""
    return load_monitoring_data()

@app.callback(
    [Output('current-price', 'children'),
     Output('price-change', 'children'),
     Output('price-change', 'style'),
     Output('volume', 'children'),
     Output('rsi', 'children')],
    [Input('monitoring-data', 'data')]
)
def update_metrics(data):
    """Update key metrics"""
    try:
        if not data or not data.get('stock_data') or len(data['stock_data']) == 0:
            return "$0.00", "0.00%", {'color': 'gray'}, "0", "50.0"
        
        latest = data['stock_data'][-1]
        
        # Handle enhanced data structure
        price = latest.get('price', 0)
        change = latest.get('change', 0)
        volume = latest.get('volume', 0)
        
        # Handle technical indicators safely
        technical_indicators = latest.get('technical_indicators', {})
        rsi = technical_indicators.get('rsi', 50)
        
        # Format the values
        price_str = f"${price:.2f}" if price else "$0.00"
        change_str = f"{change:.2f}%" if change is not None else "0.00%"
        volume_str = f"{volume:,}" if volume else "0"
        rsi_str = f"{rsi:.1f}" if rsi is not None else "50.0"
        
        # Set color based on price change
        if change is not None:
            if change > 0:
                change_style = {'color': 'green'}
            elif change < 0:
                change_style = {'color': 'red'}
            else:
                change_style = {'color': 'gray'}
        else:
            change_style = {'color': 'gray'}
        
        return price_str, change_str, change_style, volume_str, rsi_str
        
    except Exception as e:
        print(f"Error in update_metrics: {e}")
        return "$0.00", "0.00%", {'color': 'gray'}, "0", "50.0"

@app.callback(
    Output('stock-chart', 'figure'),
    [Input('monitoring-data', 'data')]
)
def update_stock_chart(data):
    """Update stock chart"""
    try:
        stock_data = data.get('stock_data', []) if data else []
        return create_stock_chart(stock_data)
    except Exception as e:
        print(f"Error in update_stock_chart: {e}")
        return create_stock_chart([])

@app.callback(
    Output('sentiment-chart', 'figure'),
    [Input('monitoring-data', 'data')]
)
def update_sentiment_chart(data):
    """Update sentiment chart"""
    try:
        news_data = data.get('news_data', []) if data else []
        return create_sentiment_chart(news_data)
    except Exception as e:
        print(f"Error in update_sentiment_chart: {e}")
        return create_sentiment_chart([])

@app.callback(
    Output('social-sentiment-chart', 'figure'),
    [Input('monitoring-data', 'data')]
)
def update_social_sentiment_chart(data):
    """Update social sentiment chart"""
    try:
        social_data = data.get('social_sentiment', []) if data else []
        return create_social_sentiment_chart(social_data)
    except Exception as e:
        print(f"Error in update_social_sentiment_chart: {e}")
        return create_social_sentiment_chart([])

@app.callback(
    Output('alert-status', 'children'),
    [Input('interval-component', 'n_intervals')]
)
def update_alert_status(n):
    """Update alert status"""
    return create_alert_status()

@app.callback(
    Output('news-feed', 'children'),
    [Input('monitoring-data', 'data')]
)
def update_news_feed(data):
    """Update news feed"""
    try:
        news_data = data.get('news_data', []) if data else []
        
        if not news_data:
            return html.P("No news available")
        
        # Show last 5 news items
        recent_news = news_data[-5:]
        
        news_items = []
        for item in reversed(recent_news):
            # Handle both old and new sentiment structures
            sentiment = item.get('sentiment', {})
            if isinstance(sentiment, dict):
                sentiment_score = sentiment.get('combined_score', 0)
            else:
                sentiment_score = 0
                
            # Determine sentiment color and label
            if sentiment_score > 0.1:
                sentiment_color = 'green'
                sentiment_label = 'Positive'
            elif sentiment_score < -0.1:
                sentiment_color = 'red'
                sentiment_label = 'Negative'
            else:
                sentiment_color = 'gray'
                sentiment_label = 'Neutral'
            
            news_items.append(
                dbc.Card([
                    dbc.CardBody([
                        html.H6(item.get('title', 'No title'), className="card-title"),
                        html.P(f"Source: {item.get('source', 'Unknown')}", className="card-text"),
                        html.P([
                            html.Span("Sentiment: ", style={'font-weight': 'bold'}),
                            html.Span(f"{sentiment_label} ({sentiment_score:.3f})", 
                                     style={'color': sentiment_color, 'font-weight': 'bold'})
                        ]),
                        html.Small(item.get('timestamp', ''), className="text-muted")
                    ])
                ], className="mb-2")
            )
        
        return news_items
        
    except Exception as e:
        print(f"Error in update_news_feed: {e}")
        return html.P("Error loading news feed")

if __name__ == '__main__':
    print("Starting Take-Two Interactive Dashboard...")
    print("Dashboard will be available at: http://localhost:8050")
    print("Loading initial data...")
    initial_data = load_monitoring_data()
    print(f"Loaded data: {len(initial_data.get('stock_data', []))} stock records, {len(initial_data.get('news_data', []))} news items, {len(initial_data.get('social_sentiment', []))} social posts")
    app.run_server(debug=True, host='localhost', port=8050) 