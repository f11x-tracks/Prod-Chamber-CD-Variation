# Improved Production Chamber CD Variation Dashboard
# This is a comprehensive Dash application for analyzing production chamber variation data

import dash
import dash_bootstrap_components as dbc
from dash import dcc, html, Input, Output, State, callback_context
import pandas as pd
import numpy as np
import logging
from typing import List, Dict, Any, Optional

# Import custom modules
from config import config
from data_utils import data_processor
from ui_components import (
    create_title, create_date_picker, create_tech_layer_dropdown,
    create_mp_radio, create_limit_slider, create_tool_checklist,
    create_chamber_radio, create_summary_table, create_lot_list_table,
    create_chart_placeholder, create_export_button, create_data_info_card,
    create_loading_spinner, create_alert_placeholder
)
from chart_utils import (
    create_time_series_chart, create_box_plot, create_wafer_map_chart,
    filter_wafer_data_by_position, get_chart_title_info,
    create_summary_statistics_table, calculate_process_capability
)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DashboardApp:
    """Main dashboard application class"""
    
    def __init__(self):
        self.app = None
        self.data_loaded = False
        self.initialize_app()
    
    def initialize_app(self):
        """Initialize the Dash application"""
        logger.info("Initializing dashboard application...")
        
        # Create Dash app with Bootstrap theme
        self.app = dash.Dash(
            __name__,
            external_stylesheets=[getattr(dbc.themes, config.ui.theme)],
            suppress_callback_exceptions=True
        )
        
        # Load and process data
        self.load_data()
        
        # Setup layout
        self.setup_layout()
        
        # Register callbacks
        self.register_callbacks()
        
        logger.info("Dashboard application initialized successfully")
    
    def load_data(self):
        """Load and process data"""
        try:
            logger.info("Loading data...")
            
            # Try database first, fallback to CSV
            if not data_processor.load_data_from_database():
                logger.info("Database connection failed, trying CSV files...")
                if not data_processor.load_data_from_csv():
                    logger.error("Failed to load data from both database and CSV files")
                    return
            
            # Process all data
            data_processor.process_limits_data()
            data_processor.process_cd_data()
            data_processor.process_chamber_data()
            data_processor.combine_data()
            
            # Export processed data
            data_processor.export_data()
            
            self.data_loaded = True
            logger.info("Data loaded and processed successfully")
            
            # Print data summary
            summary = data_processor.get_data_summary()
            logger.info(f"Data summary: {summary}")
            
        except Exception as e:
            logger.error(f"Error loading data: {e}")
            self.data_loaded = False
    
    def setup_layout(self):
        """Setup the dashboard layout"""
        self.app.layout = dbc.Container([
            # Header
            dbc.Row([
                dbc.Col([
                    create_title(),
                    create_alert_placeholder()
                ], width=12)
            ], className="mb-4"),
            
            # Control Panel
            dbc.Row([
                dbc.Col(create_date_picker(), width=3),
                dbc.Col(create_tech_layer_dropdown(), width=3),
                dbc.Col(create_mp_radio(), width=3),
                dbc.Col(create_data_info_card(), width=3)
            ], className="mb-3"),
            
            # Limit Slider
            dbc.Row([
                dbc.Col(create_limit_slider(), width=12)
            ], className="mb-3"),
            
            # Tool and Chamber Selection
            dbc.Row([
                dbc.Col(create_tool_checklist(), width=6),
                dbc.Col(create_chamber_radio(), width=6)
            ], className="mb-3"),
            
            # Main Charts Row 1
            dbc.Row([
                dbc.Col(create_chart_placeholder('line-chart1', 'Time Series - CD by Tool'), width=6),
                dbc.Col(create_chart_placeholder('box-plot1', 'Box Plot - CD Distribution'), width=6)
            ], className="mb-3"),
            
            # Main Charts Row 2
            dbc.Row([
                dbc.Col(create_chart_placeholder('line-chart2', 'Time Series - CD by Chamber'), width=6),
                dbc.Col(create_chart_placeholder('line_chartXcol', 'Wafer Map - X Direction'), width=3),
                dbc.Col(create_chart_placeholder('line_chartYrow', 'Wafer Map - Y Direction'), width=3)
            ], className="mb-3"),
            
            # Lot Selection Table
            dbc.Row([
                dbc.Col(create_lot_list_table(), width=12)
            ], className="mb-3"),
            
            # Selected Lots Analysis
            dbc.Row([
                dbc.Col(create_chart_placeholder('boxplot_lot', 'Selected Lots - Distribution'), width=6),
                dbc.Col(create_chart_placeholder('line_chartXcol_lot', 'Selected Lots - X Direction'), width=3),
                dbc.Col(create_chart_placeholder('line_chartYrow_lot', 'Selected Lots - Y Direction'), width=3)
            ], className="mb-3"),
            
            # Tool Analysis for Selected Lots
            dbc.Row([
                dbc.Col(create_summary_table(), width=4),
                dbc.Col(create_chart_placeholder('line_chartXcol_lot_tool', 'Tool Comparison - X Direction'), width=4),
                dbc.Col(create_chart_placeholder('line_chartYrow_lot_tool', 'Tool Comparison - Y Direction'), width=4)
            ], className="mb-3"),
            
            # Export Section
            dbc.Row([
                dbc.Col(create_export_button(), width=12)
            ], className="mb-3"),
            
            # Loading spinner
            create_loading_spinner()
            
        ], fluid=True)
    
    def register_callbacks(self):
        """Register all callback functions"""
        
        @self.app.callback(
            [Output('limit-slider', 'min'),
             Output('limit-slider', 'max'),
             Output('limit-slider', 'step'),
             Output('limit-slider', 'value')],
            [Input('tech_layer_dd', 'value'),
             Input('chart_MP_radio', 'value')]
        )
        def update_slider(selected_tech_layer, selected_mp):
            return self._update_slider_callback(selected_tech_layer, selected_mp)
        
        @self.app.callback(
            Output('tool_list', 'options'),
            [Input('tech_layer_dd', 'value')]
        )
        def update_tool_checklist(selected_tech_layer):
            return self._update_tool_checklist_callback(selected_tech_layer)
        
        @self.app.callback(
            Output('line-chart1', 'figure'),
            [Input('tool_list', 'value'),
             Input('date-range', 'start_date'),
             Input('date-range', 'end_date'),
             Input('limit-slider', 'value'),
             Input('tech_layer_dd', 'value'),
             Input('chart_MP_radio', 'value'),
             Input('lot_list_table', 'selected_rows')],
            [State('lot_list_table', 'data')]
        )
        def update_time_series_chart(tools, start_date, end_date, limits, tech_layer, mp, selected_rows, lot_data):
            return self._update_time_series_chart_callback(tools, start_date, end_date, limits, tech_layer, mp, selected_rows, lot_data)
        
        @self.app.callback(
            Output('box-plot1', 'figure'),
            [Input('date-range', 'start_date'),
             Input('date-range', 'end_date'),
             Input('chamber', 'value'),
             Input('limit-slider', 'value'),
             Input('tech_layer_dd', 'value'),
             Input('chart_MP_radio', 'value'),
             Input('lot_list_table', 'selected_rows')],
            [State('lot_list_table', 'data')]
        )
        def update_box_plot(start_date, end_date, chamber, limits, tech_layer, mp, selected_rows, lot_data):
            return self._update_box_plot_callback(start_date, end_date, chamber, limits, tech_layer, mp, selected_rows, lot_data)
        
        @self.app.callback(
            Output('line-chart2', 'figure'),
            [Input('tool_list', 'value'),
             Input('date-range', 'start_date'),
             Input('date-range', 'end_date'),
             Input('chamber', 'value'),
             Input('limit-slider', 'value'),
             Input('tech_layer_dd', 'value'),
             Input('chart_MP_radio', 'value'),
             Input('lot_list_table', 'selected_rows')],
            [State('lot_list_table', 'data')]
        )
        def update_chamber_chart(tools, start_date, end_date, chamber, limits, tech_layer, mp, selected_rows, lot_data):
            return self._update_chamber_chart_callback(tools, start_date, end_date, chamber, limits, tech_layer, mp, selected_rows, lot_data)
        
        @self.app.callback(
            Output('line_chartXcol', 'figure'),
            [Input('tool_list', 'value'),
             Input('date-range', 'start_date'),
             Input('date-range', 'end_date'),
             Input('chamber', 'value'),
             Input('limit-slider', 'value'),
             Input('tech_layer_dd', 'value'),
             Input('chart_MP_radio', 'value'),
             Input('lot_list_table', 'selected_rows')],
            [State('lot_list_table', 'data')]
        )
        def update_x_col_chart(tools, start_date, end_date, chamber, limits, tech_layer, mp, selected_rows, lot_data):
            return self._update_x_col_chart_callback(tools, start_date, end_date, chamber, limits, tech_layer, mp, selected_rows, lot_data)
        
        @self.app.callback(
            Output('line_chartYrow', 'figure'),
            [Input('tool_list', 'value'),
             Input('date-range', 'start_date'),
             Input('date-range', 'end_date'),
             Input('chamber', 'value'),
             Input('limit-slider', 'value'),
             Input('tech_layer_dd', 'value'),
             Input('chart_MP_radio', 'value'),
             Input('lot_list_table', 'selected_rows')],
            [State('lot_list_table', 'data')]
        )
        def update_y_row_chart(tools, start_date, end_date, chamber, limits, tech_layer, mp, selected_rows, lot_data):
            return self._update_y_row_chart_callback(tools, start_date, end_date, chamber, limits, tech_layer, mp, selected_rows, lot_data)
        
        @self.app.callback(
            Output('lot_list_table', 'data'),
            [Input('date-range', 'start_date'),
             Input('date-range', 'end_date'),
             Input('tech_layer_dd', 'value'),
             Input('chart_MP_radio', 'value')]
        )
        def update_lot_table(start_date, end_date, tech_layer, mp):
            return self._update_lot_table_callback(start_date, end_date, tech_layer, mp)
        
        @self.app.callback(
            Output('lot_list_table', 'selected_rows'),
            [Input('unselect-button', 'n_clicks')]
        )
        def unselect_all_lots(n_clicks):
            if n_clicks:
                return []
            return dash.no_update
        
        @self.app.callback(
            Output('summary-table', 'data'),
            [Input('date-range', 'start_date'),
             Input('date-range', 'end_date'),
             Input('tech_layer_dd', 'value'),
             Input('chart_MP_radio', 'value'),
             Input('chamber', 'value'),
             Input('lot_list_table', 'selected_rows')],
            [State('summary-table', 'data'),
             State('lot_list_table', 'data')]
        )
        def update_summary_table(start_date, end_date, tech_layer, mp, chamber, selected_rows, table_data, lot_data):
            return self._update_summary_table_callback(start_date, end_date, tech_layer, mp, chamber, selected_rows, table_data, lot_data)
        
        # Add callbacks for lot-specific charts...
        # (Similar pattern as above for the remaining charts)
        
        @self.app.callback(
            Output('export-status', 'children'),
            [Input('export-button', 'n_clicks')]
        )
        def export_data(n_clicks):
            if n_clicks:
                try:
                    data_processor.export_data('dashboard_export.xlsx')
                    return dbc.Alert("Data exported successfully!", color="success", dismissable=True)
                except Exception as e:
                    return dbc.Alert(f"Export failed: {str(e)}", color="danger", dismissable=True)
            return ""
    
    def _filter_data(self, start_date, end_date, tech_layer, mp, selected_lots=None):
        """Helper method to filter data based on common criteria"""
        if not self.data_loaded or data_processor.df_combined is None:
            return pd.DataFrame()
        
        query_parts = [
            f"DATE >= '{start_date}'",
            f"DATE <= '{end_date}'",
            f"TECH_LAYER == '{tech_layer}'",
            f"MP == '{mp}'"
        ]
        
        if selected_lots:
            lot_list = "', '".join(selected_lots)
            query_parts.append(f"LOT in ['{lot_list}']")
        
        query = " and ".join(query_parts)
        
        try:
            return data_processor.df_combined.query(query)
        except Exception as e:
            logger.error(f"Error filtering data: {e}")
            return pd.DataFrame()
    
    def _get_selected_lots(self, selected_rows, lot_data):
        """Extract selected lot numbers from lot table selection"""
        if not selected_rows or not lot_data:
            return None
        
        try:
            selected_lots = [lot_data[i]['LOT'] for i in selected_rows if i < len(lot_data)]
            return selected_lots if selected_lots else None
        except Exception as e:
            logger.error(f"Error extracting selected lots: {e}")
            return None
    
    def _update_slider_callback(self, selected_tech_layer, selected_mp):
        """Update limit slider based on selected tech layer and MP"""
        try:
            filtered_df = data_processor.df_combined[
                (data_processor.df_combined['TECH_LAYER'] == selected_tech_layer) &
                (data_processor.df_combined['MP'] == selected_mp)
            ]
            
            if filtered_df.empty:
                return 100, 200, 10, [110, 190]
            
            lcl = filtered_df['LCL'].iloc[0]
            ucl = filtered_df['UCL'].iloc[0]
            
            # Handle NaN values
            if pd.isna(lcl) or pd.isna(ucl):
                return 100, 200, 10, [110, 190]
            
            lower_limit = max(0, lcl - (0.1 * abs(lcl)))
            upper_limit = ucl + (0.1 * abs(ucl))
            step = max(0.1, round((upper_limit - lower_limit) / 40, 1))
            
            return lower_limit, upper_limit, step, [lcl, ucl]
            
        except Exception as e:
            logger.error(f"Error updating slider: {e}")
            return 100, 200, 10, [110, 190]
    
    def _update_tool_checklist_callback(self, selected_tech_layer):
        """Update tool checklist based on selected tech layer"""
        try:
            tool_list = data_processor.tech_layer_dict.get(selected_tech_layer, [])
            return [{'label': tool, 'value': tool} for tool in (tool_list[0] if tool_list else [])]
        except Exception as e:
            logger.error(f"Error updating tool checklist: {e}")
            return []
    
    def _update_time_series_chart_callback(self, tools, start_date, end_date, limits, tech_layer, mp, selected_rows=None, lot_data=None):
        """Update main time series chart"""
        try:
            selected_lots = self._get_selected_lots(selected_rows, lot_data)
            filtered_data = self._filter_data(start_date, end_date, tech_layer, mp, selected_lots)
            
            if filtered_data.empty or not tools:
                return create_time_series_chart(pd.DataFrame(), 'DATETIME', 'CD', 'Tool', 'No Data', limits)
            
            # Filter by selected tools
            tool_filtered = filtered_data[filtered_data['Tool'].isin(tools)]
            
            title = get_chart_title_info(tool_filtered)
            hover_data = ['LOT', 'WFR', 'RESIST_RCP', 'PRODUCT', 'RETICLE', 'X-Y']
            
            return create_time_series_chart(
                tool_filtered, 'DATETIME', 'CD', 'Tool', title, limits, hover_data
            )
            
        except Exception as e:
            logger.error(f"Error updating time series chart: {e}")
            return create_time_series_chart(pd.DataFrame(), 'DATETIME', 'CD', 'Tool', 'Error', limits)
    
    def _update_box_plot_callback(self, start_date, end_date, chamber, limits, tech_layer, mp, selected_rows=None, lot_data=None):
        """Update box plot chart"""
        try:
            selected_lots = self._get_selected_lots(selected_rows, lot_data)
            filtered_data = self._filter_data(start_date, end_date, tech_layer, mp, selected_lots)
            
            if filtered_data.empty:
                return create_box_plot(pd.DataFrame(), 'Tool', 'CD', chamber, 'No Data', limits)
            
            title = get_chart_title_info(filtered_data)
            hover_data = ['LOT', 'WFR', 'RESIST_RCP']
            
            return create_box_plot(
                filtered_data, 'Tool', 'CD', chamber, title, limits, hover_data
            )
            
        except Exception as e:
            logger.error(f"Error updating box plot: {e}")
            return create_box_plot(pd.DataFrame(), 'Tool', 'CD', chamber, 'Error', limits)
    
    def _update_chamber_chart_callback(self, tools, start_date, end_date, chamber, limits, tech_layer, mp, selected_rows=None, lot_data=None):
        """Update chamber comparison chart"""
        try:
            selected_lots = self._get_selected_lots(selected_rows, lot_data)
            filtered_data = self._filter_data(start_date, end_date, tech_layer, mp, selected_lots)
            
            if filtered_data.empty or not tools:
                return create_time_series_chart(pd.DataFrame(), 'DATETIME', 'CD', chamber, 'No Data', limits)
            
            # Filter by selected tools
            tool_filtered = filtered_data[filtered_data['Tool'].isin(tools)]
            
            title = get_chart_title_info(tool_filtered)
            hover_data = ['LOT', 'WFR', 'RESIST_RCP', 'X-Y']
            
            return create_time_series_chart(
                tool_filtered, 'DATETIME', 'CD', chamber, title, limits, hover_data
            )
            
        except Exception as e:
            logger.error(f"Error updating chamber chart: {e}")
            return create_time_series_chart(pd.DataFrame(), 'DATETIME', 'CD', chamber, 'Error', limits)
    
    def _update_x_col_chart_callback(self, tools, start_date, end_date, chamber, limits, tech_layer, mp, selected_rows=None, lot_data=None):
        """Update X-column wafer map chart"""
        try:
            selected_lots = self._get_selected_lots(selected_rows, lot_data)
            filtered_data = self._filter_data(start_date, end_date, tech_layer, mp, selected_lots)
            
            if filtered_data.empty or not tools:
                return create_wafer_map_chart(pd.DataFrame(), 'X-COL', 'CD', chamber, 'No Data', limits)
            
            # Filter by tools and Y-ROW position
            tool_filtered = filtered_data[filtered_data['Tool'].isin(tools)]
            position_filtered = filter_wafer_data_by_position(tool_filtered, 'Y-ROW')
            
            return create_wafer_map_chart(
                position_filtered, 'X-COL', 'CD', chamber, 'Across Lots', limits, ['LOT', 'WFR']
            )
            
        except Exception as e:
            logger.error(f"Error updating X-col chart: {e}")
            return create_wafer_map_chart(pd.DataFrame(), 'X-COL', 'CD', chamber, 'Error', limits)
    
    def _update_y_row_chart_callback(self, tools, start_date, end_date, chamber, limits, tech_layer, mp, selected_rows=None, lot_data=None):
        """Update Y-row wafer map chart"""
        try:
            selected_lots = self._get_selected_lots(selected_rows, lot_data)
            filtered_data = self._filter_data(start_date, end_date, tech_layer, mp, selected_lots)
            
            if filtered_data.empty or not tools:
                return create_wafer_map_chart(pd.DataFrame(), 'Y-ROW', 'CD', chamber, 'No Data', limits)
            
            # Filter by tools and X-COL position
            tool_filtered = filtered_data[filtered_data['Tool'].isin(tools)]
            position_filtered = filter_wafer_data_by_position(tool_filtered, 'X-COL')
            
            return create_wafer_map_chart(
                position_filtered, 'Y-ROW', 'CD', chamber, 'Across Wafer', limits, ['LOT', 'WFR']
            )
            
        except Exception as e:
            logger.error(f"Error updating Y-row chart: {e}")
            return create_wafer_map_chart(pd.DataFrame(), 'Y-ROW', 'CD', chamber, 'Error', limits)
    
    def _update_lot_table_callback(self, start_date, end_date, tech_layer, mp):
        """Update lot selection table"""
        try:
            if data_processor.df_lot_summary is None or data_processor.df_lot_summary.empty:
                return []
            
            # Check if required columns exist
            required_columns = ['DATE', 'TECH_LAYER', 'MP']
            available_columns = list(data_processor.df_lot_summary.columns)
            logger.info(f"Available columns in lot summary: {available_columns}")
            
            missing_columns = [col for col in required_columns if col not in available_columns]
            if missing_columns:
                logger.warning(f"Missing columns for lot table filtering: {missing_columns}")
                return data_processor.df_lot_summary.to_dict('records')
            
            # Build query dynamically
            query_parts = []
            if 'DATE' in available_columns:
                query_parts.append(f"DATE >= '{start_date}' and DATE <= '{end_date}'")
            if 'TECH_LAYER' in available_columns:
                query_parts.append(f"TECH_LAYER == '{tech_layer}'")
            if 'MP' in available_columns:
                query_parts.append(f"MP == '{mp}'")
            
            if query_parts:
                query = " and ".join(query_parts)
                filtered_data = data_processor.df_lot_summary.query(query)
            else:
                filtered_data = data_processor.df_lot_summary
            
            return filtered_data.to_dict('records')
            
        except Exception as e:
            logger.error(f"Error updating lot table: {e}")
            logger.error(f"Available columns: {list(data_processor.df_lot_summary.columns) if data_processor.df_lot_summary is not None else 'None'}")
            return []
    
    def _update_summary_table_callback(self, start_date, end_date, tech_layer, mp, chamber, selected_rows, table_data, lot_data):
        """Update summary statistics table"""
        try:
            # Get selected lots if any
            selected_lots = None
            if selected_rows and lot_data:
                selected_lots = [lot_data[i]['LOT'] for i in selected_rows if i < len(lot_data)]
            
            filtered_data = self._filter_data(start_date, end_date, tech_layer, mp, selected_lots)
            
            if filtered_data.empty:
                return table_data
            
            # Group by Tool and chamber
            summary_stats = filtered_data.groupby(['Tool', chamber]).agg({
                'CD': ['count', 'mean', 'std']
            }).reset_index()
            
            # Flatten column names
            summary_stats.columns = ['Tool', 'Chamber', 'Count', 'Mean', 'Std']
            summary_stats['Mean'] = summary_stats['Mean'].round(1)
            summary_stats['Std'] = summary_stats['Std'].round(1)
            
            # Update table data
            for i, row in enumerate(table_data):
                if i < len(summary_stats):
                    row.update({
                        'tool': summary_stats.iloc[i]['Tool'],
                        'chamber': summary_stats.iloc[i]['Chamber'],
                        'count': summary_stats.iloc[i]['Count'],
                        'mean': summary_stats.iloc[i]['Mean'],
                        'sigma': summary_stats.iloc[i]['Std']
                    })
                else:
                    row.update({'tool': '', 'chamber': '', 'count': '', 'mean': '', 'sigma': ''})
            
            return table_data
            
        except Exception as e:
            logger.error(f"Error updating summary table: {e}")
            return table_data
    
    def run(self, debug=None, host=None, port=None):
        """Run the dashboard application"""
        debug = debug if debug is not None else config.debug
        host = host if host is not None else config.host
        port = port if port is not None else config.port
        
        if not self.data_loaded:
            logger.warning("Running dashboard without data loaded")
        
        logger.info(f"Starting dashboard server on {host}:{port}")
        self.app.run(debug=debug, host=host, port=port)

# Create and run the application
if __name__ == '__main__':
    dashboard = DashboardApp()
    dashboard.run()
