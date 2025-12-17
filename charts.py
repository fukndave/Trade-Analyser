import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd


def create_equity_curve_chart(df):
    """Create equity curve chart."""
    if df.empty:
        return go.Figure()
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df['cumulative_pnl'],
        mode='lines+markers',
        name='Equity',
        line=dict(color='#00C853', width=2),
        marker=dict(size=6),
        fill='tozeroy',
        fillcolor='rgba(0, 200, 83, 0.1)'
    ))
    
    fig.update_layout(
        title='Equity Curve',
        xaxis_title='Date',
        yaxis_title='Cumulative P&L ($)',
        template='plotly_dark',
        hovermode='x unified',
        showlegend=False,
        height=400
    )
    
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    
    return fig


def create_monthly_pnl_chart(monthly_df):
    """Create monthly P&L bar chart."""
    if monthly_df.empty:
        return go.Figure()
    
    colors = ['#00C853' if x >= 0 else '#FF5252' for x in monthly_df['pnl']]
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=monthly_df['month'],
        y=monthly_df['pnl'],
        marker_color=colors,
        text=[f"${x:,.0f}" for x in monthly_df['pnl']],
        textposition='outside'
    ))
    
    fig.update_layout(
        title='Monthly P&L',
        xaxis_title='Month',
        yaxis_title='P&L ($)',
        template='plotly_dark',
        showlegend=False,
        height=400
    )
    
    return fig


def create_symbol_performance_chart(symbol_df):
    """Create symbol performance horizontal bar chart."""
    if symbol_df.empty:
        return go.Figure()
    
    df = symbol_df.head(10).sort_values('total_pnl')
    colors = ['#00C853' if x >= 0 else '#FF5252' for x in df['total_pnl']]
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=df['total_pnl'],
        y=df['symbol'],
        orientation='h',
        marker_color=colors,
        text=[f"${x:,.0f}" for x in df['total_pnl']],
        textposition='outside'
    ))
    
    fig.update_layout(
        title='P&L by Symbol (Top 10)',
        xaxis_title='Total P&L ($)',
        yaxis_title='Symbol',
        template='plotly_dark',
        showlegend=False,
        height=400
    )
    
    return fig


def create_win_loss_pie_chart(num_winners, num_losers):
    """Create win/loss distribution pie chart."""
    if num_winners == 0 and num_losers == 0:
        return go.Figure()
    
    fig = go.Figure()
    
    fig.add_trace(go.Pie(
        labels=['Winners', 'Losers'],
        values=[num_winners, num_losers],
        marker_colors=['#00C853', '#FF5252'],
        textinfo='label+percent+value',
        hole=0.4
    ))
    
    fig.update_layout(
        title='Win/Loss Distribution',
        template='plotly_dark',
        showlegend=True,
        height=350
    )
    
    return fig


def create_pnl_distribution_chart(df):
    """Create P&L distribution histogram."""
    if df.empty or 'pnl' not in df.columns:
        return go.Figure()
    
    sells = df[df['side'] == 'SELL']
    
    if sells.empty:
        return go.Figure()
    
    fig = go.Figure()
    
    fig.add_trace(go.Histogram(
        x=sells['pnl'],
        nbinsx=20,
        marker_color='#2196F3',
        opacity=0.8
    ))
    
    fig.add_vline(x=0, line_dash="dash", line_color="white", opacity=0.7)
    fig.add_vline(x=sells['pnl'].mean(), line_dash="dot", 
                  line_color="#FFC107", opacity=0.9,
                  annotation_text="Average")
    
    fig.update_layout(
        title='P&L Distribution',
        xaxis_title='P&L ($)',
        yaxis_title='Number of Trades',
        template='plotly_dark',
        showlegend=False,
        height=350
    )
    
    return fig


def create_weekday_chart(weekday_df):
    """Create performance by day of week chart."""
    if weekday_df.empty:
        return go.Figure()
    
    colors = ['#00C853' if x >= 0 else '#FF5252' for x in weekday_df['total_pnl']]
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=weekday_df['weekday'],
        y=weekday_df['total_pnl'],
        marker_color=colors,
        text=[f"${x:,.0f}" for x in weekday_df['total_pnl']],
        textposition='outside'
    ))
    
    fig.update_layout(
        title='P&L by Day of Week',
        xaxis_title='Day',
        yaxis_title='Total P&L ($)',
        template='plotly_dark',
        showlegend=False,
        height=350
    )
    
    return fig


def create_trade_scatter(df):
    """Create scatter plot of individual trades."""
    if df.empty or 'pnl' not in df.columns:
        return go.Figure()
    
    sells = df[df['side'] == 'SELL'].copy()
    
    if sells.empty:
        return go.Figure()
    
    colors = ['#00C853' if x >= 0 else '#FF5252' for x in sells['pnl']]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=sells['date'],
        y=sells['pnl'],
        mode='markers',
        marker=dict(
            size=10,
            color=colors,
            line=dict(width=1, color='white')
        ),
        text=sells['symbol'],
        hovertemplate='<b>%{text}</b><br>Date: %{x}<br>P&L: $%{y:,.2f}<extra></extra>'
    ))
    
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    
    fig.update_layout(
        title='Individual Trade Results',
        xaxis_title='Date',
        yaxis_title='P&L ($)',
        template='plotly_dark',
        showlegend=False,
        height=400
    )
    
    return fig


def create_drawdown_chart(dd_df):
    """Create drawdown chart."""
    if dd_df.empty:
        return go.Figure()
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=dd_df['date'],
        y=dd_df['drawdown'],
        mode='lines',
        name='Drawdown',
        line=dict(color='#FF5252', width=2),
        fill='tozeroy',
        fillcolor='rgba(255, 82, 82, 0.2)'
    ))
    
    fig.update_layout(
        title='Drawdown',
        xaxis_title='Date',
        yaxis_title='Drawdown ($)',
        template='plotly_dark',
        showlegend=False,
        height=300
    )
    
    return fig
