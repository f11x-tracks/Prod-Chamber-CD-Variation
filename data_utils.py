# Data processing utilities for the Production Chamber CD Variation Dashboard

import pandas as pd
import numpy as np
import logging
from typing import Tuple, Dict, Any, Optional
import warnings
from config import config

# Suppress pandas future warnings for cleaner output
warnings.filterwarnings('ignore', category=FutureWarning, module='pandas')
pd.set_option('future.no_silent_downcasting', True)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataProcessor:
    """Handles data loading, processing, and transformation"""
    
    def __init__(self):
        self.df_cd = None
        self.df_chamber = None
        self.df_limits = None
        self.df_combined = None
        self.df_lot_summary = None
        self.tech_layer_dict = {}
        self.unique_tech_layer = []
        
    def load_data_from_csv(self) -> bool:
        """Load data from CSV files as fallback"""
        try:
            logger.info("Loading data from CSV files...")
            self.df_cd = pd.read_csv('data-cd.csv')
            self.df_chamber = pd.read_csv('data-chamber.csv')
            self.df_limits = pd.read_csv('data-limits.csv')
            logger.info("Successfully loaded data from CSV files")
            return True
        except Exception as e:
            logger.error(f"Error loading CSV files: {e}")
            return False
    
    def load_data_from_database(self) -> bool:
        """Load data from database using PyUber"""
        try:
            import PyUber
            from config import SQL_QUERIES
            
            logger.info("Connecting to database...")
            conn = PyUber.connect(datasource=config.database.datasource)
            
            # Format SQL queries with configuration
            sql_cd = SQL_QUERIES['cd_data'].format(days=config.data.days_lookback)
            sql_limits = SQL_QUERIES['limits_data'].format(days=config.data.days_lookback)
            sql_chamber = SQL_QUERIES['chamber_data'].format(days=config.data.days_lookback)
            
            logger.info("Executing SQL queries...")
            self.df_cd = pd.read_sql(sql_cd, conn)
            self.df_chamber = pd.read_sql(sql_chamber, conn)
            self.df_limits = pd.read_sql(sql_limits, conn)
            
            # Save to CSV for fallback
            self.save_data_to_csv()
            
            logger.info("Successfully loaded data from database")
            return True
            
        except ImportError:
            logger.warning("PyUber not available, falling back to CSV files")
            return False
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            return False
    
    def save_data_to_csv(self):
        """Save current dataframes to CSV files"""
        try:
            if self.df_cd is not None:
                self.df_cd.to_csv('data-cd.csv', index=False)
            if self.df_chamber is not None:
                self.df_chamber.to_csv('data-chamber.csv', index=False)
            if self.df_limits is not None:
                self.df_limits.to_csv('data-limits.csv', index=False)
            logger.info("Data saved to CSV files")
        except Exception as e:
            logger.error(f"Error saving CSV files: {e}")
    
    def process_limits_data(self):
        """Process and clean limits data"""
        if self.df_limits is None:
            logger.error("Limits data not loaded")
            return
        
        try:
            logger.info("Processing limits data...")
            
            # Rename columns
            self.df_limits = self.df_limits.rename(columns={
                'PROCESS_OPERATION': 'OPN',
                'LO_CONTROL_LMT': 'LCL',
                'UP_CONTROL_LMT': 'UCL'
            })
            
            self.df_limits['OPN'] = self.df_limits['OPN'].astype(str)
            
            # Split parameter name
            self.df_limits[['LAYER', 'STRUCTURE', 'STAT']] = self.df_limits['RAW_PARAMETER_NAME'].str.split(';', expand=True)
            
            # Remove PERCENT_MEASURED
            self.df_limits = self.df_limits[self.df_limits['STAT'] != 'PERCENT_MEASURED']
            
            # Extract technology
            self.df_limits['TECH'] = self.df_limits['ROUTE'].str[:4].str[-2:]
            
            # Drop unnecessary columns
            self.df_limits = self.df_limits.drop(columns=['RAW_PARAMETER_NAME', 'PRODUCT', 'ROUTE'])
            
            # Reshape from tall to wide format
            self._reshape_limits_data()
            
            logger.info("Limits data processed successfully")
            
        except Exception as e:
            logger.error(f"Error processing limits data: {e}")
            raise
    
    def _reshape_limits_data(self):
        """Reshape limits data from tall to wide format"""
        # Create new columns
        limit_columns = ['WAFER_SIGMA_LCL', 'WAFER_SIGMA_UCL', 'WAFER_MEAN_LCL', 'WAFER_MEAN_UCL']
        for col in limit_columns:
            self.df_limits[col] = None
        
        # Move values based on STAT
        sigma_mask = self.df_limits['STAT'] == 'WAFER_SIGMA'
        mean_mask = self.df_limits['STAT'] == 'WAFER_MEAN'
        
        self.df_limits.loc[sigma_mask, 'WAFER_SIGMA_LCL'] = self.df_limits.loc[sigma_mask, 'LCL']
        self.df_limits.loc[sigma_mask, 'WAFER_SIGMA_UCL'] = self.df_limits.loc[sigma_mask, 'UCL']
        self.df_limits.loc[mean_mask, 'WAFER_MEAN_LCL'] = self.df_limits.loc[mean_mask, 'LCL']
        self.df_limits.loc[mean_mask, 'WAFER_MEAN_UCL'] = self.df_limits.loc[mean_mask, 'UCL']
        
        # Drop original columns and duplicates
        self.df_limits = self.df_limits.drop(columns=['LCL', 'UCL', 'STAT'])
        self.df_limits = self.df_limits.drop_duplicates()
        
        # Replace None with NaN
        self.df_limits.loc[:, limit_columns] = self.df_limits[limit_columns].replace({None: np.nan}).infer_objects(copy=False)
        
        # Group and aggregate
        self.df_limits = self.df_limits.groupby(['TECH', 'OPN', 'SPC_OPERATION', 'STRUCTURE']).agg({
            'WAFER_SIGMA_LCL': 'mean',
            'WAFER_SIGMA_UCL': 'mean',
            'WAFER_MEAN_LCL': 'mean',
            'WAFER_MEAN_UCL': 'mean',
            'LAYER': 'first'
        }).reset_index()
    
    def process_cd_data(self):
        """Process and clean CD measurement data"""
        if self.df_cd is None:
            logger.error("CD data not loaded")
            return
        
        try:
            logger.info("Processing CD data...")
            
            # Split parameter name
            self.df_cd[['PARAM1', 'LAYER', 'STRUCTURE', 'PARAM4']] = self.df_cd['RAW_PARAMETER_NAME'].str.split(';', expand=True)
            self.df_cd = self.df_cd.drop(columns=['RAW_PARAMETER_NAME', 'PARAM1', 'PARAM4'])
            
            # Rename columns
            self.df_cd = self.df_cd.rename(columns={
                'PROCESS_OPERATION': 'OPN',
                'RAW_WAFER3': 'WAF3',
                'ENTITY': 'Tool'
            })
            
            self.df_cd['OPN'] = self.df_cd['OPN'].astype(str)
            self.df_cd['TECH'] = self.df_cd['ROUTE'].str[:4].str[-2:]
            
            # Clean data
            self.df_cd = self.df_cd[self.df_cd['RAW_VALUE'] != 0]
            self.df_cd['RAW_VALUE'] = pd.to_numeric(self.df_cd['RAW_VALUE'], errors='coerce')
            self.df_cd = self.df_cd.dropna(subset=['RAW_VALUE'])
            
            # Sort and keep newest data (post-rework)
            self.df_cd = self.df_cd.sort_values('ENTITY_DATA_COLLECT_DATE', ascending=False)
            newest_dates = self.df_cd.groupby(['LOT', 'OPN'])['ENTITY_DATA_COLLECT_DATE'].max().reset_index()
            self.df_cd = self.df_cd.merge(newest_dates, on=['LOT', 'OPN', 'ENTITY_DATA_COLLECT_DATE'])
            
            logger.info("CD data processed successfully")
            
        except Exception as e:
            logger.error(f"Error processing CD data: {e}")
            raise
    
    def process_chamber_data(self):
        """Process and clean chamber data"""
        if self.df_chamber is None:
            logger.error("Chamber data not loaded")
            return
        
        try:
            logger.info("Processing chamber data...")
            
            # Rename columns
            self.df_chamber = self.df_chamber.rename(columns={
                'LOT1': 'LOT',
                'OPERATION1': 'OPN',
                'LOT_INTRODUCE_TXN_DATE': 'INTRO_DATE',
                'LOT_ROUTE': 'ROUTE'
            })
            
            self.df_chamber['OPN'] = self.df_chamber['OPN'].astype(str)
            self.df_chamber['TECH'] = self.df_chamber['ROUTE'].str[:4].str[-2:]
            self.df_chamber = self.df_chamber.sort_values(by=['OPN', 'LOT', 'INTRO_DATE', 'WAF3'], ascending=[True, True, True, True])
            
            # Create chamber columns
            self._create_chamber_columns()
            
            # Flatten chamber data
            self.df_chamber = self.df_chamber.groupby(['INTRO_DATE', 'OPN', 'LOT', 'WAF3'], group_keys=False).apply(self._flatten_chamber).reset_index(drop=True)
            
            # Keep newest chamber data
            newest_chamber_dates = self.df_chamber.groupby(['LOT', 'OPN', 'WAF3'])['INTRO_DATE'].max().reset_index()
            self.df_chamber = self.df_chamber.merge(newest_chamber_dates, on=['LOT', 'OPN', 'WAF3', 'INTRO_DATE'])
            
            # Process recipe data
            self._process_recipe_data()
            
            logger.info("Chamber data processed successfully")
            
        except Exception as e:
            logger.error(f"Error processing chamber data: {e}")
            raise
    
    def _create_chamber_columns(self):
        """Create chamber columns for wide format"""
        ch_columns = [f'{stage}-CH' for stage in config.data.chamber_list + [f'BAKE{i}' for i in range(1, config.data.bake_chambers + 1)]]
        for col in ch_columns:
            self.df_chamber[col] = None
    
    def _flatten_chamber(self, group):
        """Flatten chamber data from tall to wide format"""
        chambers = {stage: None for stage in config.data.chamber_list}
        bake = [None] * config.data.bake_chambers
        bake_count = 0
        
        for idx, row in group.iterrows():
            ch = row['CHAMBER']
            if ch.startswith(('ADH', 'CADH')):
                chambers['ADH'] = ch
            elif ch.startswith('COT'):
                chambers['COT'] = ch
            elif ch.startswith('ITC'):
                chambers['ITC'] = ch
            elif ch.startswith('BCT'):
                chambers['BCT'] = ch
            elif ch.startswith('PCT'):
                chambers['PCT'] = ch
            elif ch.startswith('DEV'):
                chambers['DEV'] = ch
            elif ch.startswith(('RGCH', 'CGCH', 'CPHG', 'CPHP', 'PHP')):
                if bake_count < config.data.bake_chambers:
                    bake[bake_count] = ch
                    bake_count += 1
        
        # Set chamber values
        for stage in config.data.chamber_list:
            group[f'{stage}-CH'] = chambers[stage]
        
        for i in range(config.data.bake_chambers):
            group[f'BAKE{i+1}-CH'] = bake[i]
        
        return group.iloc[0]
    
    def _process_recipe_data(self):
        """Process recipe and scanner data"""
        # Drop chamber column
        self.df_chamber = self.df_chamber.drop(columns=['CHAMBER'])
        
        # Split recipe
        split_columns = self.df_chamber['LOT_RECIPE'].str.split(' ', n=1, expand=True)
        self.df_chamber['RESIST_RCP'] = split_columns[0]
        self.df_chamber['SCANNER'] = split_columns[1]
        self.df_chamber = self.df_chamber.drop(columns=['LOT_RECIPE'])
        
        # Extract resist
        self.df_chamber['RESIST'] = self.df_chamber['RESIST_RCP'].str.split('-').str[1]
        self.df_chamber['RESIST'] = self.df_chamber['RESIST'].astype(str)
    
    def combine_data(self):
        """Combine all processed dataframes"""
        try:
            logger.info("Combining datasets...")
            
            # Merge limits with CD data
            self.df_combined = pd.merge(self.df_cd, self.df_limits, on=['TECH', 'OPN', 'STRUCTURE'], how='left')
            
            # Merge with chamber data
            self.df_combined = pd.merge(self.df_combined, self.df_chamber, on=['LOT', 'OPN', 'WAF3'], how='left')
            
            # Clean up combined data
            self._cleanup_combined_data()
            
            # Calculate statistical limits
            self._calculate_statistical_limits()
            
            # Create summary data
            self._create_summary_data()
            
            # Create tech layer dictionary
            self._create_tech_layer_dict()
            
            logger.info("Data combination completed successfully")
            
        except Exception as e:
            logger.error(f"Error combining data: {e}")
            raise
    
    def _cleanup_combined_data(self):
        """Clean up the combined dataframe"""
        # Drop unnecessary columns
        drop_columns = ['STANDARD_FLAG', 'VALID_FLAG', 'MEASUREMENT_SET_NAME', 'ROUTE_y', 'TECH_y', 'LAYER_y', 'SPC_OPERATION_y', 'LOT_ENTITY', 'STATE']
        existing_columns = [col for col in drop_columns if col in self.df_combined.columns]
        self.df_combined = self.df_combined.drop(columns=existing_columns)
        
        # Rename columns
        rename_dict = {
            'WAFER_MEAN_UCL': 'UCL',
            'WAFER_MEAN_LCL': 'LCL',
            'WAFER_SIGMA_UCL': 'SIGMA_UCL',
            'WAFER_SIGMA_LCL': 'SIGMA_LCL',
            'RAW_VALUE': 'CD',
            'NATIVE_X_COL': 'X-COL',
            'NATIVE_Y_ROW': 'Y-ROW',
            'LOT_RETICLE': 'RETICLE',
            'LOT_PROCESSED_WAFER_COUNT': 'QTY',
            'LOT_LOAD_PORT': 'PORT',
            'LOT_ABORT_FLAG': 'ABORT',
            'TECH_x': 'TECH',
            'LAYER_x': 'LAYER',
            'WAF3': 'WFR',
            'ROUTE_x': 'ROUTE',
            'SPC_OPERATION_x': 'SPC_OPN',
            'ENTITY_DATA_COLLECT_DATE': 'DATETIME'
        }
        
        existing_renames = {k: v for k, v in rename_dict.items() if k in self.df_combined.columns}
        self.df_combined = self.df_combined.rename(columns=existing_renames)
        
        # Create X-Y coordinate
        self.df_combined['X-Y'] = self.df_combined['X-COL'].astype(str) + '-' + self.df_combined['Y-ROW'].astype(str)
        
        # Assign MP values
        self.df_combined = self._assign_mp_values()
        
        # Create tech layer
        self.df_combined['TECH_LAYER'] = self.df_combined['TECH'] + '_' + self.df_combined['LAYER']
        
        # Process datetime
        self.df_combined['DATETIME'] = pd.to_datetime(self.df_combined['DATETIME'], format='%Y-%m-%d %H:%M:%S')
        self.df_combined['DATE'] = self.df_combined['DATETIME'].dt.normalize()
    
    def _assign_mp_values(self):
        """Assign MP values based on unique structures"""
        def assign_mp(group):
            unique_structures = group['STRUCTURE'].unique()
            structure_map = {structure: f'MP{i+1}' for i, structure in enumerate(unique_structures)}
            group['MP'] = group['STRUCTURE'].map(structure_map)
            return group
        
        return self.df_combined.groupby(['TECH', 'OPN']).apply(assign_mp).reset_index(drop=True)
    
    def _calculate_statistical_limits(self):
        """Calculate statistical control limits"""
        grouped = self.df_combined.groupby(['TECH', 'LAYER', 'MP'])['CD']
        mean = grouped.mean()
        std = grouped.std()
        ave_p3s = (mean + 3 * std).round(1)
        ave_m3s = (mean - 3 * std).round(1)
        
        # Reset index to avoid ambiguity during merge
        self.df_combined = self.df_combined.reset_index(drop=True)
        
        # Merge statistical limits
        self.df_combined = self.df_combined.merge(ave_p3s.rename('ave_p3s'), on=['TECH', 'LAYER', 'MP'])
        self.df_combined = self.df_combined.merge(ave_m3s.rename('ave_m3s'), on=['TECH', 'LAYER', 'MP'])
        
        # Fill missing UCL and LCL values
        self.df_combined['UCL'] = self.df_combined['UCL'].replace('', np.nan).fillna(self.df_combined['ave_p3s']).infer_objects(copy=False)
        self.df_combined['LCL'] = self.df_combined['LCL'].replace('', np.nan).fillna(self.df_combined['ave_m3s']).infer_objects(copy=False)
        
        # Drop temporary columns
        self.df_combined.drop(columns=['ave_p3s', 'ave_m3s'], inplace=True)
    
    def _create_summary_data(self):
        """Create lot summary data"""
        self.df_lot_summary = self.df_combined.groupby(['LOT', 'LAYER', 'MP']).agg({
            'STRUCTURE': 'first',
            'Tool': 'first',
            'DATETIME': 'first',
            'CD': ['mean', 'std'],
            'SIGMA_UCL': 'first',
            'REWORK': 'first',
            'RESIST_RCP': 'first',
            'QTY': 'first',
            'SPC_OPN': 'first',
            'ROUTE': 'first',
            'ABORT': 'first',
            'OPN': 'first',
            'SCANNER': 'first',
            'TECH_LAYER': 'first',
            'DATE': 'first',
        }).reset_index()
        
        # Flatten multi-level columns
        self.df_lot_summary.columns = ['_'.join(col).strip('_') for col in self.df_lot_summary.columns.values]
        
        # Rename columns for clarity
        column_renames = {
            'STRUCTURE_first': 'STRUCTURE',
            'Tool_first': 'Tool', 
            'DATETIME_first': 'DATETIME',
            'CD_mean': 'CD_mean',
            'CD_std': 'CD_std',
            'SIGMA_UCL_first': 'SIGMA_UCL',
            'REWORK_first': 'REWORK',
            'RESIST_RCP_first': 'RESIST_RCP',
            'QTY_first': 'QTY',
            'SPC_OPN_first': 'SPC_OPN',
            'ROUTE_first': 'ROUTE',
            'ABORT_first': 'ABORT',
            'OPN_first': 'OPN',
            'SCANNER_first': 'SCANNER',
            'TECH_LAYER_first': 'TECH_LAYER',
            'DATE_first': 'DATE'
        }
        
        # Apply renames for columns that exist
        existing_renames = {k: v for k, v in column_renames.items() if k in self.df_lot_summary.columns}
        self.df_lot_summary = self.df_lot_summary.rename(columns=existing_renames)
        
        # Round numeric columns
        if 'CD_mean' in self.df_lot_summary.columns:
            self.df_lot_summary['CD_mean'] = self.df_lot_summary['CD_mean'].round(1)
        if 'CD_std' in self.df_lot_summary.columns:
            self.df_lot_summary['CD_std'] = self.df_lot_summary['CD_std'].round(1)
    
    def _create_tech_layer_dict(self):
        """Create technology layer dictionary for UI"""
        grouped = self.df_combined.groupby('TECH_LAYER').agg({
            'Tool': lambda x: list(x.unique()),
            'LOT': lambda x: list(x.unique()),
            'WFR': lambda x: list(x.unique())
        }).reset_index()
        
        self.tech_layer_dict = grouped.set_index('TECH_LAYER').T.to_dict('list')
        self.unique_tech_layer = self.df_combined['TECH_LAYER'].unique()
    
    def export_data(self, filename: str = 'cd_df.xlsx'):
        """Export processed data to Excel"""
        try:
            if self.df_combined is not None:
                self.df_combined.to_excel(filename, index=False)
                logger.info(f"Data exported to {filename}")
            else:
                logger.warning("No processed data to export")
        except Exception as e:
            logger.error(f"Error exporting data: {e}")
    
    def get_data_summary(self) -> Dict[str, Any]:
        """Get summary statistics of the loaded data"""
        summary = {}
        
        if self.df_combined is not None:
            summary.update({
                'total_records': len(self.df_combined),
                'unique_lots': self.df_combined['LOT'].nunique(),
                'unique_tools': self.df_combined['Tool'].nunique(),
                'date_range': {
                    'start': self.df_combined['DATE'].min().strftime('%Y-%m-%d'),
                    'end': self.df_combined['DATE'].max().strftime('%Y-%m-%d')
                },
                'tech_layers': list(self.unique_tech_layer)
            })
        
        return summary

# Create global data processor instance
data_processor = DataProcessor()
