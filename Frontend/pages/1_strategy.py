# frontend/pages/1_Strategy.py
import streamlit as st
import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import modules
sys.path.append(str(Path(__file__).parent.parent))

from api.client import APIClient
from utils.env import get_api_base_url

st.set_page_config(
    page_title="Strategy Builder - GoToBots",
    page_icon="🎯",
    layout="wide"
)

st.title("🎯 Strategy Builder")
st.markdown("Build custom trading strategies using natural language.")

# Check API connection
api_base_url = get_api_base_url()
if not api_base_url:
    st.error("⚠️ API_BASE_URL not configured. Check your .env file.")
    st.stop()

# Strategy Templates Section
st.header("📚 Strategy Templates")

@st.cache_data(ttl=600)  # Cache for 10 minutes
def load_strategy_templates():
    """Load available strategy templates"""
    try:
        client = APIClient()
        return asyncio.run(client.get("/api/v1/strategy/templates"))
    except Exception as e:
        return {"error": str(e)}

templates = load_strategy_templates()

if "error" in templates:
    st.warning(f"Could not load templates: {templates['error']}")
else:
    templates_data = templates.get("templates", {})
    
    # Display templates in a grid
    cols = st.columns(3)
    template_names = list(templates_data.keys())
    
    for idx, (template_name, template_info) in enumerate(templates_data.items()):
        with cols[idx % 3]:
            with st.container():
                st.subheader(f"🤖 {template_info['name']}")
                st.write(f"**Type:** {template_name.title()}")
                st.write(f"**Best for:** {', '.join(template_info.get('best_for', []))}")
                st.write(f"**Risk Level:** {template_info.get('risk_level', 'Medium').title()}")
                st.write(f"**Min Capital:** ${template_info.get('min_capital', 1000):,}")
                
                with st.expander("📝 Description"):
                    st.write(template_info.get('description', 'No description available'))
                
                if st.button(f"Use {template_info['name']}", key=f"use_{template_name}"):
                    st.session_state['selected_template'] = template_name
                    st.session_state['template_query'] = f"Create a {template_name} strategy using {template_info['name']}"
                    st.rerun()

st.divider()

# Strategy Builder Form
st.header("🛠️ Build Custom Strategy")

# Initialize form values
default_query = st.session_state.get('template_query', '')
if default_query:
    st.info(f"🎯 Using template: {st.session_state.get('selected_template', '').title()}")

with st.form("advanced_strategy_form", clear_on_submit=False):
    # Main query
    query = st.text_area(
        "📝 Strategy Description",
        value=default_query,
        height=120,
        placeholder="Describe your trading strategy in detail...\n\nExamples:\n• Create a scalping strategy that makes 15% monthly returns\n• Build a DCA bot for BTCUSDT with momentum filters\n• Design a grid trading system for range-bound markets",
        help="Describe what you want your trading bot to do. Be specific about targets, timeframes, and preferences."
    )
    
    # Advanced Configuration
    with st.expander("⚙️ Advanced Configuration", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("💰 Capital & Risk")
            
            capital_usd = st.number_input(
                "Starting Capital (USD)",
                min_value=1000,
                max_value=1000000,
                value=10000,
                step=1000,
                help="Amount of capital to allocate"
            )
            
            risk_tolerance = st.selectbox(
                "Risk Tolerance",
                ["low", "medium", "high"],
                index=1,
                help="Low: Conservative, stable returns\nMedium: Balanced risk/reward\nHigh: Aggressive, higher volatility"
            )
            
            max_drawdown_pct = st.slider(
                "Maximum Drawdown (%)",
                min_value=5.0,
                max_value=30.0,
                value=12.0,
                step=1.0,
                help="Maximum acceptable portfolio drawdown"
            )
        
        with col2:
            st.subheader("🔧 Trading Settings")
            
            max_leverage = st.slider(
                "Maximum Leverage",
                min_value=1.0,
                max_value=10.0,
                value=2.0,
                step=0.5,
                help="Maximum leverage to use (1.0 = no leverage)"
            )
            
            allowed_exchanges = st.multiselect(
                "Allowed Exchanges",
                ["binance", "bybit", "okx", "kucoin"],
                default=["binance"],
                help="Which exchanges to use for trading"
            )
            
            # Time horizon
            time_preference = st.selectbox(
                "Trading Style Preference",
                [
                    "scalping (minutes)",
                    "day_trading (hours)", 
                    "swing_trading (days)",
                    "position_trading (weeks)"
                ],
                index=1,
                help="Preferred trading timeframe"
            )
    
    # Submit button
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        submitted = st.form_submit_button(
            "🚀 Build Strategy", 
            type="primary",
            use_container_width=True,
            help="This may take 30-60 seconds"
        )

# Process form submission
if submitted:
    if not query.strip():
        st.error("❌ Please enter a strategy description.")
    elif not allowed_exchanges:
        st.error("❌ Please select at least one exchange.")
    else:
        # Show progress
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        status_text.text("🔍 Analyzing your request...")
        progress_bar.progress(20)
        
        try:
            client = APIClient()
            
            # Prepare request data
            request_data = {
                "query": query,
                "capital_usd": float(capital_usd),
                "risk_tolerance": risk_tolerance,
                "max_leverage": float(max_leverage),
                "max_drawdown_pct": float(max_drawdown_pct),
                "allowed_exchanges": allowed_exchanges
            }
            
            status_text.text("🤖 Building strategy...")
            progress_bar.progress(50)
            
            # Make API request
            response = asyncio.run(client.post("/api/v1/strategy/build", request_data))
            
            progress_bar.progress(100)
            status_text.text("✅ Strategy built successfully!")
            
            if response:
                # Store in session state
                st.session_state['last_strategy'] = response
                st.session_state['last_strategy_id'] = response.get("strategy_spec", {}).get("id")
                
                # Clear template selection
                if 'selected_template' in st.session_state:
                    del st.session_state['selected_template']
                if 'template_query' in st.session_state:
                    del st.session_state['template_query']
                
                # Display success
                st.balloons()
                st.success("🎉 Strategy built successfully!")
                
                # Strategy Summary Card
                st.markdown("---")
                st.header("📊 Strategy Summary")
                
                strategy_spec = response.get("strategy_spec", {})
                results = strategy_spec.get("results", {}).get("summary", {})
                
                # Key metrics in cards
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric(
                        "💰 Expected Return",
                        f"{results.get('net_return_pct', 0):.1f}%",
                        help="Projected annual return"
                    )
                
                with col2:
                    st.metric(
                        "📉 Max Drawdown", 
                        f"{results.get('max_drawdown_pct', 0):.1f}%",
                        help="Maximum expected drawdown"
                    )
                
                with col3:
                    st.metric(
                        "📈 Sharpe Ratio",
                        f"{results.get('sharpe', 0):.2f}",
                        help="Risk-adjusted return measure"
                    )
                
                with col4:
                    st.metric(
                        "🎯 Win Rate",
                        f"{results.get('win_rate', 0):.1%}",
                        help="Percentage of winning trades"
                    )
                
                # Human-readable report
                st.subheader("📋 Strategy Report")
                report = response.get("human_report", "No report available")
                st.markdown(report)
                
                # Action buttons
                col1, col2, col3 = st.columns([1, 1, 1])
                
                with col1:
                    if st.button("📊 Run Backtest", type="secondary", use_container_width=True):
                        st.switch_page("pages/2_Backtests.py")
                
                with col2:
                    if st.button("🔧 View Details", type="secondary", use_container_width=True):
                        with st.expander("🔍 Technical Details", expanded=True):
                            st.json(strategy_spec)
                
                with col3:
                    # Download strategy as JSON
                    import json
                    strategy_json = json.dumps(strategy_spec, indent=2, default=str)
                    st.download_button(
                        "📥 Download JSON",
                        data=strategy_json,
                        file_name=f"strategy_{strategy_spec.get('id', 'unknown')}.json",
                        mime="application/json",
                        use_container_width=True
                    )
                
                # Clear progress indicators
                progress_bar.empty()
                status_text.empty()
        
        except Exception as e:
            progress_bar.empty()
            status_text.empty()
            st.error(f"❌ Error building strategy: {str(e)}")
            
            # Show debugging info in expander
            with st.expander("🔍 Debug Information"):
                st.write("**Request Data:**")
                st.json(request_data)
                st.write("**Error Details:**")
                st.code(str(e))

# Recently Built Strategies
st.markdown("---")
st.header("📚 Recent Strategies")

@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_recent_strategies():
    """Load recently built strategies"""
    try:
        client = APIClient()
        return asyncio.run(client.get("/api/v1/strategy/", {"limit": 5}))
    except Exception as e:
        return {"error": str(e)}

recent = load_recent_strategies()

if "error" in recent:
    st.info("💡 No recent strategies found. Build your first strategy above!")
else:
    strategies = recent.get("strategies", [])
    
    if strategies:
        for strategy in strategies:
            with st.expander(f"📈 {strategy.get('_id', 'Unknown')} - {strategy.get('feasibility_assessment', 'Unknown').title()}"):
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.write(f"**Query:** {strategy.get('user_query', 'No query available')}")
                    st.write(f"**Expected Return:** {strategy.get('expected_return', 0):.1f}%")
                    st.write(f"**Created:** {strategy.get('created_at', 'Unknown')}")
                
                with col2:
                    if st.button(f"🔄 Load Strategy", key=f"load_{strategy.get('_id')}"):
                        try:
                            client = APIClient()
                            strategy_detail = asyncio.run(client.get(f"/api/v1/strategy/{strategy['_id']}"))
                            st.session_state['last_strategy'] = {"strategy_spec": strategy_detail}
                            st.session_state['last_strategy_id'] = strategy['_id']
                            st.success("✅ Strategy loaded!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Failed to load: {str(e)}")
    else:
        st.info("💡 No strategies built yet. Create your first strategy above!")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; margin-top: 2rem;'>
    <p>🤖 GoToBots Strategy Builder | Built with Streamlit</p>
</div>
""", unsafe_allow_html=True)