# InDesign Script Service

A Flask-based web service that automates Adobe InDesign to generate PDFs by replacing price data in InDesign templates. Supports Excel/CSV files and provides a clean web interface with real-time logging.


## Setup Steps

### 1. Configure Your Environment
Edit `config.py` and update these paths to match your system:

```python
# Update these paths for your setup:
INDESIGN_PATH = r"C:\Program Files\Adobe\Adobe InDesign 2025\InDesign.exe"
SCRIPT_PATH = r"c:\Users\yasin\Desktop\New_folder\script.jsx"
OUTPUT_FOLDER = r"C:\Users\yasin\Desktop\ExportedPDFs"
TEMP_FOLDER = r"C:\Users\yasin\Desktop\TempUploads"
```

### 2. Optional Settings
You can also customize:
- `PORT = 5000` - Change the web server port
- `MAX_FILE_SIZE_MB = 100` - Adjust max upload size
- `DEBUG_MODE = True` - Set to False for production
- `INDESIGN_VERSIONS = ["2025", "2024", "2023", ""]` - Add your InDesign versions

### 3. Run the Service
```bash
python indesign_service.py
```

### 4. Use the Web Interface
Open http://localhost:5000 (or your configured port)

## Benefits of This Change

✅ **Easy Customization**: Change paths without editing the main code
✅ **Environment Support**: Different settings for development/production  
✅ **Version Flexibility**: Support multiple InDesign versions
✅ **Better Documentation**: All settings explained in one place

## Files Overview

- `config.py` - **Configure all paths and settings here**
- `indesign_service.py` - Main service (no need to edit)
- `web_interface.html` - Web UI (no need to edit)
- `script.jsx` - Your InDesign script
- `requirements.txt` - Python dependencies

## Need Different Settings for Different Users?

You can create multiple config files:
- `config_development.py`
- `config_production.py`

Then import the one you need in `indesign_service.py`

That's it! Everything is now much easier to configure and maintain.


## Features

- **File Upload Support**: CSV, Excel (.xlsx, .xls), and InDesign (.indd) files
- **Automatic Excel Conversion**: Excel files are automatically converted to CSV
- **Template Management**: Support for single .indd files or .zip archives containing multiple templates
- **Real-time Monitoring**: Live log streaming with auto-connection
- **File Management**: Download generated PDFs, clear output folders
- **Clean Web Interface**: User-friendly interface with drag-and-drop file uploads

## Prerequisites

- **Adobe InDesign 2025** (or compatible version)
- **Python 3.7+**
- **Windows OS** (required for COM automation)

## Quick Start

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure paths** in `config.py` to match your environment

3. **Launch InDesign manually** (required for COM registration)

4. **Start the service**:
   ```bash
   python indesign_service.py
   ```

5. **Open web interface**: http://localhost:5000

## Configuration

All settings are now stored in `config.py` for easy customization:

### Required Paths
```python
# Adobe InDesign installation path
INDESIGN_PATH = r"C:\Program Files\Adobe\Adobe InDesign 2025\InDesign.exe"

# Your InDesign script (.jsx file)
SCRIPT_PATH = r"c:\Users\yasin\Desktop\New_folder\script.jsx"

# Output folder for generated PDFs
OUTPUT_FOLDER = r"C:\Users\yasin\Desktop\ExportedPDFs"

# Temporary folder for file uploads
TEMP_FOLDER = r"C:\Users\yasin\Desktop\TempUploads"
```

### Web Service Settings
```python
HOST = '0.0.0.0'  # '127.0.0.1' for localhost only
PORT = 5000
DEBUG_MODE = True  # Set to False for production
MAX_FILE_SIZE_MB = 100  # Maximum upload size
```

Simply edit `config.py` to customize paths, ports, timeouts, and other settings.

## Usage

1. **Upload files**:
   - **Data File**: CSV or Excel file with your price data
   - **Templates**: Single .indd file or .zip containing multiple .indd files

2. **Monitor progress**: Real-time logs show processing status

3. **Download results**: Generated PDFs appear in the "Generated Files" section

## API Endpoints

- `GET /` - Web interface
- `GET /health` - Service health check  
- `POST /run-script` - Execute script with file uploads
- `GET /list-output-files` - List generated files
- `GET /download-output/<filename>` - Download specific file
- `GET /logs-stream` - Real-time log streaming (SSE)
- `POST /clear-logs` - Clear server logs
- `POST /clean-temp` - Clean temporary folder
- `POST /clear-output` - Clear output folder

## Troubleshooting

**"ActiveX component can't create object"**: Launch InDesign manually first, then restart the service

**Configuration errors**: Check that all paths in `config.py` exist and are accessible

**File upload errors**: Verify file formats and size limits in `config.py`

## File Requirements

- **Data files**: `.csv`, `.xlsx`, or `.xls` extensions (Excel files are automatically converted to CSV)
- **Templates**: `.indd` files or `.zip` containing `.indd` files
- **Max file size**: 100MB

## Output

Generated PDFs are saved to: `C:\Users\yasin\Desktop\ExportedPDFs`

## Prerequisites

- Adobe InDesign 2025 (or compatible version)
- Python 3.7+
- Windows OS (for COM automation)
