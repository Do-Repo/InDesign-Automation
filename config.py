# InDesign Script Service Configuration
# Modify these paths and settings according to your environment

import os

# Adobe InDesign Configuration
INDESIGN_PATH = r"C:\Program Files\Adobe\Adobe InDesign 2025\InDesign.exe"

# Script and File Paths
SCRIPT_PATH = r"c:\Users\yasin\Desktop\New_folder\script.jsx"
OUTPUT_FOLDER = r"C:\Users\yasin\Desktop\ExportedPDFs"
TEMP_FOLDER = r"C:\Users\yasin\Desktop\TempUploads"

# Web Service Configuration
HOST = '0.0.0.0'  # Use '127.0.0.1' for localhost only, '0.0.0.0' for all interfaces
PORT = 5000
DEBUG_MODE = True  # Set to False for production

# File Upload Settings
MAX_FILE_SIZE_MB = 100  # Maximum file size in MB
ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls', 'indd', 'zip'}

# Logging Configuration
LOG_LEVEL = 'INFO'  # Options: DEBUG, INFO, WARNING, ERROR
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# Script Execution Settings
SCRIPT_TIMEOUT_SECONDS = 600  # 10 minutes timeout for script execution
MAX_LOG_LINES = 100  # Maximum number of log lines to keep in memory
RECENT_LOG_LINES = 20  # Number of recent log lines to send on connection

# InDesign Version Detection
# Add or modify InDesign versions to try when connecting
INDESIGN_VERSIONS = ["2025", "2024", "2023", ""]  # Empty string tries generic connection

# Real-time Logs Configuration
LOG_QUEUE_TIMEOUT = 5  # Seconds to wait for new log entries
HEARTBEAT_INTERVAL = 10  # Seconds between heartbeat messages
MAX_RECONNECT_ATTEMPTS = 5  # Maximum reconnection attempts for real-time logs
RECONNECT_DELAY = 3000  # Milliseconds between reconnection attempts

# File Management
AUTO_CLEANUP_TEMP = True  # Automatically clean up temporary files after processing
CREATE_FOLDERS_ON_STARTUP = True  # Create required folders if they don't exist

def validate_config():
    """Validate configuration settings and paths"""
    errors = []
    
    # Check if InDesign exists
    if not os.path.exists(INDESIGN_PATH):
        errors.append(f"InDesign not found at: {INDESIGN_PATH}")
    
    # Check if script exists
    if not os.path.exists(SCRIPT_PATH):
        errors.append(f"Script not found at: {SCRIPT_PATH}")
    
    # Validate port range
    if not (1 <= PORT <= 65535):
        errors.append(f"Invalid port number: {PORT}")
    
    # Validate file size
    if MAX_FILE_SIZE_MB <= 0:
        errors.append(f"Invalid max file size: {MAX_FILE_SIZE_MB}MB")
    
    # Validate timeouts
    if SCRIPT_TIMEOUT_SECONDS <= 0:
        errors.append(f"Invalid script timeout: {SCRIPT_TIMEOUT_SECONDS}")
    
    return errors

def get_max_file_size_bytes():
    """Get maximum file size in bytes"""
    return MAX_FILE_SIZE_MB * 1024 * 1024

def create_required_folders():
    """Create required folders if they don't exist"""
    if CREATE_FOLDERS_ON_STARTUP:
        folders = [OUTPUT_FOLDER, TEMP_FOLDER]
        for folder in folders:
            os.makedirs(folder, exist_ok=True)

# Environment-specific overrides
# You can override settings based on environment variables
if os.getenv('INDESIGN_SERVICE_ENV') == 'production':
    DEBUG_MODE = False
    LOG_LEVEL = 'WARNING'

if os.getenv('INDESIGN_PATH'):
    INDESIGN_PATH = os.getenv('INDESIGN_PATH')

if os.getenv('OUTPUT_FOLDER'):
    OUTPUT_FOLDER = os.getenv('OUTPUT_FOLDER')
