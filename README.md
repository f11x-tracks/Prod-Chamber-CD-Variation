# Production Chamber CD Variation Dashboard

A comprehensive Dash-based web application for analyzing Critical Dimension (CD) variation data across production chambers in semiconductor manufacturing.

## Features

### 📊 Interactive Data Visualization
- **Time Series Analysis**: Track CD measurements over time by tool and chamber
- **Box Plots**: Statistical distribution analysis with control limits
- **Wafer Maps**: Spatial variation analysis across wafer coordinates
- **Tool Comparison**: Side-by-side performance analysis

### 🎛️ Advanced Filtering & Selection
- Date range filtering
- Technology/Layer selection
- Measurement point (MP) filtering
- Tool and chamber selection
- Lot-specific analysis

### 📈 Statistical Analysis
- Automatic control limit calculation
- Process capability indices
- Statistical outlier detection
- Trend analysis with regression lines

### 💾 Data Management
- Database connectivity (PyUber) with CSV fallback
- Real-time data refresh
- Excel export functionality
- Data validation and cleaning

## Installation

### Prerequisites
- Python 3.8 or higher
- Virtual environment (recommended)

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Prod-Chamber-CD-Variation
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install additional packages if needed**
   ```bash
   # For database connectivity (if available)
   pip install PyUber
   
   # For additional statistical analysis
   pip install scikit-learn seaborn
   ```

## Usage

### Quick Start

1. **Run the improved application**
   ```bash
   python app_improved.py
   ```

2. **Access the dashboard**
   - Open browser to `http://localhost:8050`
   - Use the interactive controls to filter and analyze data

### Configuration

Edit `config.py` to customize:
- Database connection settings
- UI theme and colors
- Data processing parameters
- Chart appearance

### Data Sources

The application supports multiple data sources:

1. **Database (Primary)**: Connects to production database via PyUber
2. **CSV Files (Fallback)**: Uses local CSV files when database unavailable
   - `data-cd.csv`: CD measurement data
   - `data-chamber.csv`: Chamber processing data
   - `data-limits.csv`: Control limit specifications

## Application Structure

```
├── app_improved.py          # Main application (improved version)
├── app_after_rework.py      # Original after-rework version
├── app_before_rework.py     # Original before-rework version
├── config.py                # Configuration settings
├── data_utils.py            # Data processing utilities
├── ui_components.py         # UI component definitions
├── chart_utils.py           # Chart creation utilities
├── requirements.txt         # Python dependencies
├── README.md               # This file
└── assets/                 # Static assets (CSS, images)
```

## Key Improvements

### Over Original Version
1. **Modular Architecture**: Separated concerns into logical modules
2. **Error Handling**: Comprehensive error handling and logging
3. **Data Validation**: Robust data cleaning and validation
4. **Configuration Management**: Centralized configuration system
5. **Performance**: Optimized data processing and chart rendering
6. **User Experience**: Improved layout and interactive features
7. **Documentation**: Comprehensive inline documentation

### Technical Enhancements
- **Class-based Architecture**: Object-oriented design for better maintainability
- **Type Hints**: Enhanced code readability and IDE support
- **Logging**: Structured logging for debugging and monitoring
- **Exception Handling**: Graceful error recovery
- **Data Caching**: Efficient data management
- **Export Features**: Multiple export formats

## Troubleshooting

### Common Issues

1. **PyUber Import Error**
   - Solution: Application automatically falls back to CSV files
   - Ensure CSV files are present in the working directory

2. **Empty Charts**
   - Check data availability for selected filters
   - Verify date range includes data
   - Ensure proper technology/layer selection

3. **Performance Issues**
   - Reduce date range for large datasets
   - Use lot selection for focused analysis
   - Check system memory availability

4. **Database Connection**
   - Verify VPN connection if required
   - Check database credentials
   - Review network connectivity

### Data Requirements

- **CD Data**: Must include measurement values, coordinates, timestamps
- **Chamber Data**: Requires chamber assignments, processing history
- **Limits Data**: Control limits for statistical analysis

## Contributing

### Development Setup
1. Install development dependencies
2. Follow PEP 8 style guidelines
3. Add tests for new features
4. Update documentation

### Testing
```bash
# Run tests (when available)
pytest tests/

# Code formatting
black .

# Linting
flake8 .
```

## License

[Add appropriate license information]

## Support

For technical support or feature requests:
- Create an issue in the repository
- Contact the development team
- Review documentation and troubleshooting guide

## Version History

- **v2.0** (Improved): Modular architecture, enhanced features, better error handling
- **v1.1** (After Rework): Post-rework data analysis
- **v1.0** (Before Rework): Pre-rework data analysis

---

*Built with ❤️ for semiconductor manufacturing excellence*