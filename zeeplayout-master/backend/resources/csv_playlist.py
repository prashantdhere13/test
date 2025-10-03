from flask import request, jsonify
from flask_restful import Resource
from flask_jwt_extended import jwt_required, get_jwt_identity
import uuid
from datetime import datetime
import csv
import os
import logging
from werkzeug.utils import secure_filename
from .subtitle_processor import process_subtitle_files, get_subtitle_for_asset

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('csv_playlist')

# In-memory store for CSV playlists
csv_playlists = {}

class CSVPlaylistList(Resource):
    @jwt_required()
    def get(self):
        """Get all CSV playlists"""
        return {'csv_playlists': list(csv_playlists.values())}, 200
    
    @jwt_required()
    def post(self):
        """Create a new CSV playlist from uploaded file with optional subtitle files"""
        if 'file' not in request.files:
            return {'message': 'No file provided'}, 400
            
        file = request.files['file']
        if file.filename == '':
            return {'message': 'No file selected'}, 400
            
        if not file.filename.endswith('.csv'):
            return {'message': 'File must be a CSV'}, 400
        
        # Generate a unique ID for the playlist
        playlist_id = str(uuid.uuid4())
        
        # Create a temporary file to save the uploaded CSV
        temp_file_path = f"temp_{playlist_id}.csv"
        file.save(temp_file_path)
        
        # Process subtitle files if any
        subtitle_files = []
        subtitle_format = request.form.get('subtitle_format', 'both')
        
        # Create a temporary directory for subtitle files
        subtitle_temp_dir = f"temp_subtitles_{playlist_id}"
        os.makedirs(subtitle_temp_dir, exist_ok=True)
        
        # Extract and save subtitle files
        for key in request.files:
            if key.startswith('subtitle_file_'):
                subtitle_file = request.files[key]
                if subtitle_file.filename != '':
                    # Save the subtitle file to temp directory
                    safe_filename = secure_filename(subtitle_file.filename)
                    subtitle_path = os.path.join(subtitle_temp_dir, safe_filename)
                    subtitle_file.save(subtitle_path)
                    subtitle_files.append(subtitle_path)
        
        try:
            # Process subtitle files if any were uploaded
            processed_subtitles = []
            if subtitle_files:
                logger.info(f"Processing {len(subtitle_files)} subtitle files with format: {subtitle_format}")
                processed_subtitles = process_subtitle_files(subtitle_files, subtitle_format)
            
            # Parse the CSV file
            playlist_items = []
            with open(temp_file_path, 'r') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    # Validate required fields
                    if not all(key in row for key in ['asset_id', 'duration', 'cue_point', 'title']):
                        return {'message': 'CSV must contain asset_id, duration, cue_point, and title columns'}, 400
                    
                    # Check for event_type, input_protocol, and source_url
                    event_type = row.get('event_type', 'recorded').lower()
                    input_protocol = row.get('input_protocol', '').lower()
                    source_url = row.get('source_url', '')
                    
                    # Validate live event has input_protocol and source_url
                    if event_type == 'live':
                        if not source_url:
                            return {'message': 'Live events must have a source_url'}, 400
                        if not input_protocol:
                            return {'message': 'Live events must have an input_protocol (rtmp or srt)'}, 400
                        if input_protocol not in ['rtmp', 'srt']:
                            return {'message': 'Input protocol must be either rtmp or srt'}, 400
                    
                    # Check if there are subtitles for this asset
                    asset_id = row['asset_id']
                    asset_subtitles = {}
                    for subtitle in processed_subtitles:
                        if subtitle['asset_id'] == asset_id:
                            asset_subtitles = subtitle['output_files']
                            break
                    
                    # Add the item to the playlist
                    playlist_items.append({
                        'media_id': asset_id,
                        'duration': float(row['duration']),
                        'cue_point': float(row['cue_point']),
                        'title': row['title'],
                        'event_type': event_type,
                        'input_protocol': input_protocol if event_type == 'live' else '',
                        'source_url': source_url,
                        'subtitles': asset_subtitles
                    })
            
            # Create the playlist object
            playlist = {
                'id': playlist_id,
                'name': file.filename,
                'date': datetime.now().strftime('%Y-%m-%d'),
                'items': playlist_items,
                'created_by': get_jwt_identity(),
                'created_at': datetime.now().isoformat(),
                'updated_at': datetime.now().isoformat(),
                'source_type': 'csv',
                'has_subtitles': len(processed_subtitles) > 0,
                'subtitle_format': subtitle_format if len(processed_subtitles) > 0 else None
            }
            
            # Store the playlist
            csv_playlists[playlist_id] = playlist
            
            # Clean up the temporary files
            os.remove(temp_file_path)
            
            # Don't remove subtitle files as they're needed for playback
            
            return playlist, 201
            
        except Exception as e:
            logger.error(f"Error processing CSV file: {str(e)}")
            # Clean up the temporary files
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            
            # Clean up temporary subtitle directory
            if os.path.exists(subtitle_temp_dir):
                import shutil
                shutil.rmtree(subtitle_temp_dir)
                
            return {'message': f'Error processing CSV file: {str(e)}'}, 500

class CSVPlaylistItem(Resource):
    @jwt_required()
    def get(self, playlist_id):
        """Get a specific CSV playlist"""
        if playlist_id not in csv_playlists:
            return {'message': 'CSV Playlist not found'}, 404
            
        return csv_playlists[playlist_id], 200
    
    @jwt_required()
    def delete(self, playlist_id):
        """Delete a CSV playlist"""
        if playlist_id not in csv_playlists:
            return {'message': 'CSV Playlist not found'}, 404
            
        # Delete the playlist
        del csv_playlists[playlist_id]
        
        return {'message': 'CSV Playlist deleted'}, 200

def get_csv_playlist(playlist_id):
    """Helper function to get a CSV playlist by ID"""
    return csv_playlists.get(playlist_id)