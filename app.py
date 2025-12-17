import streamlit as st
import pandas as pd
from io import BytesIO
from datetime import datetime

from pdf_parser import parse_webull_pdf, calculate_trades_pnl, create_sample_trades
from analytics import (
    calculate_metrics, calculate_equity_curve, calculate_drawdown,
    get_monthly_performance, get_symbol_performance, get_daily_performance,
    get_weekday_performance, calculate_streak
)
from charts import (
    create_equity_curve_chart, create_monthly_pnl_chart,
    create_symbol_performance_chart, create_win_loss_pie_chart,
    create_pnl_distribution_chart, create_weekday_chart,
    create_trade_scatter, create_drawdown_chart
)
from advanced_analytics import get_all_advanced_metrics, detect_trade_patterns
from pdf_report import generate_trade_report
from database import (
    init_db, save_trades, load_trades, update_trade_notes,
    add_tag_to_trade, remove_tag_from_trade, get_all_tags,
    delete_trade, clear_all_trades
)

st.set_page_config(
    page_title="TradeTracker - Stock Trading Journal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_db()

st.markdown("""
<style>
    .metric-card {
        background-color: #1E1E1E;
        border-radius: 10px;
        padding: 20px;
        margin: 10px 0;
    }
    .positive { color: #00C853; }
    .negative { color: #FF5252; }
    .stMetric > div {
        background-color: #262730;
        padding: 15px;
        border-radius: 10px;
    }
    .tag-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 12px;
        margin: 2px;
    }
</style>
""", unsafe_allow_html=True)

if 'trades_df' not in st.session_state:
    db_trades = load_trades()
    if not db_trades.empty:
        db_trades = calculate_trades_pnl(db_trades)
        st.session_state.trades_df = db_trades
    else:
        st.session_state.trades_df = pd.DataFrame()
if 'show_sample' not in st.session_state:
    st.session_state.show_sample = False
if 'db_loaded' not in st.session_state:
    st.session_state.db_loaded = not st.session_state.trades_df.empty


def format_currency(value):
    """Format value as currency."""
    if value >= 0:
        return f"${value:,.2f}"
    else:
        return f"-${abs(value):,.2f}"


def format_percent(value):
    """Format value as percentage."""
    return f"{value:.1f}%"


with st.sidebar:
    st.title("📈 TradeTracker")
    st.markdown("---")
    
    st.subheader("Import Trades")
    
    uploaded_files = st.file_uploader(
        "Upload Webull UK PDF Statements",
        type=['pdf'],
        accept_multiple_files=True,
        help="Upload one or more PDF trade statements from Webull UK"
    )
    
    if uploaded_files:
        if st.button("Process PDFs", type="primary", use_container_width=True):
            all_trades = []
            progress_bar = st.progress(0)
            
            for i, pdf_file in enumerate(uploaded_files):
                try:
                    df = parse_webull_pdf(pdf_file)
                    if not df.empty:
                        all_trades.append(df)
                    st.success(f"Processed: {pdf_file.name}")
                except Exception as e:
                    st.error(f"Error processing {pdf_file.name}: {str(e)}")
                
                progress_bar.progress((i + 1) / len(uploaded_files))
            
            if all_trades:
                combined_df = pd.concat(all_trades, ignore_index=True)
                combined_df = combined_df.drop_duplicates()
                
                existing_df = st.session_state.trades_df
                if not existing_df.empty:
                    full_df = pd.concat([existing_df, combined_df], ignore_index=True)
                    full_df = full_df.drop_duplicates(subset=['symbol', 'date', 'side', 'quantity', 'price'])
                else:
                    full_df = combined_df
                
                full_df = calculate_trades_pnl(full_df)
                st.session_state.trades_df = full_df
                
                try:
                    save_trades(full_df)
                    st.success("Trades saved to database!")
                except Exception as e:
                    st.warning(f"Could not save to database: {str(e)}")
                
                st.session_state.show_sample = False
                st.success(f"Imported {len(combined_df)} new trades!")
                st.rerun()
    
    st.markdown("---")
    
    st.subheader("Manual Entry")
    
    with st.expander("Add Trade Manually"):
        with st.form("manual_trade"):
            symbol = st.text_input("Symbol", placeholder="AAPL").upper()
            trade_date = st.date_input("Date")
            side = st.selectbox("Side", ["BUY", "SELL"])
            quantity = st.number_input("Quantity", min_value=0.01, value=100.0, step=0.01)
            price = st.number_input("Price", min_value=0.01, value=100.00, step=0.01)
            notes = st.text_area("Notes (optional)", placeholder="Trade setup, reason, etc.")
            setup_type = st.selectbox("Setup Type", ["", "Breakout", "Pullback", "Reversal", "Momentum", "Gap Play", "VWAP", "Support/Resistance", "Other"])
            
            if st.form_submit_button("Add Trade", use_container_width=True):
                new_trade = pd.DataFrame([{
                    'symbol': symbol,
                    'date': pd.Timestamp(trade_date),
                    'side': side,
                    'quantity': quantity,
                    'price': price,
                    'amount': quantity * price,
                    'notes': notes,
                    'setup': setup_type
                }])
                
                if st.session_state.trades_df.empty:
                    full_df = new_trade
                else:
                    full_df = pd.concat(
                        [st.session_state.trades_df, new_trade], 
                        ignore_index=True
                    )
                
                full_df = calculate_trades_pnl(full_df)
                st.session_state.trades_df = full_df
                
                try:
                    save_trades(full_df)
                except Exception:
                    pass
                
                st.session_state.show_sample = False
                st.success(f"Added {side} {quantity} {symbol}")
                st.rerun()
    
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Load Sample", use_container_width=True):
            st.session_state.trades_df = create_sample_trades()
            st.session_state.show_sample = True
            st.rerun()
    
    with col2:
        if st.button("Clear All", use_container_width=True):
            try:
                clear_all_trades()
            except Exception:
                pass
            st.session_state.trades_df = pd.DataFrame()
            st.session_state.show_sample = False
            st.rerun()
    
    if not st.session_state.trades_df.empty:
        st.markdown("---")
        st.subheader("Export Data")
        
        csv = st.session_state.trades_df.to_csv(index=False)
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"trades_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )
        
        if st.button("Generate PDF Report", use_container_width=True):
            try:
                df = st.session_state.trades_df
                metrics = calculate_metrics(df)
                advanced = get_all_advanced_metrics(df)
                pdf_buffer = generate_trade_report(df, metrics, advanced)
                st.download_button(
                    label="Download PDF Report",
                    data=pdf_buffer,
                    file_name=f"trade_report_{datetime.now().strftime('%Y%m%d')}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Error generating PDF: {str(e)}")
    
    st.markdown("---")
    if st.button("Reload from Database", use_container_width=True):
        db_trades = load_trades()
        if not db_trades.empty:
            db_trades = calculate_trades_pnl(db_trades)
            st.session_state.trades_df = db_trades
            st.session_state.show_sample = False
            st.success(f"Loaded {len(db_trades)} trades from database")
            st.rerun()
        else:
            st.info("No trades found in database")


st.title("Stock Trading Journal")

if st.session_state.show_sample:
    st.info("Viewing sample data. Upload your Webull UK PDFs to see your actual trades.")

if st.session_state.trades_df.empty:
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("""
        ### Welcome to TradeTracker
        
        Your personal stock trading journal designed for Webull UK users.
        
        **Getting Started:**
        1. Upload your Webull UK PDF trade statements using the sidebar
        2. Or add trades manually
        3. Or click "Load Sample" to see the dashboard with example data
        
        **Features:**
        - PDF parsing for Webull UK statements
        - Performance analytics (P&L, win rate, profit factor)
        - Advanced metrics (Sharpe ratio, max drawdown)
        - Trade notes and tagging
        - Pattern recognition
        - PDF report generation
        - Persistent storage (your trades are saved)
        """)
        
        if st.button("Load Sample Data to Explore", type="primary"):
            st.session_state.trades_df = create_sample_trades()
            st.session_state.show_sample = True
            st.rerun()

else:
    df = st.session_state.trades_df
    metrics = calculate_metrics(df)
    advanced_metrics = get_all_advanced_metrics(df)
    
    st.markdown("### Performance Overview")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            "Total P&L",
            format_currency(metrics['total_pnl']),
            delta=f"{metrics['num_trades']} trades"
        )
    
    with col2:
        st.metric(
            "Win Rate",
            format_percent(metrics['win_rate']),
            delta=f"{metrics['num_winners']}W / {metrics['num_losers']}L"
        )
    
    with col3:
        pf_display = f"{metrics['profit_factor']:.2f}" if metrics['profit_factor'] != float('inf') else "∞"
        st.metric(
            "Profit Factor",
            pf_display,
            delta="Good" if metrics['profit_factor'] > 1 else "Needs work"
        )
    
    with col4:
        st.metric(
            "Sharpe Ratio",
            f"{advanced_metrics['sharpe_ratio']:.2f}",
            delta="Annualized"
        )
    
    with col5:
        st.metric(
            "Max Drawdown",
            format_currency(advanced_metrics['max_drawdown']),
            delta=f"{advanced_metrics['max_drawdown_pct']:.1f}%"
        )
    
    st.markdown("---")
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Charts", "📋 Trade History", "📈 Statistics", 
        "🎯 By Symbol", "🔍 Patterns", "📝 Journal"
    ])
    
    with tab1:
        equity_df = calculate_equity_curve(df)
        
        col1, col2 = st.columns(2)
        
        with col1:
            if not equity_df.empty:
                st.plotly_chart(create_equity_curve_chart(equity_df), use_container_width=True)
        
        with col2:
            monthly_df = get_monthly_performance(df)
            if not monthly_df.empty:
                st.plotly_chart(create_monthly_pnl_chart(monthly_df), use_container_width=True)
        
        col3, col4 = st.columns(2)
        
        with col3:
            st.plotly_chart(
                create_win_loss_pie_chart(metrics['num_winners'], metrics['num_losers']),
                use_container_width=True
            )
        
        with col4:
            st.plotly_chart(create_pnl_distribution_chart(df), use_container_width=True)
        
        col5, col6 = st.columns(2)
        
        with col5:
            weekday_df = get_weekday_performance(df)
            if not weekday_df.empty:
                st.plotly_chart(create_weekday_chart(weekday_df), use_container_width=True)
        
        with col6:
            max_dd, dd_df = calculate_drawdown(df)
            if not dd_df.empty:
                st.plotly_chart(create_drawdown_chart(dd_df), use_container_width=True)
        
        st.plotly_chart(create_trade_scatter(df), use_container_width=True)
    
    with tab2:
        st.subheader("Trade History")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            symbols = ['All'] + sorted(df['symbol'].unique().tolist())
            selected_symbol = st.selectbox("Filter by Symbol", symbols)
        
        with col2:
            sides = ['All', 'BUY', 'SELL']
            selected_side = st.selectbox("Filter by Side", sides)
        
        with col3:
            pnl_filter = st.selectbox("Filter by P&L", ['All', 'Winners', 'Losers'])
        
        with col4:
            if 'tags' in df.columns:
                all_tags = df['tags'].dropna().unique().tolist()
                tag_filter = st.selectbox("Filter by Tag", ['All'] + all_tags)
            else:
                tag_filter = 'All'
        
        filtered_df = df.copy()
        
        if selected_symbol != 'All':
            filtered_df = filtered_df[filtered_df['symbol'] == selected_symbol]
        
        if selected_side != 'All':
            filtered_df = filtered_df[filtered_df['side'] == selected_side]
        
        if pnl_filter == 'Winners':
            filtered_df = filtered_df[filtered_df['pnl'] > 0]
        elif pnl_filter == 'Losers':
            filtered_df = filtered_df[filtered_df['pnl'] < 0]
        
        if tag_filter != 'All' and 'tags' in filtered_df.columns:
            filtered_df = filtered_df[filtered_df['tags'].str.contains(tag_filter, na=False)]
        
        display_df = filtered_df.copy()
        display_df['date'] = pd.to_datetime(display_df['date']).dt.strftime('%Y-%m-%d')
        display_df['price'] = display_df['price'].apply(lambda x: f"${x:,.2f}")
        display_df['amount'] = display_df['amount'].apply(lambda x: f"${x:,.2f}")
        if 'pnl' in display_df.columns:
            display_df['pnl'] = display_df['pnl'].apply(lambda x: f"${x:,.2f}" if x >= 0 else f"-${abs(x):,.2f}")
        
        display_cols = ['date', 'symbol', 'side', 'quantity', 'price', 'amount', 'pnl']
        if 'notes' in display_df.columns:
            display_cols.append('notes')
        if 'setup' in display_df.columns:
            display_cols.append('setup')
        
        st.dataframe(
            display_df[[c for c in display_cols if c in display_df.columns]],
            use_container_width=True,
            hide_index=True
        )
        
        st.caption(f"Showing {len(filtered_df)} of {len(df)} trades")
    
    with tab3:
        st.subheader("Detailed Statistics")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("##### Profit Metrics")
            stats_data = {
                'Metric': [
                    'Total P&L',
                    'Gross Profit',
                    'Gross Loss',
                    'Profit Factor',
                    'Expectancy'
                ],
                'Value': [
                    format_currency(metrics['total_pnl']),
                    format_currency(metrics['gross_profit']),
                    format_currency(metrics['gross_loss']),
                    f"{metrics['profit_factor']:.2f}" if metrics['profit_factor'] != float('inf') else "∞",
                    format_currency(metrics['expectancy'])
                ]
            }
            st.dataframe(pd.DataFrame(stats_data), hide_index=True, use_container_width=True)
            
            st.markdown("##### Advanced Metrics")
            adv_stats = {
                'Metric': [
                    'Sharpe Ratio',
                    'Sortino Ratio',
                    'Kelly Criterion',
                    'Risk/Reward',
                    'Median Win',
                    'Median Loss'
                ],
                'Value': [
                    f"{advanced_metrics['sharpe_ratio']:.2f}",
                    f"{advanced_metrics['sortino_ratio']:.2f}",
                    f"{advanced_metrics['kelly_criterion']:.1f}%",
                    f"{advanced_metrics['avg_risk_reward']:.2f}",
                    format_currency(advanced_metrics['median_win']),
                    format_currency(advanced_metrics['median_loss'])
                ]
            }
            st.dataframe(pd.DataFrame(adv_stats), hide_index=True, use_container_width=True)
        
        with col2:
            st.markdown("##### Trade Statistics")
            max_win_streak, max_loss_streak = calculate_streak(df)
            
            trade_stats = {
                'Metric': [
                    'Total Trades',
                    'Winning Trades',
                    'Losing Trades',
                    'Win Rate',
                    'Max Win Streak',
                    'Max Loss Streak',
                    'Max Drawdown',
                    'Avg Trades/Day'
                ],
                'Value': [
                    str(metrics['num_trades']),
                    str(metrics['num_winners']),
                    str(metrics['num_losers']),
                    format_percent(metrics['win_rate']),
                    str(max_win_streak),
                    str(max_loss_streak),
                    format_currency(advanced_metrics['max_drawdown']),
                    f"{advanced_metrics['avg_trades_per_day']:.1f}"
                ]
            }
            st.dataframe(pd.DataFrame(trade_stats), hide_index=True, use_container_width=True)
            
            st.markdown("##### Consistency")
            consistency_stats = {
                'Metric': ['Profitable Days', 'Profitable Weeks', 'Profitable Months'],
                'Value': [
                    f"{advanced_metrics['profitable_days_pct']:.1f}%",
                    f"{advanced_metrics['profitable_weeks_pct']:.1f}%",
                    f"{advanced_metrics['profitable_months_pct']:.1f}%"
                ]
            }
            st.dataframe(pd.DataFrame(consistency_stats), hide_index=True, use_container_width=True)
        
        st.markdown("##### Best & Worst Trades")
        col3, col4 = st.columns(2)
        
        with col3:
            st.markdown("**Largest Win**")
            st.metric("", format_currency(metrics['largest_win']))
        
        with col4:
            st.markdown("**Largest Loss**")
            st.metric("", format_currency(metrics['largest_loss']))
        
        st.markdown("##### Monthly Breakdown")
        monthly_df = get_monthly_performance(df)
        if not monthly_df.empty:
            monthly_display = monthly_df.copy()
            monthly_display['pnl'] = monthly_display['pnl'].apply(format_currency)
            monthly_display['win_rate'] = monthly_display['win_rate'].apply(lambda x: f"{x}%")
            monthly_display.columns = ['Month', 'P&L', 'Trades', 'Winners', 'Win Rate']
            st.dataframe(monthly_display, hide_index=True, use_container_width=True)
    
    with tab4:
        st.subheader("Performance by Symbol")
        
        symbol_df = get_symbol_performance(df)
        
        if not symbol_df.empty:
            st.plotly_chart(create_symbol_performance_chart(symbol_df), use_container_width=True)
            
            symbol_display = symbol_df.copy()
            symbol_display['total_pnl'] = symbol_display['total_pnl'].apply(format_currency)
            symbol_display['avg_pnl'] = symbol_display['avg_pnl'].apply(format_currency)
            symbol_display['win_rate'] = symbol_display['win_rate'].apply(lambda x: f"{x}%")
            symbol_display.columns = ['Symbol', 'Total P&L', 'Trades', 'Avg P&L', 'Winners', 'Win Rate']
            
            st.dataframe(symbol_display, hide_index=True, use_container_width=True)
        else:
            st.info("No completed trades to analyze by symbol yet.")
    
    with tab5:
        st.subheader("Trade Patterns & Analysis")
        
        patterns = advanced_metrics.get('patterns', [])
        
        if patterns:
            st.markdown("##### Detected Trading Patterns")
            
            pattern_df = pd.DataFrame(patterns)
            pattern_df['avg_pnl'] = pattern_df['avg_pnl'].apply(format_currency)
            pattern_df['win_rate'] = pattern_df['win_rate'].apply(lambda x: f"{x}%")
            pattern_df.columns = ['Pattern', 'Trades', 'Win Rate', 'Avg P&L']
            
            st.dataframe(pattern_df, hide_index=True, use_container_width=True)
            
            st.markdown("##### Pattern Insights")
            
            best_pattern = max(patterns, key=lambda x: x['avg_pnl']) if patterns else None
            worst_pattern = min(patterns, key=lambda x: x['avg_pnl']) if patterns else None
            
            if best_pattern and worst_pattern:
                col1, col2 = st.columns(2)
                with col1:
                    st.success(f"**Best Pattern:** {best_pattern['pattern']}\n\n"
                              f"Win Rate: {best_pattern['win_rate']}% | "
                              f"Avg P&L: {format_currency(best_pattern['avg_pnl'])}")
                with col2:
                    st.error(f"**Worst Pattern:** {worst_pattern['pattern']}\n\n"
                            f"Win Rate: {worst_pattern['win_rate']}% | "
                            f"Avg P&L: {format_currency(worst_pattern['avg_pnl'])}")
        else:
            st.info("Not enough trades to detect patterns. Keep trading to see insights!")
    
    with tab6:
        st.subheader("Trade Journal")
        
        st.markdown("Add notes and tags to your trades to track your trading psychology and setups.")
        
        if 'id' in df.columns:
            recent_sells = df[df['side'] == 'SELL'].sort_values('date', ascending=False).head(10)
            
            for _, trade in recent_sells.iterrows():
                with st.expander(f"{trade['symbol']} - {trade['date'].strftime('%Y-%m-%d') if hasattr(trade['date'], 'strftime') else str(trade['date'])[:10]} - P&L: {format_currency(trade.get('pnl', 0))}"):
                    col1, col2 = st.columns([2, 1])
                    
                    with col1:
                        current_notes = trade.get('notes', '') or ''
                        new_notes = st.text_area(
                            "Notes",
                            value=current_notes,
                            key=f"notes_{trade['id']}",
                            placeholder="What was your thought process? What went well/wrong?"
                        )
                        
                        if new_notes != current_notes:
                            if st.button("Save Notes", key=f"save_{trade['id']}"):
                                try:
                                    update_trade_notes(trade['id'], new_notes)
                                    st.success("Notes saved!")
                                except Exception as e:
                                    st.error(f"Could not save: {str(e)}")
                    
                    with col2:
                        st.markdown("**Trade Details**")
                        st.write(f"Quantity: {trade['quantity']}")
                        st.write(f"Price: ${trade['price']:.2f}")
                        if trade.get('setup'):
                            st.write(f"Setup: {trade['setup']}")
                        
                        current_tags = trade.get('tags', '') or ''
                        st.markdown("**Tags**")
                        st.caption(current_tags if current_tags else "No tags")
                        
                        new_tag = st.text_input("Add tag", key=f"tag_{trade['id']}", placeholder="e.g., momentum")
                        if st.button("Add", key=f"addtag_{trade['id']}"):
                            if new_tag:
                                try:
                                    add_tag_to_trade(trade['id'], new_tag)
                                    st.success(f"Added tag: {new_tag}")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Could not add tag: {str(e)}")
        else:
            st.info("Save trades to database to use the journal feature.")
            st.markdown("You can reload from the database using the sidebar button.")


st.markdown("---")
st.caption("TradeTracker - Stock Trading Journal for Webull UK Users")
