# frontend/app.py
import streamlit as st
import asyncio
import os
from api.client import APIClient
from utils.env import get_api_base_url

# Page configuration
st.set_page_config(
    page_title="GoToBots Strategy Builder",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
.main-header {
    font-size: 2.5rem;
    font-weight: bold;
    color: #1f77b4;
    text-align: center;
    margin-bottom: 2rem;
}
.metric-container {
    background-color: #f0f2f6;
    padding: 1rem;
    border-radius: 0.5rem;
    margin: 0.5rem 0;
}
.alert-error {
    background-color: #ffebee;
    color: #c62828;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 4px solid #c62828;
}
.alert-success {
    background-color: #e8f5e8;
    color: #2e7d32;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 4px solid #2e7d32;
}
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_openapi_spec():
    """Load OpenAPI specification from backend"""
    try:
        client = APIClient()
        return asyncio.run(client.load_openapi())
    except Exception as e:
        return {"error": str(e)}

def main():
    # Header
    st.markdown('<h1 class="main-header">🤖 GoToBots Strategy Builder</h1>', unsafe_allow_html=True)
    
    # Check API connection
    api_base_url = get_api_base_url()
    if not api_base_url:
        st.markdown("""
        <div class="alert-error">
        ⚠️ <strong>Configuration Error:</strong> API_BASE_URL not set in .env file.<br>
        Please create a .env file with: <code>API_BASE_URL=http://localhost:8000</code>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # Load OpenAPI spec
    openapi_spec = load_openapi_spec()
    if "error" in openapi_spec:
        st.markdown(f"""
        <div class="alert-error">
        ❌ <strong>Backend Connection Failed:</strong> {openapi_spec['error']}<br>
        Make sure the backend is running at: <code>{api_base_url}</code>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    st.sidebar.markdown("---")
    
    page = st.sidebar.radio(
        "Choose a page:",
        ["🎯 Strategy Builder", "📊 Backtests", "📈 Data Gateway"],
        index=0
    )
    
    # Display route information in sidebar
    if openapi_spec and "paths" in openapi_spec:
        st.sidebar.markdown("### 🔗 Available Routes")
        route_count = len(openapi_spec["paths"])
        st.sidebar.info(f"Found {route_count} API endpoints")
        
        # Show route summary
        routes_by_tag = {}
        for path, methods in openapi_spec["paths"].items():
            for method, details in methods.items():
                tags = details.get("tags", ["Other"])
                tag = tags[0] if tags else "Other"
                if tag not in routes_by_tag:
                    routes_by_tag[tag] = 0
                routes_by_tag[tag] += 1
        
        for tag, count in routes_by_tag.items():
            st.sidebar.write(f"• {tag}: {count} endpoints")
    
    # Main content area
    if page == "🎯 Strategy Builder":
        show_strategy_page(openapi_spec)
    elif page == "📊 Backtests":
        show_backtests_page(openapi_spec)
    elif page == "📈 Data Gateway":
        show_data_page(openapi_spec)

def show_strategy_page(openapi_spec):
    """Display strategy builder page"""
    st.header("🎯 Strategy Builder")
    st.markdown("Create trading strategies using natural language queries.")
    
    # Strategy building form
    with st.form("strategy_form"):
        st.subheader("📝 Strategy Request")
        
        # Main query input
        query = st.text_area(
            "Describe your trading strategy:",
            placeholder="e.g., Create a scalping strategy that makes 10% monthly returns using BTCUSDT",
            height=100,
            help="Describe what you want your trading bot to do"
        )
        
        # Configuration options
        col1, col2 = st.columns(2)
        
        with col1:
            capital_usd = st.number_input(
                "Starting Capital (USD)",
                min_value=1000,
                value=10000,
                step=1000,
                help="Amount of capital to allocate to this strategy"
            )
            
            risk_tolerance = st.selectbox(
                "Risk Tolerance",
                ["low", "medium", "high"],
                index=1,
                help="How much risk are you comfortable with?"
            )
        
        with col2:
            max_leverage = st.slider(
                "Maximum Leverage",
                min_value=1.0,
                max_value=10.0,
                value=2.0,
                step=0.5,
                help="Maximum leverage to use"
            )
            
            max_drawdown_pct = st.slider(
                "Max Drawdown (%)",
                min_value=5.0,
                max_value=30.0,
                value=12.0,
                step=1.0,
                help="Maximum acceptable drawdown percentage"
            )
        
        # Exchange selection
        allowed_exchanges = st.multiselect(
            "Allowed Exchanges",
            ["binance", "bybit", "okx"],
            default=["binance"],
            help="Which exchanges to use for trading"
        )
        
        submitted = st.form_submit_button("🚀 Build Strategy", type="primary")
        
        if submitted and query:
            with st.spinner("Building strategy... This may take a moment."):
                try:
                    client = APIClient()
                    request_data = {
                        "query": query,
                        "capital_usd": capital_usd,
                        "risk_tolerance": risk_tolerance,
                        "max_leverage": max_leverage,
                        "max_drawdown_pct": max_drawdown_pct,
                        "allowed_exchanges": allowed_exchanges
                    }
                    
                    response = asyncio.run(client.post("/api/v1/strategy/build", request_data))
                    
                    if response:
                        st.markdown('<div class="alert-success">✅ Strategy built successfully!</div>', unsafe_allow_html=True)
                        
                        # Display human report
                        st.subheader("📋 Strategy Report")
                        st.markdown(response.get("human_report", "No report available"))
                        
                        # Display key metrics in columns
                        if "strategy_spec" in response:
                            strategy = response["strategy_spec"]
                            results = strategy.get("results", {}).get("summary", {})
                            
                            col1, col2, col3, col4 = st.columns(4)
                            
                            with col1:
                                st.metric(
                                    "Expected Return",
                                    f"{results.get('net_return_pct', 0):.1f}%"
                                )
                            
                            with col2:
                                st.metric(
                                    "Max Drawdown",
                                    f"{results.get('max_drawdown_pct', 0):.1f}%"
                                )
                            
                            with col3:
                                st.metric(
                                    "Sharpe Ratio",
                                    f"{results.get('sharpe', 0):.2f}"
                                )
                            
                            with col4:
                                st.metric(
                                    "Win Rate",
                                    f"{results.get('win_rate', 0):.1%}"
                                )
                            
                            # Store strategy ID in session
                            st.session_state['last_strategy_id'] = strategy.get('id')
                            
                            # Show raw strategy spec in expander
                            with st.expander("🔧 Technical Details"):
                                st.json(strategy)
                    
                except Exception as e:
                    st.markdown(f'<div class="alert-error">❌ Error: {str(e)}</div>', unsafe_allow_html=True)

def show_backtests_page(openapi_spec):
    """Display backtests page"""
    st.header("📊 Backtests")
    st.markdown("Run and analyze strategy backtests.")
    
    # Check if we have a strategy to backtest
    strategy_id = st.session_state.get('last_strategy_id')
    
    if not strategy_id:
        st.info("💡 Build a strategy first to run backtests.")
        return
    
    # Backtest controls
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader(f"🧪 Backtest Strategy: `{strategy_id}`")
    
    with col2:
        if st.button("🔄 Run New Backtest", type="primary"):
            with st.spinner("Running backtest..."):
                try:
                    client = APIClient()
                    response = asyncio.run(client.post(f"/api/v1/backtests/run/{strategy_id}", {}))
                    
                    if response:
                        st.success("✅ Backtest completed!")
                        
                        # Display results if available
                        if "result" in response:
                            result = response["result"]
                            metrics = result.get("metrics", {})
                            
                            # Key metrics
                            col1, col2, col3 = st.columns(3)
                            
                            with col1:
                                st.metric("Net Return", f"{metrics.get('net_return_pct', 0):.2f}%")
                                st.metric("Total Trades", metrics.get('total_trades', 0))
                            
                            with col2:
                                st.metric("Max Drawdown", f"{metrics.get('max_drawdown_pct', 0):.2f}%")
                                st.metric("Win Rate", f"{metrics.get('win_rate', 0):.1%}")
                            
                            with col3:
                                st.metric("Sharpe Ratio", f"{metrics.get('sharpe', 0):.2f}")
                                st.metric("Profit Factor", f"{metrics.get('profit_factor', 0):.2f}")
                            
                            # Equity curve (simplified)
                            equity_curve = result.get("equity_curve", [])
                            if equity_curve:
                                st.subheader("📈 Equity Curve")
                                
                                # Convert to simple format for display
                                import pandas as pd
                                df = pd.DataFrame(equity_curve)
                                if not df.empty and 'equity' in df.columns:
                                    st.line_chart(df.set_index('timestamp')['equity'])
                
                except Exception as e:
                    st.error(f"❌ Backtest failed: {str(e)}")
    
    # Show previous backtest results
    st.subheader("📋 Previous Results")
    try:
        client = APIClient()
        results = asyncio.run(client.get(f"/api/v1/backtests/results/{strategy_id}"))
        
        if results and results.get("results"):
            for result in results["results"][:5]:  # Show last 5
                with st.expander(f"Run: {result['run_id']} - {result['final_return_pct']:.1f}% return"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.write(f"**Return:** {result['final_return_pct']:.2f}%")
                        st.write(f"**Period:** {result['period_start']} to {result['period_end']}")
                    
                    with col2:
                        st.write(f"**Drawdown:** {result['max_drawdown_pct']:.2f}%")
                        st.write(f"**Sharpe:** {result['sharpe_ratio']:.2f}")
                    
                    with col3:
                        st.write(f"**Trades:** {result['total_trades']}")
                        st.write(f"**Created:** {result['created_at']}")
        else:
            st.info("No previous backtest results found.")
    
    except Exception as e:
        st.warning(f"Could not load previous results: {str(e)}")

def show_data_page(openapi_spec):
    """Display data gateway page"""
    st.header("📈 Data Gateway")
    st.markdown("Access market data and exchange information.")
    
    # Tabs for different data types
    tab1, tab2, tab3 = st.tabs(["💹 Market Data", "🔧 Exchange Info", "📊 Live Streams"])
    
    with tab1:
        st.subheader("💹 OHLCV Data")
        
        with st.form("ohlcv_form"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                exchange = st.selectbox("Exchange", ["binance", "bybit", "okx"], index=0)
                symbol = st.text_input("Symbol", value="BTCUSDT")
            
            with col2:
                timeframe = st.selectbox("Timeframe", ["1m", "5m", "15m", "1h", "4h", "1d"], index=1)
                limit = st.number_input("Limit", min_value=1, max_value=1000, value=100)
            
            with col3:
                # Date range (optional)
                use_dates = st.checkbox("Use date range")
                if use_dates:
                    from_date = st.date_input("From Date")
                    to_date = st.date_input("To Date")
            
            if st.form_submit_button("📥 Fetch Data"):
                with st.spinner("Fetching market data..."):
                    try:
                        client = APIClient()
                        params = {
                            "exchange": exchange,
                            "symbol": symbol,
                            "timeframe": timeframe,
                            "limit": limit
                        }
                        
                        if use_dates:
                            params["from_date"] = from_date.isoformat()
                            params["to_date"] = to_date.isoformat()
                        
                        response = asyncio.run(client.get("/api/v1/data/ohlcv", params))
                        
                        if response and "data" in response:
                            data = response["data"]
                            st.success(f"✅ Fetched {len(data)} bars")
                            
                            # Display sample data
                            if data:
                                import pandas as pd
                                df = pd.DataFrame([{
                                    "timestamp": bar["timestamp"],
                                    "open": bar["open"],
                                    "high": bar["high"],
                                    "low": bar["low"],
                                    "close": bar["close"],
                                    "volume": bar["volume"]
                                } for bar in data[:20]])  # Show first 20 rows
                                
                                st.dataframe(df, use_container_width=True)
                                
                                # Simple price chart
                                if len(data) > 1:
                                    st.subheader("📊 Price Chart")
                                    price_df = pd.DataFrame([{
                                        "timestamp": bar["timestamp"],
                                        "close": bar["close"]
                                    } for bar in data])
                                    price_df['timestamp'] = pd.to_datetime(price_df['timestamp'])
                                    st.line_chart(price_df.set_index('timestamp')['close'])
                    
                    except Exception as e:
                        st.error(f"❌ Failed to fetch data: {str(e)}")
    
    with tab2:
        st.subheader("🔧 Exchange Information")
        
        exchange_info = st.selectbox("Select Exchange", ["binance", "bybit", "okx"])
        
        if st.button("📋 Get Symbols"):
            with st.spinner("Fetching exchange symbols..."):
                try:
                    client = APIClient()
                    response = asyncio.run(client.get(f"/api/v1/data/symbols/{exchange_info}"))
                    
                    if response and "symbols" in response:
                        symbols = response["symbols"]
                        st.success(f"✅ Found {len(symbols)} symbols")
                        
                        # Display symbols in a table
                        import pandas as pd
                        df = pd.DataFrame(symbols[:50])  # Show first 50
                        st.dataframe(df, use_container_width=True)
                    
                except Exception as e:
                    st.error(f"❌ Failed to fetch symbols: {str(e)}")
    
    with tab3:
        st.subheader("📊 Live Data Streams")
        
        col1, col2 = st.columns(2)
        
        with col1:
            stream_symbol = st.text_input("Symbol for Stream", value="BTCUSDT")
            stream_timeframe = st.selectbox("Stream Timeframe", ["1m", "5m"], index=0)
        
        with col2:
            stream_count = st.number_input("Number of Records", min_value=1, max_value=100, value=10)
        
        if st.button("🔄 Get Recent Stream Data"):
            with st.spinner("Fetching stream data..."):
                try:
                    client = APIClient()
                    response = asyncio.run(client.get(
                        f"/api/v1/data/stream/{stream_symbol}/{stream_timeframe}",
                        {"count": stream_count}
                    ))
                    
                    if response and "data" in response:
                        data = response["data"]
                        st.success(f"✅ Fetched {len(data)} stream records")
                        
                        # Display stream data
                        import pandas as pd
                        df = pd.DataFrame(data)
                        st.dataframe(df, use_container_width=True)
                    
                except Exception as e:
                    st.error(f"❌ Failed to fetch stream data: {str(e)}")

if __name__ == "__main__":
    main()