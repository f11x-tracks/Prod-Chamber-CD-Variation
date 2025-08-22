# Configuration file for the Production Chamber CD Variation Dashboard

import os
from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class DatabaseConfig:
    """Database connection configuration"""
    datasource: str = 'F21_PROD_XEUS'
    connection_timeout: int = 30
    retry_attempts: int = 3

@dataclass
class DataConfig:
    """Data processing configuration"""
    days_lookback: int = 7
    max_table_rows: int = 30
    bake_chambers: int = 3
    chamber_list: List[str] = None
    
    def __post_init__(self):
        if self.chamber_list is None:
            self.chamber_list = ['ADH', 'COT', 'ITC', 'BCT', 'PCT', 'DEV']

@dataclass
class UIConfig:
    """UI configuration"""
    default_tech_layer: str = '51_ODT'
    default_mp: str = 'MP1'
    default_chamber: str = 'DEV-CH'
    chart_colors: List[str] = None
    theme: str = 'SANDSTONE'
    table_font_size: int = 10
    
    def __post_init__(self):
        if self.chart_colors is None:
            self.chart_colors = ['darkorange', 'dodgerblue', 'green', 'darkviolet']

@dataclass
class AppConfig:
    """Main application configuration"""
    debug: bool = True
    host: str = '127.0.0.1'
    port: int = 8050
    database: DatabaseConfig = None
    data: DataConfig = None
    ui: UIConfig = None
    
    def __post_init__(self):
        if self.database is None:
            self.database = DatabaseConfig()
        if self.data is None:
            self.data = DataConfig()
        if self.ui is None:
            self.ui = UIConfig()

# Global configuration instance
config = AppConfig()

# SQL Queries
SQL_QUERIES = {
    'cd_data': '''
        SELECT 
                a1.entity AS entity
                ,To_Char(a1.data_collection_time,'yyyy-mm-dd hh24:mi:ss') AS entity_data_collect_date
                ,a0.operation AS spc_operation
                ,a0.lot AS lot
                ,(SELECT lrc99.last_pass FROM F_LOT_RUN_CARD lrc99 where lrc99.lot =a0.lot AND lrc99.operation = a0.operation AND lrc99.site_prevout_date=a0.prev_moveout_time and rownum<=1) AS last_pass
                ,a4.wafer3 AS raw_wafer3
                ,a4.parameter_name AS raw_parameter_name
                ,a4.value AS raw_value
                ,a3.measurement_set_name AS measurement_set_name
                ,a3.valid_flag as valid_flag
                ,a3.standard_flag as standard_flag
                ,a4.native_x_col AS native_x_col
                ,a4.native_y_row AS native_y_row
                ,a0.route AS route
                ,a0.product AS product
                ,a0.process_operation AS process_operation
        FROM 
        P_SPC_LOT a0
        LEFT JOIN P_SPC_ENTITY a1 ON a1.spcs_id = a0.spcs_id AND a1.entity_sequence=1
        INNER JOIN P_SPC_SESSION a2 ON a2.spcs_id = a0.spcs_id AND a2.data_collection_time = a0.data_collection_time
        INNER JOIN P_SPC_MEASUREMENT_SET a3 ON a3.spcs_id = a2.spcs_id
        LEFT JOIN P_SPC_MEASUREMENT a4 ON a4.spcs_id = a3.spcs_id AND a4.measurement_set_name = a3.measurement_set_name
        WHERE
        a1.data_collection_time >= TRUNC(SYSDATE) - {days}
        AND      (a3.measurement_set_name = 'CD.DCCD_MEASUREMENTS.5051')
        AND      (a4.parameter_name LIKE '%CA%')
        AND      (a0.lot LIKE  '%')
        AND      a3.standard_flag = 'Y'
        AND      a3.valid_flag = 'V'
    ''',
    
    'limits_data': '''
        SELECT 
                  a4.parameter_name AS raw_parameter_name
                 ,a10.lo_control_lmt AS lo_control_lmt
                 ,a10.up_control_lmt AS up_control_lmt
                 ,a0.route AS route
                 ,a0.product AS product
                 ,a0.operation AS spc_operation
                 ,a0.process_operation AS process_operation
        FROM 
        P_SPC_LOT a0
        LEFT JOIN P_SPC_ENTITY a1 ON a1.spcs_id = a0.spcs_id AND a1.entity_sequence=1
        INNER JOIN P_SPC_SESSION a2 ON a2.spcs_id = a0.spcs_id AND a2.data_collection_time = a0.data_collection_time
        INNER JOIN P_SPC_MEASUREMENT_SET a3 ON a3.spcs_id = a2.spcs_id
        INNER JOIN P_SPC_CHART_POINT a5 ON a5.spcs_id = a3.spcs_id AND a5.measurement_set_name = a3.measurement_set_name
        LEFT JOIN P_SPC_CHARTPOINT_MEASUREMENT a7 ON a7.spcs_id = a3.spcs_id and a7.measurement_set_name = a3.measurement_set_name
        AND a5.spcs_id = a7.spcs_id AND a5.chart_id = a7.chart_id AND a5.chart_point_seq = a7.chart_point_seq AND a5.measurement_set_name = a7.measurement_set_name
        LEFT JOIN P_SPC_CHART_LIMIT a10 ON a10.chart_id = a5.chart_id AND a10.limit_id = a5.limit_id
        LEFT JOIN P_SPC_MEASUREMENT a4 ON a4.spcs_id = a3.spcs_id AND a4.measurement_set_name = a3.measurement_set_name
        AND a4.spcs_id = a7.spcs_id AND a4.measurement_id = a7.measurement_id
        WHERE a1.data_collection_time >= TRUNC(SYSDATE) - {days}
        AND (a3.MEASUREMENT_SET_NAME = 'CD.DCCD_STATISTICS.5051')
    ''',
    
    'chamber_data': '''
        SELECT 
                  leh.lot AS lot1
                 ,wch.waf3 AS waf3
                 ,leh.entity AS lot_entity
                 ,wch.slot AS slot
                 ,wch.chamber AS chamber
                 ,wch.state AS state
                 ,To_Char(wch.start_time,'yyyy-mm-dd hh24:mi:ss') AS start_date
                 ,To_Char(wch.end_time,'yyyy-mm-dd hh24:mi:ss') AS end_date
                 ,lwr2.recipe AS lot_recipe
                 ,leh.lot_abort_flag AS lot_abort_flag
                 ,leh.load_port AS lot_load_port
                 ,leh.processed_wafer_count AS lot_processed_wafer_count
                 ,leh.reticle AS lot_reticle
                 ,lrc.rework AS rework
                 ,leh.operation AS operation1
                 ,leh.route AS lot_route
                 ,leh.product AS lot_product
                 ,To_Char(leh.introduce_txn_time,'yyyy-mm-dd hh24:mi:ss') AS lot_introduce_txn_date
        FROM 
        F_LotEntityHist leh
        INNER JOIN
        F_WaferChamberHist wch
        ON leh.runkey = wch.runkey
        INNER JOIN F_Lot_Wafer_Recipe lwr2 ON lwr2.recipe_id=leh.lot_recipe_id
        INNER JOIN F_Lot_Run_card lrc ON lrc.lotoperkey = wch.lotoperkey
        WHERE
                      (wch.chamber LIKE  '%ADH%'
        OR wch.chamber LIKE '%PHP%'
        OR wch.chamber LIKE '%CPHG%'
        OR wch.chamber LIKE '%RGCH%'
        OR wch.chamber LIKE '%CGCH%'
        OR wch.chamber LIKE '%ITC%'
        OR wch.chamber LIKE '%BCT%'
        OR wch.chamber LIKE '%COT%'
        OR wch.chamber LIKE '%PCT%'
        OR wch.chamber LIKE '%DEV%') 
         AND      (leh.entity LIKE 'SBH20%')
         AND      (leh.lot LIKE  'W%') 
         AND      (lwr2.recipe Like '%')
         AND      wch.start_time >= TRUNC(SYSDATE) - {days}
    '''
}
