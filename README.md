# InDesign Script Service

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
