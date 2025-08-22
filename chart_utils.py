# Chart creation utilities for the Production Chamber CD Variation Dashboard

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from typing import List, Optional, Dict, Any
from config import config
from ui_components import get_chart_theme, get_chart_colors

def create_time_series_chart(
    data: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: str,
    title: str,
    limits: List[float],
    hover_data: Optional[List[str]] = None,
    category_orders: Optional[Dict[str, List]] = None
) -> go.Figure:
    """Create a time series line chart with control limits"""
    
    if data.empty:
        return create_empty_chart("No data available")
    
    # Create the figure
    fig = px.line(
        data,
        x=x_col,
        y=y_col,
        color=color_col,
        color_discrete_sequence=get_chart_colors(),
        line_shape="hv",
        hover_data=hover_data or [],
        markers=True,
        title=title,
        template=get_chart_theme(),
        category_orders=category_orders or {}
    )
    
    # Update traces to show only markers
    fig.update_traces(mode="markers")
    
    # Add control limits
    add_control_limits(fig, limits)
    
    # Update layout
    fig.update_layout(
        xaxis_title=x_col,
        yaxis_title=y_col,
        hovermode='closest',
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )
    
    return fig

def create_box_plot(
    data: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: str,
    title: str,
    limits: List[float],
    hover_data: Optional[List[str]] = None,
    category_orders: Optional[Dict[str, List]] = None
) -> go.Figure:
    """Create a box plot with control limits"""
    
    if data.empty:
        return create_empty_chart("No data available")
    
    # Create the figure
    fig = px.box(
        data,
        x=x_col,
        y=y_col,
        color=color_col,
        notched=True,
        template=get_chart_theme(),
        hover_data=hover_data or [],
        category_orders=category_orders or {},
        title=title
    )
    
    # Add control limits
    add_control_limits(fig, limits)
    
    # Update layout
    fig.update_layout(
        xaxis_title=x_col,
        yaxis_title=y_col,
        hovermode='closest'
    )
    
    return fig

def create_wafer_map_chart(
    data: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: str,
    title: str,
    limits: List[float],
    hover_data: Optional[List[str]] = None,
    add_trend_lines: bool = False
) -> go.Figure:
    """Create a wafer map style chart showing variation across wafer coordinates"""
    
    if data.empty:
        return create_empty_chart("No data available")
    
    # Sort data for proper line connection
    sorted_data = data.sort_values(by=x_col)
    
    # Get unique categories for color ordering
    unique_categories = sorted([str(cat) for cat in data[color_col].unique() if cat is not None])
    
    # Create the figure
    fig = px.line(
        sorted_data,
        x=x_col,
        y=y_col,
        color=color_col,
        color_discrete_sequence=get_chart_colors(),
        line_shape="hv",
        hover_data=hover_data or [],
        markers=True,
        title=title,
        template=get_chart_theme(),
        category_orders={color_col: unique_categories}
    )
    
    # Update traces to show only markers
    fig.update_traces(mode="markers")
    
    # Add trend lines if requested
    if add_trend_lines:
        add_trend_lines_to_chart(fig, sorted_data, x_col, y_col, color_col, unique_categories)
    
    # Add control limits
    add_control_limits(fig, limits)
    
    # Update layout
    fig.update_layout(
        xaxis_title=f"{x_col} Position",
        yaxis_title=y_col,
        hovermode='closest'
    )
    
    return fig

def add_trend_lines_to_chart(
    fig: go.Figure,
    data: pd.DataFrame,
    x_col: str,
    y_col: str,
    color_col: str,
    categories: List[str]
) -> None:
    """Add trend lines connecting means at each position"""
    
    colors = get_chart_colors()
    
    for i, category in enumerate(categories):
        category_data = data[data[color_col] == category]
        if len(category_data) > 0:
            # Calculate mean at each x position
            means = category_data.groupby(x_col)[y_col].mean().reset_index()
            means = means.sort_values(x_col)
            
            # Add trend line
            fig.add_trace(go.Scatter(
                x=means[x_col],
                y=means[y_col],
                mode='lines',
                name=f'Trend {category}',
                line=dict(
                    color=colors[i % len(colors)],
                    dash='dot',
                    width=3
                ),
                showlegend=False
            ))

def add_control_limits(fig: go.Figure, limits: List[float]) -> None:
    """Add control limit lines to a chart"""
    
    if len(limits) >= 2:
        lcl, ucl = limits[0], limits[1]
        
        # Add control limit lines
        fig.add_hline(
            y=lcl,
            line_width=2,
            line_dash="dash",
            line_color="red",
            annotation_text="LCL"
        )
        fig.add_hline(
            y=ucl,
            line_width=2,
            line_dash="dash",
            line_color="red",
            annotation_text="UCL"
        )
        
        # Add warning lines (2% beyond limits)
        fig.add_hline(
            y=lcl - 0.02 * abs(lcl),
            line_width=1,
            line_dash="solid",
            line_color="orange",
            opacity=0.7
        )
        fig.add_hline(
            y=ucl + 0.02 * abs(ucl),
            line_width=1,
            line_dash="solid",
            line_color="orange",
            opacity=0.7
        )

def create_empty_chart(message: str = "No data to display") -> go.Figure:
    """Create an empty chart with a message"""
    
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        xanchor='center',
        yanchor='middle',
        showarrow=False,
        font=dict(size=16)
    )
    fig.update_layout(
        template=get_chart_theme(),
        showlegend=False,
        xaxis={'visible': False},
        yaxis={'visible': False}
    )
    
    return fig

def filter_wafer_data_by_position(
    data: pd.DataFrame,
    position_col: str,
    tolerance: int = 1
) -> pd.DataFrame:
    """Filter data to include only positions within tolerance of median"""
    
    if data.empty:
        return data
    
    median_position = data[position_col].median()
    return data[
        (data[position_col] >= median_position - tolerance) &
        (data[position_col] <= median_position + tolerance)
    ]

def get_chart_title_info(data: pd.DataFrame) -> str:
    """Generate chart title with layer, resist, and operation info"""
    
    if data.empty:
        return "No Data"
    
    try:
        layer = data['LAYER'].iloc[0]
        resist = str(data['RESIST'].iloc[0])
        opn = str(data['OPN'].iloc[0])
        structure = data['STRUCTURE'].iloc[0]
        return f"{layer} ({resist}/{opn}) {structure}"
    except (KeyError, IndexError):
        return "Process Data"

def create_summary_statistics_table(
    data: pd.DataFrame,
    group_cols: List[str],
    value_col: str
) -> pd.DataFrame:
    """Create summary statistics table"""
    
    if data.empty:
        return pd.DataFrame()
    
    summary = data.groupby(group_cols).agg({
        value_col: ['count', 'mean', 'std']
    }).reset_index()
    
    # Flatten column names
    summary.columns = [
        '_'.join(col).strip('_') if col[1] else col[0] 
        for col in summary.columns.values
    ]
    
    # Format numeric columns
    numeric_cols = [col for col in summary.columns if 'mean' in col or 'std' in col]
    for col in numeric_cols:
        summary[col] = summary[col].round(1)
    
    return summary

def calculate_process_capability(
    data: pd.DataFrame,
    value_col: str,
    ucl: float,
    lcl: float
) -> Dict[str, float]:
    """Calculate process capability indices"""
    
    if data.empty or value_col not in data.columns:
        return {}
    
    values = data[value_col].dropna()
    if len(values) < 2:
        return {}
    
    mean = values.mean()
    std = values.std()
    
    if std == 0:
        return {'mean': mean, 'std': std}
    
    # Calculate capability indices
    cp = (ucl - lcl) / (6 * std)
    cpk_upper = (ucl - mean) / (3 * std)
    cpk_lower = (mean - lcl) / (3 * std)
    cpk = min(cpk_upper, cpk_lower)
    
    return {
        'mean': round(mean, 2),
        'std': round(std, 2),
        'cp': round(cp, 2),
        'cpk': round(cpk, 2),
        'cpk_upper': round(cpk_upper, 2),
        'cpk_lower': round(cpk_lower, 2)
    }
