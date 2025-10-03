import os
import logging
import subprocess
import re
import shutil
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('subtitle_processor')

# Dictionary to store subtitle files by asset_id
subtitle_files = {}

# Supported subtitle formats
SUPPORTED_FORMATS = ['.pac', '.stl', '.srt']

# Output directories
DVB_SUBTITLE_DIR = 'subtitles/dvb'
VTT_SUBTITLE_DIR = 'subtitles/vtt'


def initialize_subtitle_dirs():
    """Create subtitle output directories if they don't exist"""
    os.makedirs(DVB_SUBTITLE_DIR, exist_ok=True)
    os.makedirs(VTT_SUBTITLE_DIR, exist_ok=True)
    logger.info(f"Subtitle directories initialized: {DVB_SUBTITLE_DIR}, {VTT_SUBTITLE_DIR}")


def process_subtitle_files(files, subtitle_format='both'):
    """Process uploaded subtitle files and organize them by asset_id"""
    initialize_subtitle_dirs()
    
    processed_files = []
    
    for file_path in files:
        try:
            file_name = os.path.basename(file_path)
            file_ext = os.path.splitext(file_name)[1].lower()
            
            if file_ext not in SUPPORTED_FORMATS:
                logger.warning(f"Unsupported subtitle format: {file_ext} for file {file_name}")
                continue
            
            # Extract asset_id from filename (assuming filename contains the asset_id)
            # This is a simple implementation - might need to be adjusted based on actual naming conventions
            asset_id_match = re.search(r'(asset\d+|\w+\d+)', file_name, re.IGNORECASE)
            if asset_id_match:
                asset_id = asset_id_match.group(1)
            else:
                # Use the filename without extension as asset_id if no pattern is found
                asset_id = os.path.splitext(file_name)[0]
            
            # Convert subtitle based on requested format
            output_files = {}
            
            if subtitle_format in ['dvb', 'both']:
                dvb_output = convert_to_dvb(file_path, asset_id)
                if dvb_output:
                    output_files['dvb'] = dvb_output
            
            if subtitle_format in ['vtt', 'both']:
                vtt_output = convert_to_vtt(file_path, asset_id)
                if vtt_output:
                    output_files['vtt'] = vtt_output
            
            # Store the subtitle file info
            if asset_id not in subtitle_files:
                subtitle_files[asset_id] = []
            
            subtitle_files[asset_id].append({
                'original_file': file_path,
                'output_files': output_files
            })
            
            processed_files.append({
                'asset_id': asset_id,
                'original_file': file_name,
                'output_files': output_files
            })
            
            logger.info(f"Processed subtitle file {file_name} for asset_id {asset_id}")
            
        except Exception as e:
            logger.error(f"Error processing subtitle file {file_path}: {str(e)}")
    
    return processed_files


def convert_to_dvb(file_path, asset_id):
    """Convert subtitle file to DVB format for SRT streaming"""
    try:
        file_ext = os.path.splitext(file_path)[1].lower()
        output_file = os.path.join(DVB_SUBTITLE_DIR, f"{asset_id}.dvb")
        
        # Use FFmpeg to convert subtitle to DVB format
        cmd = [
            "ffmpeg",
            "-y",  # Overwrite output files without asking
            "-i", file_path
        ]
        
        # Add specific conversion parameters based on input format
        if file_ext == '.srt':
            cmd.extend([
                "-c:s", "dvbsub",
                output_file
            ])
        elif file_ext in ['.pac', '.stl']:
            # For PAC and STL, we might need intermediate conversion to SRT first
            temp_srt = os.path.join(DVB_SUBTITLE_DIR, f"{asset_id}_temp.srt")
            
            # First convert to SRT (this might require specific tools for PAC/STL)
            # For demonstration, we're using FFmpeg, but in production you might need
            # specialized tools like CCExtractor or other subtitle converters
            pre_cmd = [
                "ffmpeg",
                "-y",
                "-i", file_path,
                "-c:s", "srt",
                temp_srt
            ]
            
            subprocess.run(pre_cmd, check=True, capture_output=True)
            
            # Then convert SRT to DVB
            cmd = [
                "ffmpeg",
                "-y",
                "-i", temp_srt,
                "-c:s", "dvbsub",
                output_file
            ]
            
            # Clean up temp file after conversion
            subprocess.run(cmd, check=True, capture_output=True)
            if os.path.exists(temp_srt):
                os.remove(temp_srt)
        
        logger.info(f"Converted {file_path} to DVB format: {output_file}")
        return output_file
    
    except Exception as e:
        logger.error(f"Error converting {file_path} to DVB: {str(e)}")
        return None


def convert_to_vtt(file_path, asset_id):
    """Convert subtitle file to WebVTT format for HLS streaming"""
    try:
        output_file = os.path.join(VTT_SUBTITLE_DIR, f"{asset_id}.vtt")
        
        # Use FFmpeg to convert subtitle to WebVTT format
        cmd = [
            "ffmpeg",
            "-y",  # Overwrite output files without asking
            "-i", file_path,
            "-c:s", "webvtt",
            output_file
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        
        logger.info(f"Converted {file_path} to WebVTT format: {output_file}")
        return output_file
    
    except Exception as e:
        logger.error(f"Error converting {file_path} to WebVTT: {str(e)}")
        return None


def get_subtitle_for_asset(asset_id, format_type=None):
    """Get subtitle file path for a specific asset_id and format"""
    if asset_id not in subtitle_files:
        return None
    
    if not format_type:  # Return all available formats
        return subtitle_files[asset_id]
    
    # Return specific format if available
    for subtitle in subtitle_files[asset_id]:
        if format_type in subtitle['output_files']:
            return subtitle['output_files'][format_type]
    
    return None


def cleanup_subtitle_files():
    """Clean up temporary subtitle files"""
    try:
        if os.path.exists(DVB_SUBTITLE_DIR):
            shutil.rmtree(DVB_SUBTITLE_DIR)
        
        if os.path.exists(VTT_SUBTITLE_DIR):
            shutil.rmtree(VTT_SUBTITLE_DIR)
        
        subtitle_files.clear()
        logger.info("Cleaned up subtitle files")
    
    except Exception as e:
        logger.error(f"Error cleaning up subtitle files: {str(e)}")