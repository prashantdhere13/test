from flask import request, jsonify
from flask_restful import Resource
from flask_jwt_extended import jwt_required, get_jwt_identity
import os
import subprocess
import json
import time
import threading
import logging
import signal
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('scte_ffmpeg_engine')

# Global playout status dictionary
scte_playout_status = {
    'status': 'stopped',  # stopped, playing, paused
    'current_playlist': None,
    'current_item': None,
    'progress': 0,
    'last_updated': None,
    'ffmpeg_process': None,
    'error': None,
    'scte_markers': []
}

# Global variable to store the FFmpeg process
scte_ffmpeg_process = None
# Thread for monitoring FFmpeg process
scte_monitor_thread = None
# Flag to control the monitoring thread
scte_monitor_running = False

class SCTEPlayoutControl(Resource):
    @jwt_required()
    def get(self):
        """Get current SCTE playout status"""
        # Update the last_updated field with the current time
        if scte_playout_status['status'] != 'stopped':
            scte_playout_status['last_updated'] = datetime.now().isoformat()
        return scte_playout_status, 200
    
    @jwt_required()
    def post(self):
        """Control SCTE playout (start, stop, pause)"""
        global scte_ffmpeg_process, scte_monitor_thread, scte_monitor_running
        
        data = request.get_json()
        
        # Validate input
        if not data or not data.get('action'):
            return {'message': 'Action is required'}, 400
        
        action = data['action'].lower()
        
        if action not in ['start', 'stop', 'pause', 'resume']:
            return {'message': 'Invalid action'}, 400
        
        # Handle different actions
        if action == 'start':
            if not data.get('playlist_id'):
                return {'message': 'Playlist ID is required to start playout'}, 400
            
            # Check if there's already a running process
            if scte_ffmpeg_process and scte_ffmpeg_process.poll() is None:
                return {'message': 'Playout is already running'}, 400
            
            # Check if it's a CSV playlist
            playlist_type = data.get('playlist_type', 'regular')
            
            if playlist_type == 'csv':
                # Get the playlist from the CSV playlists dictionary
                from .csv_playlist import csv_playlists
                if data['playlist_id'] not in csv_playlists:
                    return {'message': 'CSV Playlist not found'}, 404
                
                playlist = csv_playlists[data['playlist_id']]
            else:
                # Get the playlist from the regular playlists dictionary
                from .playlist import playlists
                if data['playlist_id'] not in playlists:
                    return {'message': 'Playlist not found'}, 404
                
                playlist = playlists[data['playlist_id']]
            
            # Check if the playlist has items
            if not playlist['items']:
                return {'message': 'Playlist is empty'}, 400
            
            # Get the first item in the playlist
            current_item = playlist['items'][0]
            
            # Start the FFmpeg process
            try:
                # Pass the output format and SCTE PID configuration to the FFmpeg process
                output_format = data.get('output_format', 'rtmp')
                scte35_pid = data.get('scte35_pid', '500')  # Default SCTE PID is 500
                
                # Get channel_id if provided
                channel_id = data.get('channel_id', 'default')
                
                self.start_ffmpeg_with_scte(playlist, output_format, scte35_pid, channel_id)
                
                # Update playout status
                scte_playout_status['status'] = 'playing'
                scte_playout_status['current_playlist'] = data['playlist_id']
                scte_playout_status['current_item'] = current_item
                scte_playout_status['progress'] = 0
                scte_playout_status['last_updated'] = datetime.now().isoformat()
                scte_playout_status['error'] = None
                
                # If it's a CSV playlist, extract SCTE markers
                if playlist_type == 'csv':
                    scte_markers = []
                    for item in playlist['items']:
                        if 'cue_point' in item and item['cue_point'] > 0:
                            scte_markers.append({
                                'time': item['cue_point'],
                                'title': item.get('title', 'Ad Break'),
                                'media_id': item.get('media_id', '')
                            })
                    scte_playout_status['scte_markers'] = scte_markers
                
                return {'message': 'SCTE Playout started', 'status': scte_playout_status}, 200
            except Exception as e:
                logger.error(f"Error starting FFmpeg with SCTE: {str(e)}")
                scte_playout_status['error'] = str(e)
                return {'message': f'Error starting SCTE playout: {str(e)}', 'status': scte_playout_status}, 500
            
        elif action == 'stop':
            # Stop the FFmpeg process
            if scte_ffmpeg_process:
                self.stop_ffmpeg()
            
            # Update playout status
            scte_playout_status['status'] = 'stopped'
            scte_playout_status['current_item'] = None
            scte_playout_status['progress'] = 0
            scte_playout_status['last_updated'] = datetime.now().isoformat()
            scte_playout_status['scte_markers'] = []
            
            return {'message': 'SCTE Playout stopped', 'status': scte_playout_status}, 200
            
        elif action == 'pause':
            if scte_playout_status['status'] != 'playing':
                return {'message': 'Cannot pause: SCTE playout is not playing'}, 400
            
            # Pause the FFmpeg process (send SIGSTOP signal)
            if scte_ffmpeg_process and scte_ffmpeg_process.poll() is None:
                try:
                    if os.name == 'nt':  # Windows
                        # Windows doesn't support SIGSTOP, so we'll use a different approach
                        # For now, we'll just update the status without actually pausing
                        logger.warning("Pause functionality is limited on Windows")
                    else:  # Unix/Linux
                        os.kill(scte_ffmpeg_process.pid, signal.SIGSTOP)
                    
                    scte_playout_status['status'] = 'paused'
                    scte_playout_status['last_updated'] = datetime.now().isoformat()
                    return {'message': 'SCTE Playout paused', 'status': scte_playout_status}, 200
                except Exception as e:
                    logger.error(f"Error pausing FFmpeg: {str(e)}")
                    scte_playout_status['error'] = str(e)
                    return {'message': f'Error pausing SCTE playout: {str(e)}', 'status': scte_playout_status}, 500
            else:
                return {'message': 'No active FFmpeg process to pause'}, 400
            
        elif action == 'resume':
            if scte_playout_status['status'] != 'paused':
                return {'message': 'Cannot resume: SCTE playout is not paused'}, 400
            
            # Resume the FFmpeg process (send SIGCONT signal)
            if scte_ffmpeg_process and scte_ffmpeg_process.poll() is None:
                try:
                    if os.name == 'nt':  # Windows
                        # Windows doesn't support SIGCONT, so we'll use a different approach
                        # For now, we'll just update the status without actually resuming
                        logger.warning("Resume functionality is limited on Windows")
                    else:  # Unix/Linux
                        os.kill(scte_ffmpeg_process.pid, signal.SIGCONT)
                    
                    scte_playout_status['status'] = 'playing'
                    scte_playout_status['last_updated'] = datetime.now().isoformat()
                    return {'message': 'SCTE Playout resumed', 'status': scte_playout_status}, 200
                except Exception as e:
                    logger.error(f"Error resuming FFmpeg: {str(e)}")
                    scte_playout_status['error'] = str(e)
                    return {'message': f'Error resuming SCTE playout: {str(e)}', 'status': scte_playout_status}, 500
            else:
                return {'message': 'No active FFmpeg process to resume'}, 400
    
    def start_ffmpeg_with_scte(self, playlist, output_format='rtmp', scte35_pid='500', channel_id='default'):
        """Start the FFmpeg process with SCTE-35 markers based on the given playlist
        
        Args:
            playlist: The playlist to play
            output_format: The output format (rtmp, srt, hls)
            scte35_pid: The PID to use for SCTE-35 markers (default: 500)
            channel_id: The channel ID to use (default: 'default')
        """
        global scte_ffmpeg_process, scte_monitor_thread, scte_monitor_running
        
        # Build the input files list
        input_files = []
        scte_markers = []
        
        # Check if this is a CSV playlist with SCTE markers
        has_scte_markers = False
        for item in playlist['items']:
            # Check if this is a live event
            if item.get('event_type') == 'live' and item.get('source_url'):
                # For live events, use the source_url directly with the specified protocol
                input_protocol = item.get('input_protocol', 'rtmp').lower()
                input_files.append({
                    'type': 'live',
                    'protocol': input_protocol,
                    'url': item['source_url'],
                    'media_id': item['media_id']
                })
                
                # If this item has a cue point, add it to the SCTE markers list
                if 'cue_point' in item and item['cue_point'] > 0:
                    has_scte_markers = True
                    scte_markers.append({
                        'time': item['cue_point'],
                        'title': item.get('title', 'Ad Break'),
                        'media_id': item['media_id']
                    })
            else:
                # For recorded events, get the media item path
                from .media import media_items
                if item['media_id'] in media_items:
                    media_path = media_items[item['media_id']]['path']
                    input_files.append({
                        'type': 'recorded',
                        'path': media_path,
                        'media_id': item['media_id']
                    })
                    
                    # If this item has a cue point, add it to the SCTE markers list
                    if 'cue_point' in item and item['cue_point'] > 0:
                        has_scte_markers = True
                        scte_markers.append({
                            'time': item['cue_point'],
                            'title': item.get('title', 'Ad Break'),
                            'media_id': item['media_id']
                        })
                else:
                    logger.warning(f"Media item {item['media_id']} not found")
        
        if not input_files:
            raise ValueError("No valid media items found in playlist")
        
        # Build the FFmpeg command based on the output format
        if output_format == 'rtmp':
            # Default RTMP output
            output_url = "rtmp://localhost/live/stream"
        elif output_format == 'srt':
            # SRT output
            srt_host = "localhost"
            srt_port = "1234"
            srt_options = "latency=200"
            output_url = f"srt://{srt_host}:{srt_port}?{srt_options}"
        elif output_format == 'hls':
            # HLS output
            hls_path = "hls"
            # Create HLS directory if it doesn't exist
            os.makedirs(hls_path, exist_ok=True)
            output_url = f"{hls_path}/playlist.m3u8"
        else:
            # Default to RTMP if unknown format
            output_url = "rtmp://localhost/live/stream"
            output_format = 'rtmp'
        
        ffmpeg_cmd = [
            "ffmpeg",
            "-y",  # Overwrite output files without asking
        ]
        
        # Check if channel has a logo and add overlay filter if it does
        from .channels import channels
        if channel_id in channels and channels[channel_id].get('logo_path'):
            logo_path = channels[channel_id]['logo_path']
            if logo_path and os.path.exists(logo_path):
                logger.info(f"Adding channel logo overlay from {logo_path}")
                # We'll add the logo as an input after the main input is added
        
        # Handle different input types
        if all(item['type'] == 'recorded' for item in input_files):
            # If all inputs are recorded files, use concat demuxer
            concat_file = "concat.txt"
            with open(concat_file, "w") as f:
                for input_item in input_files:
                    f.write(f"file '{input_item['path']}'\n")
            
            ffmpeg_cmd.extend([
                "-f", "concat",
                "-safe", "0",
                "-i", concat_file,
            ])
        else:
            # If we have mixed inputs or live inputs, handle each input separately
            for i, input_item in enumerate(input_files):
                if input_item['type'] == 'live':
                    # For live inputs, use the URL directly with appropriate protocol options
                    if input_item.get('protocol') == 'srt':
                        # Add SRT specific options if needed
                        ffmpeg_cmd.extend([
                            "-i", input_item['url']
                        ])
                    else:  # Default to RTMP
                        ffmpeg_cmd.extend([
                            "-i", input_item['url']
                        ])
                else:
                    # For recorded inputs, use the file path
                    ffmpeg_cmd.extend([
                        "-i", input_item['path']
                    ])
            
            # If we have multiple inputs, we need to use the complex filter to concatenate them
            if len(input_files) > 1:
                filter_complex = []
                for i in range(len(input_files)):
                    filter_complex.append(f"[{i}:v:0][{i}:a:0]")
                filter_complex.append(f"concat=n={len(input_files)}:v=1:a=1[outv][outa]")
                
                ffmpeg_cmd.extend([
                    "-filter_complex", ''.join(filter_complex),
                    "-map", "[outv]",
                    "-map", "[outa]"
                ])
        
        # If we have SCTE markers, add the necessary filters
        if has_scte_markers:
            # Sort markers by time
            scte_markers.sort(key=lambda x: x['time'])
            
            # Add metadata for SCTE-35 markers
            # This uses the FFmpeg metadata filter to insert SCTE-35 markers
            metadata_filters = []
            for marker in scte_markers:
                # Format the SCTE-35 marker with proper metadata
                # Get SCTE-35 metadata from channel configuration
                from .channels import channels
                provider_id = channels[channel_id].get('scte35_provider_id', '1')
                event_id = channels[channel_id].get('scte35_event_id', '1')
                
                # Create SCTE-35 data with provider ID and event ID
                scte35_data = f"SCTE35_MARKER_{marker['media_id']}_PROVIDER_{provider_id}_EVENT_{event_id}"
                
                # Add metadata filter for this marker
                metadata_filters.append(
                    f"metadata=key=SCTE35_MARKER:value='{scte35_data}':timestamp={marker['time']}"
                )
            
            # Add the metadata filters to the FFmpeg command
            if metadata_filters:
                ffmpeg_cmd.extend([
                    "-vf", ",".join(metadata_filters),
                ])
        
        # Add logo input if available
        has_logo = False
        if channel_id in channels and channels[channel_id].get('logo_path'):
            logo_path = channels[channel_id]['logo_path']
            if logo_path and os.path.exists(logo_path):
                logger.info(f"Adding channel logo overlay from {logo_path}")
                # Add the logo as an input
                ffmpeg_cmd.extend([
                    "-i", logo_path
                ])
                has_logo = True
        
        # Add output encoding parameters based on the output format
        if output_format == 'rtmp':
            # If we have a logo, add the overlay filter
            if has_logo:
                # The logo input is the last input, so its index is the number of inputs - 1
                logo_input_index = len(input_files) + (1 if has_scte_markers else 0)
                ffmpeg_cmd.extend([
                    "-filter_complex", f"[0:v][{logo_input_index}:v] overlay=10:10:enable='between(t,0,999999)' [v]",
                    "-map", "[v]",
                    "-map", "0:a"
                ])
                
            ffmpeg_cmd.extend([
                "-c:v", "libx264",  # Video codec
                "-preset", "veryfast",
                "-b:v", "3000k",  # Video bitrate
                "-c:a", "aac",  # Audio codec
                "-b:a", "128k",  # Audio bitrate
                "-f", "flv",  # Output format
                output_url
            ])
        elif output_format == 'srt':
            # For SRT, we use MPEG-TS format with PID configuration
            ffmpeg_cmd.extend([
                "-c:v", "libx264",  # Video codec
                "-preset", "veryfast",
                "-b:v", "3000k",  # Video bitrate
                "-c:a", "aac",  # Audio codec
                "-b:a", "128k",  # Audio bitrate
                # Add MPEG-TS PID configuration
                "-mpegts_service_id", "100",
                "-mpegts_transport_stream_id", "1",
                "-mpegts_pmt_start_pid", "1000",
                "-mpegts_start_pid", "2000",
                "-scte35", f"0:{scte35_pid}",  # Use the provided SCTE PID
                "-f", "mpegts",  # SRT typically uses MPEG-TS
                output_url
            ])
            logger.info(f"Configured for SRT output to {output_url} with SCTE PID {scte35_pid}")
        elif output_format == 'hls':
            ffmpeg_cmd.extend([
                "-c:v", "libx264",  # Video codec
                "-preset", "veryfast",
                "-b:v", "3000k",  # Video bitrate
                "-c:a", "aac",  # Audio codec
                "-b:a", "128k",  # Audio bitrate
                "-hls_time", "4",  # Segment duration in seconds
                "-hls_list_size", "0",  # Keep all segments
                "-hls_segment_filename", "hls/segment_%03d.ts",
                "-f", "hls",  # HLS format
                output_url
            ])
        else:
            # Default to RTMP if unknown format
            ffmpeg_cmd.extend([
                "-c:v", "libx264",  # Video codec
                "-preset", "veryfast",
                "-b:v", "3000k",  # Video bitrate
                "-c:a", "aac",  # Audio codec
                "-b:a", "128k",  # Audio bitrate
                "-f", "flv",  # Output format
                output_url
            ])
        
        logger.info(f"Starting FFmpeg with SCTE markers: {' '.join(ffmpeg_cmd)}")
        
        try:
            # Start the FFmpeg process
            scte_ffmpeg_process = subprocess.Popen(
                ffmpeg_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )
            
            # Start the monitor thread
            scte_monitor_running = True
            scte_monitor_thread = threading.Thread(target=self.monitor_ffmpeg)
            scte_monitor_thread.daemon = True
            scte_monitor_thread.start()
            
            return scte_ffmpeg_process
        except Exception as e:
            logger.error(f"Error starting FFmpeg with SCTE: {str(e)}")
            raise
    
    def stop_ffmpeg(self):
        """Stop the FFmpeg process"""
        global scte_ffmpeg_process, scte_monitor_running
        
        if scte_ffmpeg_process:
            logger.info("Stopping FFmpeg process")
            try:
                # Stop the monitor thread
                scte_monitor_running = False
                
                # Terminate the FFmpeg process
                if scte_ffmpeg_process.poll() is None:  # If process is still running
                    scte_ffmpeg_process.terminate()
                    # Give it some time to terminate gracefully
                    time.sleep(1)
                    # If it's still running, kill it
                    if scte_ffmpeg_process.poll() is None:
                        scte_ffmpeg_process.kill()
                
                scte_ffmpeg_process = None
                return True
            except Exception as e:
                logger.error(f"Error stopping FFmpeg: {str(e)}")
                return False
        return True
    
    def monitor_ffmpeg(self):
        """Monitor the FFmpeg process and update the playout status"""
        global scte_ffmpeg_process, scte_monitor_running
        
        logger.info("Starting FFmpeg monitor thread")
        
        while scte_monitor_running and scte_ffmpeg_process and scte_ffmpeg_process.poll() is None:
            try:
                # Read a line from stderr (FFmpeg outputs progress to stderr)
                line = scte_ffmpeg_process.stderr.readline().strip()
                
                if line:
                    logger.debug(f"FFmpeg: {line}")
                    
                    # Parse the line for progress information
                    if "time=" in line:
                        # Extract the time information
                        time_str = line.split("time=")[1].split(" ")[0]
                        # Convert to seconds
                        try:
                            h, m, s = time_str.split(":")
                            progress_seconds = int(h) * 3600 + int(m) * 60 + float(s)
                            scte_playout_status['progress'] = progress_seconds
                            scte_playout_status['last_updated'] = datetime.now().isoformat()
                            
                            # Check if we've reached any SCTE markers
                            for marker in scte_playout_status.get('scte_markers', []):
                                if abs(marker['time'] - progress_seconds) < 0.5:  # Within half a second
                                    logger.info(f"SCTE marker reached at {progress_seconds}s: {marker['title']}")
                        except Exception as e:
                            logger.error(f"Error parsing FFmpeg progress: {str(e)}")
                
                # Sleep a bit to avoid high CPU usage
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"Error in FFmpeg monitor: {str(e)}")
                break
        
        # If we exited the loop because the process ended
        if scte_ffmpeg_process and scte_ffmpeg_process.poll() is not None:
            exit_code = scte_ffmpeg_process.poll()
            logger.info(f"FFmpeg process ended with exit code: {exit_code}")
            
            # Update the playout status
            scte_playout_status['status'] = 'stopped'
            if exit_code != 0:
                # Read any error output
                error_output = scte_ffmpeg_process.stderr.read()
                logger.error(f"FFmpeg error: {error_output}")
                scte_playout_status['error'] = f"FFmpeg exited with code {exit_code}: {error_output}"
            
            # Reset the process
            scte_ffmpeg_process = None
        
        logger.info("FFmpeg monitor thread ended")