# UI components for the Production Chamber CD Variation Dashboard

import dash
import dash_bootstrap_components as dbc
from dash import dcc, html, dash_table as dt
import plotly.io as pio
from config import config
from data_utils import data_processor

def create_title():
    """Create application title"""
    return html.H1("PRODUCTION CHAMBER CD VARIATION DASHBOARD", 
                   style={'font-size': '20px', 'text-align': 'center', 'margin-bottom': '20px'})

def create_date_picker():
    """Create date range picker component"""
    if data_processor.df_combined is not None and not data_processor.df_combined.empty:
        min_date = data_processor.df_combined['DATE'].min().date()
        max_date = data_processor.df_combined['DATE'].max().date()
        start_date = min_date
        end_date = max_date
    else:
        import datetime
        today = datetime.date.today()
        min_date = today - datetime.timedelta(days=30)
        max_date = today
        start_date = min_date
        end_date = max_date
    
    return html.Div([
        html.Label("Date Range:", style={'font-weight': 'bold'}),
        dcc.DatePickerRange(
            id="date-range",
            min_date_allowed=min_date,
            max_date_allowed=max_date,
            start_date=start_date,
            end_date=end_date,
            style={'margin-left': '10px'}
        )
    ])

def create_tech_layer_dropdown():
    """Create technology layer dropdown"""
    options = [{'label': value, 'value': value} for value in data_processor.unique_tech_layer]
    default_value = config.ui.default_tech_layer if config.ui.default_tech_layer in data_processor.unique_tech_layer else (options[0]['value'] if options else None)
    
    return html.Div([
        html.Label("Technology/Layer:", style={'font-weight': 'bold'}),
        dcc.Dropdown(
            id='tech_layer_dd',
            options=options,
            value=default_value,
            style={'margin-left': '10px'}
        )
    ])

def create_mp_radio():
    """Create measurement point radio buttons"""
    return html.Div([
        html.Label("Measurement Point:", style={'font-weight': 'bold'}),
        dcc.RadioItems(
            id='chart_MP_radio',
            options=[{'value': x, 'label': x} for x in ['MP1', 'MP2', 'MP3', 'MP4', 'MP5']],
            value=config.ui.default_mp,
            labelStyle={'display': 'inline-block', 'margin-right': '15px'},
            style={'margin-left': '10px'}
        )
    ])

def create_limit_slider():
    """Create control limit range slider"""
    return html.Div([
        html.Label("Control Limits:", style={'font-weight': 'bold'}),
        dcc.RangeSlider(
            id='limit-slider',
            min=100,
            max=200,
            step=10,
            value=[110, 190],
            tooltip={"placement": "bottom", "always_visible": False},
            marks={i: str(i) for i in range(100, 201, 20)}
        )
    ])

def create_tool_checklist():
    """Create tool selection checklist"""
    return html.Div([
        html.Label("Select Tools:", style={'font-weight': 'bold'}),
        dcc.Checklist(
            id="tool_list",
            options=[],
            value=[],
            inline=True,
            style={'margin-left': '10px'}
        )
    ])

def create_chamber_radio():
    """Create chamber selection radio buttons"""
    chamber_options = [f'{stage}-CH' for stage in config.data.chamber_list + [f'BAKE{i}' for i in range(1, config.data.bake_chambers + 1)]]
    
    return html.Div([
        html.Label("Chamber Type:", style={'font-weight': 'bold'}),
        dcc.RadioItems(
            id='chamber',
            options=[{'value': x, 'label': x[:-3]} for x in chamber_options],
            value=config.ui.default_chamber,
            labelStyle={'display': 'inline-block', 'margin-right': '15px'},
            style={'margin-left': '10px'}
        )
    ])

def create_summary_table():
    """Create summary data table"""
    return html.Div([
        html.H4("Summary Statistics", style={'text-align': 'center'}),
        dt.DataTable(
            id='summary-table',
            columns=[
                {'name': 'No', 'id': 'no_rows'},
                {'name': 'Tool', 'id': 'tool'},
                {'name': 'Chamber', 'id': 'chamber'},
                {'name': 'Count', 'id': 'count'},
                {'name': 'Mean', 'id': 'mean'},
                {'name': 'Sigma', 'id': 'sigma'}
            ],
            data=[{'no_rows': i} for i in range(1, config.data.max_table_rows + 1)],
            sort_action='native',
            sort_mode='multi',
            editable=False,
            style_cell={'textAlign': 'center', 'fontSize': f'{config.ui.table_font_size}px'},
            style_header={'fontWeight': 'bold', 'backgroundColor': 'lightgray'},
            style_data_conditional=[
                {
                    'if': {'row_index': 'odd'},
                    'backgroundColor': 'rgb(248, 248, 248)'
                }
            ]
        )
    ])

def create_lot_list_table():
    """Create lot selection table"""
    if data_processor.df_lot_summary is not None and not data_processor.df_lot_summary.empty:
        columns = [{'name': col, 'id': col} for col in data_processor.df_lot_summary.columns]
        data = data_processor.df_lot_summary.to_dict('records')
    else:
        # Default columns if no data is available
        columns = [
            {'name': 'LOT', 'id': 'LOT'},
            {'name': 'LAYER', 'id': 'LAYER'},
            {'name': 'MP', 'id': 'MP'},
            {'name': 'Tool', 'id': 'Tool'},
            {'name': 'CD_mean', 'id': 'CD_mean'},
            {'name': 'CD_std', 'id': 'CD_std'},
            {'name': 'DATE', 'id': 'DATE'}
        ]
        data = []
    
    return html.Div([
        html.Div([
            html.H4("Lot Selection", style={'display': 'inline-block', 'margin-right': '20px'}),
            html.Button("Unselect All", id="unselect-button", className="btn btn-secondary btn-sm")
        ], style={'display': 'flex', 'align-items': 'center', 'margin-bottom': '10px'}),
        
        dt.DataTable(
            id='lot_list_table',
            columns=columns,
            data=data,
            style_table={'height': '200px', 'overflowX': 'auto', 'overflowY': 'auto'},
            row_selectable='multi',
            fixed_rows={'headers': True, 'data': 0},
            sort_action='native',
            sort_mode='multi',
            filter_action='native',
            style_cell={'textAlign': 'center', 'fontSize': f'{config.ui.table_font_size}px'},
            style_header={'fontWeight': 'bold', 'backgroundColor': 'lightblue'},
            tooltip_header={col['id']: {'value': col['name'], 'type': 'markdown'} for col in columns}
        )
    ])

def create_chart_placeholder(chart_id: str, title: str = ""):
    """Create a placeholder for charts"""
    return html.Div([
        html.H5(title, style={'text-align': 'center'}) if title else "",
        dcc.Graph(figure={}, id=chart_id)
    ])

def create_export_button():
    """Create data export button"""
    return html.Div([
        html.Button(
            "Export Data to Excel",
            id="export-button",
            className="btn btn-primary",
            style={'margin': '10px'}
        ),
        html.Div(id="export-status", style={'margin': '10px'})
    ])

def create_data_info_card():
    """Create data information card"""
    summary = data_processor.get_data_summary()
    
    if summary:
        content = [
            html.H5("Data Summary", className="card-title"),
            html.P(f"Total Records: {summary.get('total_records', 'N/A')}", className="card-text"),
            html.P(f"Unique Lots: {summary.get('unique_lots', 'N/A')}", className="card-text"),
            html.P(f"Unique Tools: {summary.get('unique_tools', 'N/A')}", className="card-text"),
            html.P(f"Date Range: {summary.get('date_range', {}).get('start', 'N/A')} to {summary.get('date_range', {}).get('end', 'N/A')}", className="card-text"),
        ]
    else:
        content = [
            html.H5("Data Summary", className="card-title"),
            html.P("No data loaded", className="card-text text-warning")
        ]
    
    return dbc.Card([
        dbc.CardBody(content)
    ], style={'margin': '10px'})

def get_chart_theme():
    """Get chart theme based on configuration"""
    return pio.templates['seaborn']  # You can make this configurable

def create_loading_spinner():
    """Create loading spinner component"""
    return dcc.Loading(
        id="loading",
        type="default",
        children=html.Div(id="loading-output")
    )

def create_alert_placeholder():
    """Create placeholder for alerts"""
    return html.Div(id="alert-placeholder")

def get_chart_colors():
    """Get chart color palette"""
    return config.ui.chart_colors
