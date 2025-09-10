# frontend/pages/2_Backtests.py
import streamlit as st
import asyncio
import sys
from pathlib import Path
import pandas as pd
from datetime import datetime, timedelta

# Add parent directory to path to import modules
sys.path.append(str(Path(__file__).parent.parent))

from api.client import APIClient
from utils.env import get_api_base_url

st.set_page_config(
    page_title="Backtests - GoToBots",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Strategy Backtests")
st.markdown("Test your strategies against historical data.")

# Check API connection
api_base_url = get_api_base_url()
if not api_base_url:
    st.error("⚠️ API_BASE_URL not configured. Check your .env file.")
    st.stop()

# Get current strategy
strategy_id = st.session_state.get('last_strategy_id')
strategy_data = st.session_state.get('last_strategy')

if not strategy_id:
    st.warning("⚠️ No strategy selected. Please build a strategy first.")
    
    if st.button("🎯 Go to Strategy Builder"):
        st.switch_page("pages/1_Strategy.py")
    
    st.stop()

# Strategy Header
st.header(f"🧪 Testing Strategy: `{strategy_id}`")

if strategy_data:
    strategy_spec = strategy_data.get("strategy_spec", {})
    user_request = strategy_spec.get("user_request", {})
    
    # Show strategy summary
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("💰 Capital", f"${user_request.get('capital_usd', 0):,}")
    
    with col2:
        st.metric("⚖️ Risk Tolerance", user_request.get('risk_tolerance', {}).get('level', 'Unknown').title())
    
    with col3:
        st.metric("📈 Max Leverage", f"{user_request.get('constraints', {}).get('leverage_max', 1)}x")
    
    with st.expander("📝 Strategy Query"):
        st.write(user_request.get('raw', 'No query available'))

st.divider()

# Backtest Controls
st.header("🚀 Run New Backtest")

with st.form("backtest_form"):
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📅 Time Period")
        
        # Date range selection
        default_end = datetime.now().date()
        default_start = default_end - timedelta(days=90)  # 3 months default
        
        start_date = st.date_input(
            "Start Date",
            value=default_start,
            max_value=default_end,
            help="Beginning of backtest period"
        )
        
        end_date = st.date_input(
            "End Date", 
            value=default_end,
            min_value=start_date,
            max_value=default_end,
            help="End of backtest period"
        )
        
        # Quick date presets
        st.write("**Quick Presets:**")
        preset_cols = st.columns(4)
        
        with preset_cols[0]:
            if st.button("📅 1 Month"):
                st.session_state['start_date'] = default_end - timedelta(days=30)
                st.rerun()
        
        with preset_cols[1]:
            if st.button("📅 3 Months"):
                st.session_state['start_date'] = default_end - timedelta(days=90)
                st.rerun()
        
        with preset_cols[2]:
            if st.button("📅 6 Months"):
                st.session_state['start_date'] = default_end - timedelta(days=180)
                st.rerun()
        
        with preset_cols[3]:
            if st.button("📅 1 Year"):
                st.session_state['start_date'] = default_end - timedelta(days=365)
                st.rerun()
    
    with col2:
        st.subheader("⚙️ Backtest Options")
        
        async_execution = st.checkbox(
            "Asynchronous Execution",
            value=True,
            help="Run backtest in background (recommended for longer periods)"
        )
        
        include_stress_tests = st.checkbox(
            "Include Stress Tests",
            value=True,
            help="Run additional stress scenarios"
        )
        
        detailed_logs = st.checkbox(
            "Detailed Logging",
            value=False,
            help="Generate detailed trade logs (slower)"
        )
        
        # Benchmark comparison
        benchmark = st.selectbox(
            "Compare Against Benchmark",
            ["None", "Buy & Hold BTCUSDT", "Buy & Hold ETHUSDT", "60/40 Portfolio"],
            help="Optional benchmark for comparison"
        )
    
    # Submit button
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        run_backtest = st.form_submit_button(
            "🚀 Run Backtest",
            type="primary",
            use_container_width=True,
            help="This may take several minutes for longer periods"
        )

# Process backtest execution
if run_backtest:
    if (end_date - start_date).days < 1:
        st.error("❌ Backtest period must be at least 1 day.")
    else:
        # Show progress
        progress_container = st.container()
        
        with progress_container:
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            status_text.text("🔍 Preparing backtest...")
            progress_bar.progress(10)
            
            try:
                client = APIClient()
                
                # Prepare backtest parameters
                params = {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat(),
                    "async_execution": async_execution
                }
                
                status_text.text("📊 Running backtest...")
                progress_bar.progress(30)
                
                # Run backtest
                response = asyncio.run(client.post(f"/api/v1/backtests/run/{strategy_id}", params))
                
                progress_bar.progress(100)
                status_text.text("✅ Backtest completed!")
                
                if response:
                    # Safe extraction of result data
                    payload = response or {}
                    result = (
                        payload.get('result') or 
                        payload.get('data') or 
                        payload.get('backtest') or 
                        payload
                    )
                    
                    if async_execution and payload.get("backtest_id"):
                        # Async execution - show status
                        st.success(f"✅ Backtest queued! ID: `{payload['backtest_id']}`")
                        st.info("🔄 Backtest is running in the background. Refresh this page to see results.")
                        
                        # Store backtest ID for status checking
                        st.session_state['running_backtest_id'] = payload['backtest_id']
                    
                    elif result and isinstance(result, dict):
                        # Synchronous execution - show results immediately
                        st.balloons()
                        st.success("🎉 Backtest completed successfully!")
                        
                        # Store results
                        st.session_state['latest_backtest_result'] = result
                        
                        # Display results
                        display_backtest_results(result)
                    else:
                        # Fallback: show raw response
                        st.info("✅ Backtest completed, but result format is unexpected.")
                        with st.expander("📄 Raw Response"):
                            st.json(payload)
                
                # Clear progress indicators
                progress_bar.empty()
                status_text.empty()
            
            except Exception as e:
                progress_bar.empty()
                status_text.empty()
                st.error(f"❌ Backtest failed: {str(e)}")
                
                with st.expander("🔍 Debug Information"):
                    st.write("**Parameters:**")
                    st.json(params)
                    st.write("**Error:**")
                    st.code(str(e))

# Check status of running backtest
if 'running_backtest_id' in st.session_state:
    backtest_id = st.session_state['running_backtest_id']
    
    if st.button("🔄 Check Backtest Status"):
        try:
            client = APIClient()
            status = asyncio.run(client.get(f"/api/v1/backtests/status/{backtest_id}"))
            
            if status.get("status") == "running":
                st.info("🔄 Backtest is still running...")
            elif status.get("status") == "completed":
                st.success("✅ Backtest completed! Fetching results...")
                # Could fetch and display results here
                del st.session_state['running_backtest_id']
            else:
                st.warning(f"Backtest status: {status.get('status', 'unknown')}")
        
        except Exception as e:
            st.error(f"❌ Failed to check status: {str(e)}")

st.divider()

# Previous Backtest Results
st.header("📋 Previous Results")

@st.cache_data(ttl=60)  # Cache for 1 minute
def load_backtest_results(strategy_id: str):
    """Load previous backtest results"""
    try:
        client = APIClient()
        return asyncio.run(client.get(f"/api/v1/backtests/results/{strategy_id}"))
    except Exception as e:
        return {"error": str(e)}

def display_backtest_results(result):
    """Display backtest results in a nice format"""
    if not result or not isinstance(result, dict):
        st.info("📄 No valid result data to display.")
        if result:
            with st.expander("📄 Raw Data"):
                st.json(result)
        return
    
    metrics = result.get("metrics", {})
    
    # Key Performance Metrics
    st.subheader("📈 Performance Metrics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "💰 Net Return",
            f"{metrics.get('net_return_pct', 0):.2f}%",
            help="Total return over backtest period"
        )
        st.metric(
            "📊 Total Trades", 
            f"{metrics.get('total_trades', 0):,}",
            help="Number of trades executed"
        )
    
    with col2:
        st.metric(
            "📉 Max Drawdown",
            f"{metrics.get('max_drawdown_pct', 0):.2f}%",
            help="Maximum peak-to-trough decline"
        )
        st.metric(
            "🎯 Win Rate",
            f"{metrics.get('win_rate', 0):.1%}",
            help="Percentage of profitable trades"
        )
    
    with col3:
        st.metric(
            "📈 Sharpe Ratio",
            f"{metrics.get('sharpe', 0):.2f}",
            help="Risk-adjusted return"
        )
        st.metric(
            "💹 Profit Factor",
            f"{metrics.get('profit_factor', 0):.2f}",
            help="Gross profit / Gross loss"
        )
    
    with col4:
        st.metric(
            "🚀 CAGR",
            f"{metrics.get('cagr_pct', 0):.2f}%",
            help="Compound Annual Growth Rate"
        )
        st.metric(
            "⏰ Exposure",
            f"{metrics.get('exposure_pct', 0):.1f}%",
            help="Percentage of time in market"
        )
    
    # Equity Curve
    equity_curve = result.get("equity_curve", [])
    if equity_curve and isinstance(equity_curve, list):
        st.subheader("📈 Equity Curve")
        
        try:
            # Convert to DataFrame for plotting
            df = pd.DataFrame(equity_curve)
            if not df.empty and 'equity' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df = df.set_index('timestamp')
                
                # Plot equity curve
                st.line_chart(df['equity'], height=400)
                
                # Show drawdown chart
                if 'drawdown' in df.columns:
                    st.subheader("📉 Drawdown Chart")
                    st.area_chart(-df['drawdown'], height=300, color="#ff6b6b")
        except Exception as e:
            st.warning(f"Could not render equity curve: {str(e)}")
    
    # Trade Analysis
    trades = result.get("trades", [])
    if trades and isinstance(trades, list):
        st.subheader("💼 Trade Analysis")
        
        try:
            # Convert trades to DataFrame
            trades_df = pd.DataFrame([{
                "timestamp": trade.get("timestamp"),
                "symbol": trade.get("symbol"),
                "side": trade.get("side"),
                "quantity": trade.get("quantity"),
                "price": trade.get("price"),
                "pnl": trade.get("pnl", 0)
            } for trade in trades if isinstance(trade, dict) and trade.get("pnl") is not None])
            
            if not trades_df.empty:
                # Trade statistics
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write("**Winning Trades:**")
                    winning_trades = trades_df[trades_df['pnl'] > 0]
                    st.write(f"Count: {len(winning_trades)}")
                    if len(winning_trades) > 0:
                        st.write(f"Avg PnL: ${winning_trades['pnl'].mean():.2f}")
                        st.write(f"Best Trade: ${winning_trades['pnl'].max():.2f}")
                
                with col2:
                    st.write("**Losing Trades:**")
                    losing_trades = trades_df[trades_df['pnl'] < 0]
                    st.write(f"Count: {len(losing_trades)}")
                    if len(losing_trades) > 0:
                        st.write(f"Avg PnL: ${losing_trades['pnl'].mean():.2f}")
                        st.write(f"Worst Trade: ${losing_trades['pnl'].min():.2f}")
                
                # Show recent trades
                st.write("**Recent Trades:**")
                st.dataframe(
                    trades_df.tail(10).sort_values('timestamp', ascending=False),
                    use_container_width=True
                )
        except Exception as e:
            st.warning(f"Could not process trade data: {str(e)}")

# Load and display previous results
results = load_backtest_results(strategy_id)

if "error" in results:
    st.info("💡 No previous backtest results found. Run your first backtest above!")
else:
    results_data = results.get("results", [])
    
    if results_data:
        # Summary table of all results
        summary_data = []
        for result in results_data:
            summary_data.append({
                "Run ID": result.get("run_id", "Unknown"),
                "Return (%)": f"{result.get('final_return_pct', 0):.2f}%",
                "Drawdown (%)": f"{result.get('max_drawdown_pct', 0):.2f}%", 
                "Sharpe": f"{result.get('sharpe_ratio', 0):.2f}",
                "Trades": result.get('total_trades', 0),
                "Created": result.get('created_at', 'Unknown')
            })
        
        summary_df = pd.DataFrame(summary_data)
        st.dataframe(summary_df, use_container_width=True)
        
        # Detailed view selector
        if len(results_data) > 0:
            selected_run = st.selectbox(
                "🔍 View Detailed Results",
                options=[r.get("run_id", f"result_{i}") for i, r in enumerate(results_data)],
                format_func=lambda x: f"{x} - {next((r.get('final_return_pct', 0) for r in results_data if r.get('run_id') == x), 0):.1f}% return"
            )
            
            if st.button("📊 Load Detailed Results"):
                try:
                    client = APIClient()
                    detailed_result = asyncio.run(client.get(f"/api/v1/backtests/result/{selected_run}"))
                    
                    if detailed_result:
                        st.markdown("---")
                        st.subheader(f"📋 Detailed Results: {selected_run}")
                        display_backtest_results(detailed_result)
                
                except Exception as e:
                    st.error(f"❌ Failed to load detailed results: {str(e)}")
    else:
        st.info("💡 No backtest results yet. Run your first backtest above!")

# Display latest results if available
if 'latest_backtest_result' in st.session_state:
    st.markdown("---")
    st.subheader("🆕 Latest Backtest Results")
    display_backtest_results(st.session_state['latest_backtest_result'])

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; margin-top: 2rem;'>
    <p>📊 GoToBots Backtesting Engine | Historical performance does not guarantee future results</p>
</div>
""", unsafe_allow_html=True)