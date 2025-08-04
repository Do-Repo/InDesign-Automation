from flask import Flask, request, jsonify, send_file, Response
import subprocess
import os
import tempfile
import shutil
from pathlib import Path
import logging
from datetime import datetime
import zipfile
from werkzeug.utils import secure_filename
import io
from logging.handlers import MemoryHandler
import json
import time
import threading
import queue
import pandas as pd

# Import configuration
import config

# Configure logging with memory handler for web display
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL))
logger = logging.getLogger(__name__)

# Create in-memory log handler
log_stream = io.StringIO()
log_handler = logging.StreamHandler(log_stream)
log_handler.setLevel(getattr(logging, config.LOG_LEVEL))
formatter = logging.Formatter(config.LOG_FORMAT)
log_handler.setFormatter(formatter)
logger.addHandler(log_handler)

# Create a queue for real-time log streaming
log_queue = queue.Queue()

class QueueHandler(logging.Handler):
    def __init__(self, log_queue):
        super().__init__()
        self.log_queue = log_queue
    
    def emit(self, record):
        log_entry = self.format(record)
        try:
            self.log_queue.put(log_entry, block=False)
        except queue.Full:
            pass

# Add queue handler for real-time streaming
queue_handler = QueueHandler(log_queue)
queue_handler.setFormatter(formatter)
logger.addHandler(queue_handler)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = config.get_max_file_size_bytes()

# Validate configuration on startup
config_errors = config.validate_config()
if config_errors:
    for error in config_errors:
        logger.warning(f"Configuration issue: {error}")

# Create required folders
config.create_required_folders()

class InDesignService:
    def __init__(self):
        self.verify_paths()
    
    def verify_paths(self):
        """Verify that required paths exist"""
        if not os.path.exists(config.INDESIGN_PATH):
            logger.warning(f"InDesign not found at: {config.INDESIGN_PATH}")
        
        if not os.path.exists(config.SCRIPT_PATH):
            raise FileNotFoundError(f"Script not found at: {config.SCRIPT_PATH}")
        
        # Create required folders if they don't exist (handled by config now)
        config.create_required_folders()
    
    def allowed_file(self, filename):
        """Check if file extension is allowed"""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in config.ALLOWED_EXTENSIONS
    
    def convert_excel_to_csv(self, excel_path, csv_path):
        """Convert Excel file to CSV format"""
        try:
            # Read Excel file (supports both .xlsx and .xls)
            df = pd.read_excel(excel_path)
            
            # Save as CSV
            df.to_csv(csv_path, index=False, encoding='utf-8')
            
            logger.info(f"Converted Excel file to CSV: {os.path.basename(excel_path)} -> {os.path.basename(csv_path)}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to convert Excel to CSV: {str(e)}")
            raise ValueError(f"Could not convert Excel file to CSV: {str(e)}")
    
    def extract_uploaded_files(self, csv_file, templates_file):
        """Extract uploaded files to temporary directory"""
        try:
            # Create unique temporary directory for this request
            temp_dir = tempfile.mkdtemp(dir=config.TEMP_FOLDER)
            
            # Save CSV file or convert Excel to CSV
            csv_filename = secure_filename(csv_file.filename)
            original_ext = csv_filename.lower().split('.')[-1]
            
            if original_ext in ['xlsx', 'xls']:
                # Convert Excel to CSV
                excel_path = os.path.join(temp_dir, csv_filename)
                csv_file.save(excel_path)
                
                # Create CSV filename
                csv_base_name = os.path.splitext(csv_filename)[0]
                csv_path = os.path.join(temp_dir, f"{csv_base_name}.csv")
                
                # Convert Excel to CSV
                self.convert_excel_to_csv(excel_path, csv_path)
                
                # Remove the original Excel file
                os.remove(excel_path)
                
            elif original_ext == 'csv':
                # Save CSV file directly
                csv_path = os.path.join(temp_dir, csv_filename)
                csv_file.save(csv_path)
            else:
                raise ValueError("Data file must be .csv, .xlsx, or .xls")
            
            # Handle templates (either zip file or single indd file)
            templates_folder = os.path.join(temp_dir, 'templates')
            os.makedirs(templates_folder, exist_ok=True)
            
            templates_filename = secure_filename(templates_file.filename)
            
            if templates_filename.lower().endswith('.zip'):
                # Extract zip file
                zip_path = os.path.join(temp_dir, templates_filename)
                templates_file.save(zip_path)
                
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    # Extract only .indd files
                    for file_info in zip_ref.infolist():
                        if file_info.filename.lower().endswith('.indd'):
                            zip_ref.extract(file_info, templates_folder)
                
                os.remove(zip_path)  # Clean up zip file
                
            elif templates_filename.lower().endswith('.indd'):
                # Save single indd file
                indd_path = os.path.join(templates_folder, templates_filename)
                templates_file.save(indd_path)
            
            else:
                raise ValueError("Templates must be either a .zip file containing .indd files or a single .indd file")
            
            # Verify we have at least one .indd file
            indd_files = [f for f in os.listdir(templates_folder) if f.lower().endswith('.indd')]
            if not indd_files:
                raise ValueError("No .indd files found in templates")
            
            logger.info(f"Files ready - CSV: {os.path.basename(csv_path)}, Templates: {len(indd_files)} files")
            
            return csv_path, templates_folder, temp_dir
            
        except Exception as e:
            # Clean up on error
            if 'temp_dir' in locals() and os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)
            raise e
    
    def run_script_with_uploads(self, csv_file, templates_file):
        """Run the InDesign script with uploaded files"""
        temp_dir = None
        try:
            # Extract uploaded files
            csv_path, templates_folder, temp_dir = self.extract_uploaded_files(csv_file, templates_file)
            
            # Run the script with extracted files
            result = self.run_script(csv_path, templates_folder)
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing uploaded files: {str(e)}")
            return {
                'success': False,
                'message': 'Error processing uploaded files',
                'error': str(e)
            }
        finally:
            # Clean up temporary directory
            if temp_dir and os.path.exists(temp_dir):
                try:
                    shutil.rmtree(temp_dir)
                except Exception:
                    pass  # Ignore cleanup errors
    
    def run_script(self, csv_path, templates_folder):
        """Run the InDesign script with specified parameters"""
        try:
            # Verify input paths exist
            if not os.path.exists(csv_path):
                raise FileNotFoundError(f"CSV file not found: {csv_path}")
            
            if not os.path.exists(templates_folder):
                raise FileNotFoundError(f"Templates folder not found: {templates_folder}")
            
            # Convert paths to Windows format for VBScript
            csv_path_win = csv_path.replace('/', '\\')
            templates_folder_win = templates_folder.replace('/', '\\')
            script_path_win = config.SCRIPT_PATH.replace('/', '\\')
            
            # Create a temporary VBScript to run the InDesign script
            vbs_content = f'''Option Explicit

' Check if files exist
Dim fso
Set fso = CreateObject("Scripting.FileSystemObject")

If Not fso.FileExists("{script_path_win}") Then
    WScript.Echo "ERROR: JSX file not found: {script_path_win}"
    WScript.Quit 1
End If

If Not fso.FileExists("{csv_path_win}") Then
    WScript.Echo "ERROR: CSV file not found: {csv_path_win}"
    WScript.Quit 1
End If

If Not fso.FolderExists("{templates_folder_win}") Then
    WScript.Echo "ERROR: Templates folder not found: {templates_folder_win}"
    WScript.Quit 1
End If

' Connect to InDesign
Dim versionList, i, found, myInDesignApp
versionList = Array({", ".join(f'"{v}"' for v in config.INDESIGN_VERSIONS)})
found = False

For i = 0 To UBound(versionList)
    On Error Resume Next
    If versionList(i) = "" Then
        Set myInDesignApp = CreateObject("InDesign.Application")
    Else
        Set myInDesignApp = CreateObject("InDesign.Application." & versionList(i))
    End If
    If Err.Number = 0 Then
        found = True
        Exit For
    End If
    On Error GoTo 0
Next

If Not found Then
    WScript.Echo "ERROR: Could not connect to Adobe InDesign."
    WScript.Quit 1
End If

' Prepare arguments and run the script
Dim args(1)
args(0) = "{csv_path_win}"
args(1) = "{templates_folder_win}"

On Error Resume Next
myInDesignApp.DoScript "{script_path_win}", 1246973031, args

If Err.Number <> 0 Then
    WScript.Echo "ERROR_MARKER: Script execution failed: " & Err.Description
    Set myInDesignApp = Nothing
    WScript.Quit 1
Else
    WScript.Echo "SUCCESS_MARKER: Script executed successfully"
End If

' Clean up
Set myInDesignApp = Nothing
'''
            
            # Write VBScript to temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.vbs', delete=False, encoding='utf-8') as f:
                f.write(vbs_content)
                vbs_path = f.name
            
            try:
                # Execute VBScript
                logger.info(f"Running InDesign script with uploaded files")
                
                result = subprocess.run(
                    ['cscript', '//NoLogo', vbs_path],
                    capture_output=True,
                    text=True,
                    timeout=config.SCRIPT_TIMEOUT_SECONDS,
                    encoding='utf-8',
                    errors='replace'
                )
                
                logger.info(f"Script execution completed with return code: {result.returncode}")
                
                # Check for success/error markers in the output
                output_text = result.stdout.lower()
                has_success_marker = 'success_marker:' in output_text
                has_error_marker = 'error_marker:' in output_text
                
                if result.returncode == 0 and has_success_marker and not has_error_marker:
                    logger.info("Script executed successfully")
                    return {
                        'success': True,
                        'message': 'Script executed successfully',
                        'output': result.stdout,
                        'vbscript_output': result.stdout,
                        'output_folder': config.OUTPUT_FOLDER
                    }
                else:
                    # Determine the specific error
                    if has_error_marker:
                        error_msg = "InDesign script reported an error"
                    elif result.returncode != 0:
                        error_msg = f"VBScript failed with return code: {result.returncode}"
                    elif not has_success_marker:
                        error_msg = "Script completed but no success confirmation received"
                    else:
                        error_msg = "Unknown error occurred"
                    
                    logger.error(f"Script failed: {error_msg}")
                    return {
                        'success': False,
                        'message': f'Script execution failed: {error_msg}',
                        'error': result.stderr or error_msg,
                        'output': result.stdout,
                        'vbscript_output': result.stdout
                    }
            
            finally:
                # Clean up temporary VBScript file
                try:
                    os.unlink(vbs_path)
                except Exception:
                    pass  # Ignore cleanup errors
        
        except subprocess.TimeoutExpired:
            logger.error("Script execution timed out")
            return {
                'success': False,
                'message': 'Script execution timed out',
                'error': 'The script took longer than 10 minutes to complete'
            }
        except Exception as e:
            logger.error(f"Error running script: {str(e)}")
            return {
                'success': False,
                'message': 'Error running script',
                'error': str(e)
            }

# Initialize service
service = InDesignService()

@app.route('/', methods=['GET'])
def index():
    """Serve the web interface"""
    try:
        web_interface_path = os.path.join(os.path.dirname(__file__), 'web_interface.html')
        if os.path.exists(web_interface_path):
            return send_file(web_interface_path)
        else:
            return '''
            <!DOCTYPE html>
            <html>
            <head>
                <title>InDesign Service</title>
            </head>
            <body>
                <h1>InDesign Script Service</h1>
                <p>Web interface not found. Available endpoints:</p>
                <ul>
                    <li><a href="/health">GET /health</a> - Health check</li>
                    <li>POST /run-script - Run InDesign script with file uploads</li>
                    <li>POST /run-script-paths - Run InDesign script with file paths</li>
                    <li><a href="/list-output-files">GET /list-output-files</a> - List output files</li>
                    <li>GET /logs - Get server logs</li>
                </ul>
            </body>
            </html>
            '''
    except Exception as e:
        return f"Error loading web interface: {str(e)}", 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'indesign_path': config.INDESIGN_PATH,
        'script_path': config.SCRIPT_PATH,
        'output_folder': config.OUTPUT_FOLDER,
        'temp_folder': config.TEMP_FOLDER,
        'max_file_size': app.config['MAX_CONTENT_LENGTH']
    })

@app.route('/run-script', methods=['POST'])
def run_script():
    """Main endpoint to run the InDesign script with file uploads"""
    try:
        # Check if files are present in request
        if 'csv_file' not in request.files or 'templates_file' not in request.files:
            return jsonify({
                'success': False,
                'message': 'Both csv_file and templates_file are required'
            }), 400
        
        csv_file = request.files['csv_file']
        templates_file = request.files['templates_file']
        
        # Check if files were actually uploaded
        if csv_file.filename == '' or templates_file.filename == '':
            return jsonify({
                'success': False,
                'message': 'Both files must be selected'
            }), 400
        
        # Validate file types
        if not (service.allowed_file(csv_file.filename) and service.allowed_file(templates_file.filename)):
            return jsonify({
                'success': False,
                'message': 'Invalid file types. Data file must be .csv/.xlsx/.xls, templates must be .indd or .zip'
            }), 400
        
        # Validate data file extension specifically
        csv_ext = csv_file.filename.lower().split('.')[-1]
        if csv_ext not in ['csv', 'xlsx', 'xls']:
            return jsonify({
                'success': False,
                'message': 'Data file must have .csv, .xlsx, or .xls extension'
            }), 400
        
        # Validate templates file extension
        templates_ext = templates_file.filename.lower()
        if not (templates_ext.endswith('.indd') or templates_ext.endswith('.zip')):
            return jsonify({
                'success': False,
                'message': 'Templates file must be .indd or .zip'
            }), 400
        
        # Process the uploaded files
        result = service.run_script_with_uploads(csv_file, templates_file)
        
        status_code = 200 if result['success'] else 500
        return jsonify(result), status_code
    
    except Exception as e:
        logger.error(f"Error in run_script endpoint: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Internal server error',
            'error': str(e)
        }), 500

@app.route('/run-script-paths', methods=['POST'])
def run_script_paths():
    """Alternative endpoint to run the InDesign script with file paths (for backward compatibility)"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'No JSON data provided'
            }), 400
        
        csv_path = data.get('csv_path')
        templates_folder = data.get('templates_folder')
        
        if not csv_path or not templates_folder:
            return jsonify({
                'success': False,
                'message': 'Both csv_path and templates_folder are required'
            }), 400
        
        # Convert to absolute paths
        csv_path = os.path.abspath(csv_path)
        templates_folder = os.path.abspath(templates_folder)
        
        result = service.run_script(csv_path, templates_folder)
        
        status_code = 200 if result['success'] else 500
        return jsonify(result), status_code
    
    except Exception as e:
        logger.error(f"Error in run_script_paths endpoint: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Internal server error',
            'error': str(e)
        }), 500

@app.route('/list-output-files', methods=['GET'])
def list_output_files():
    """List files in the output folder"""
    try:
        if not os.path.exists(config.OUTPUT_FOLDER):
            return jsonify({
                'success': False,
                'message': 'Output folder does not exist'
            }), 404
        
        files = []
        for file_path in Path(config.OUTPUT_FOLDER).iterdir():
            if file_path.is_file():
                files.append({
                    'name': file_path.name,
                    'path': str(file_path),
                    'size': file_path.stat().st_size,
                    'modified': datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
                })
        
        return jsonify({
            'success': True,
            'files': files,
            'count': len(files)
        })
    
    except Exception as e:
        logger.error(f"Error listing output files: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Error listing files',
            'error': str(e)
        }), 500

@app.route('/download-output/<filename>', methods=['GET'])
def download_output_file(filename):
    """Download a specific output file"""
    try:
        # First try the original filename (from URL encoding)
        import urllib.parse
        decoded_filename = urllib.parse.unquote(filename)
        file_path = os.path.join(config.OUTPUT_FOLDER, decoded_filename)
        
        # If the decoded filename doesn't exist, try the secured version
        if not os.path.exists(file_path):
            secured_filename = secure_filename(decoded_filename)
            file_path = os.path.join(config.OUTPUT_FOLDER, secured_filename)
        
        if not os.path.exists(file_path):
            logger.error(f"File not found: {decoded_filename} (also tried secured version: {secure_filename(decoded_filename)})")
            return jsonify({
                'success': False,
                'message': 'File not found'
            }), 404
        
        return send_file(file_path, as_attachment=True)
    
    except Exception as e:
        logger.error(f"Error downloading file: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Error downloading file',
            'error': str(e)
        }), 500

@app.route('/logs-stream', methods=['GET'])
def logs_stream():
    """Server-Sent Events endpoint for real-time logs"""
    def generate():
        # Send connection established message
        yield f"data: {json.dumps({'type': 'connection', 'message': 'Real-time logs connected successfully'})}\n\n"
        
        # Send existing logs first
        log_contents = log_stream.getvalue()
        if log_contents:
            lines = log_contents.split('\n')
            recent_lines = lines[-config.RECENT_LOG_LINES:] if len(lines) > config.RECENT_LOG_LINES else lines
            for line in recent_lines:
                if line.strip():
                    yield f"data: {json.dumps({'type': 'log', 'message': line})}\n\n"
        
        # Send a separator
        yield f"data: {json.dumps({'type': 'separator', 'message': '--- Live logs start here ---'})}\n\n"
        
        # Stream new logs in real-time
        last_heartbeat = time.time()
        while True:
            try:
                # Get log entry from queue with short timeout
                log_entry = log_queue.get(timeout=config.LOG_QUEUE_TIMEOUT)
                yield f"data: {json.dumps({'type': 'log', 'message': log_entry})}\n\n"
                last_heartbeat = time.time()
            except queue.Empty:
                # Send heartbeat every interval
                current_time = time.time()
                if current_time - last_heartbeat > config.HEARTBEAT_INTERVAL:
                    yield f"data: {json.dumps({'type': 'heartbeat', 'timestamp': current_time})}\n\n"
                    last_heartbeat = current_time
            except GeneratorExit:
                break
            except Exception as e:
                yield f"data: {json.dumps({'type': 'error', 'message': f'Stream error: {str(e)}'})}\n\n"
                break
    
    response = Response(generate(), mimetype='text/event-stream')
    response.headers['Cache-Control'] = 'no-cache'
    response.headers['Connection'] = 'keep-alive'
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Cache-Control'
    
    return response

@app.route('/logs', methods=['GET'])
def get_logs():
    """Get recent server logs"""
    try:
        # Get logs from the in-memory stream
        log_contents = log_stream.getvalue()
        
        # Get only the last lines to avoid too much data
        lines = log_contents.split('\n')
        recent_lines = lines[-config.MAX_LOG_LINES:] if len(lines) > config.MAX_LOG_LINES else lines
        recent_logs = '\n'.join(recent_lines)
        
        return jsonify({
            'success': True,
            'logs': recent_logs,
            'lines_count': len(recent_lines)
        })
    
    except Exception as e:
        logger.error(f"Error getting logs: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Error getting logs',
            'error': str(e)
        }), 500

@app.route('/clear-logs', methods=['POST'])
def clear_logs():
    """Clear the in-memory logs"""
    try:
        global log_stream
        log_stream.truncate(0)
        log_stream.seek(0)
        
        logger.info("Logs cleared via API")
        
        return jsonify({
            'success': True,
            'message': 'Logs cleared successfully'
        })
    
    except Exception as e:
        logger.error(f"Error clearing logs: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Error clearing logs',
            'error': str(e)
        }), 500

@app.route('/clean-temp', methods=['POST'])
def clean_temp():
    """Clean up temporary upload folder"""
    try:
        if os.path.exists(config.TEMP_FOLDER):
            shutil.rmtree(config.TEMP_FOLDER)
            os.makedirs(config.TEMP_FOLDER, exist_ok=True)
            return jsonify({
                'success': True,
                'message': 'Temporary folder cleaned'
            })
        else:
            return jsonify({
                'success': True,
                'message': 'Temporary folder does not exist'
            })
    
    except Exception as e:
        logger.error(f"Error cleaning temp folder: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Error cleaning temp folder',
            'error': str(e)
        }), 500

@app.route('/clear-output', methods=['POST'])
def clear_output():
    """Clear all files from the output folder"""
    try:
        if not os.path.exists(config.OUTPUT_FOLDER):
            return jsonify({
                'success': True,
                'message': 'Output folder does not exist'
            })
        
        files_removed = 0
        for file_path in Path(config.OUTPUT_FOLDER).iterdir():
            if file_path.is_file():
                file_path.unlink()
                files_removed += 1
        
        return jsonify({
            'success': True,
            'message': f'Removed {files_removed} files from output folder'
        })
    
    except Exception as e:
        logger.error(f"Error clearing output folder: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Error clearing output folder',
            'error': str(e)
        }), 500

if __name__ == '__main__':
    print("InDesign Script Service")
    print("=" * 30)
    print(f"Service URL: http://localhost:{config.PORT}")
    print(f"Web Interface: http://localhost:{config.PORT}")
    print(f"Script: {os.path.basename(config.SCRIPT_PATH)}")
    print(f"Output: {config.OUTPUT_FOLDER}")
    print("=" * 30)
    
    # Verify InDesign installation
    if os.path.exists(config.INDESIGN_PATH):
        logger.info("InDesign found - Service ready")
    else:
        logger.warning("InDesign not found at configured path")
    
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG_MODE)
