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
import pytz

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('ffmpeg_engine')

# Default timezone
DEFAULT_TIMEZONE = 'UTC'

# Import channels module
from .channels import channels, DEFAULT_CHANNEL_ID

# Dictionary to store playout status for each channel
playout_statuses = {}

# Initialize default channel playout status
playout_statuses[DEFAULT_CHANNEL_ID] = {
    'status': 'stopped',  # stopped, playing, paused
    'current_playlist': None,
    'current_item': None,
    'progress': 0,
    'last_updated': None,
    'ffmpeg_process': None,
    'error': None,
    'output_format': None,  # rtmp, srt, or hls
    'timezone': DEFAULT_TIMEZONE,
    'channel_id': DEFAULT_CHANNEL_ID
}

# Dictionary to store FFmpeg processes for each channel
ffmpeg_processes = {}
# Dictionary to store monitor threads for each channel
monitor_threads = {}
# Dictionary to store monitor running flags for each channel
monitor_running_flags = {}

class PlayoutControl(Resource):
    @jwt_required()
    def get(self):
        """Get current playout status"""
        # Get channel_id from query parameters, default to DEFAULT_CHANNEL_ID
        channel_id = request.args.get('channel_id', DEFAULT_CHANNEL_ID)
        
        # Check if the channel exists
        if channel_id not in channels:
            return {'message': 'Channel not found'}, 404
        
        # Initialize playout status for this channel if it doesn't exist
        if channel_id not in playout_statuses:
            playout_statuses[channel_id] = {
                'status': 'stopped',
                'current_playlist': None,
                'current_item': None,
                'progress': 0,
                'last_updated': None,
                'ffmpeg_process': None,
                'error': None,
                'output_format': None,
                'timezone': channels[channel_id].get('timezone', DEFAULT_TIMEZONE),
                'channel_id': channel_id
            }
        
        # Update the last_updated field with the current time
        if playout_statuses[channel_id]['status'] != 'stopped':
            playout_statuses[channel_id]['last_updated'] = datetime.now().isoformat()
        
        return playout_statuses[channel_id], 200
    
    @jwt_required()
    def post(self):
        """Control playout (start, stop, pause)"""
        global ffmpeg_processes, monitor_threads, monitor_running_flags
        
        data = request.get_json()
        
        # Get channel_id from request data, default to DEFAULT_CHANNEL_ID
        channel_id = data.get('channel_id', DEFAULT_CHANNEL_ID)
        
        # Check if the channel exists
        if channel_id not in channels:
            return {'message': 'Channel not found'}, 404
        
        # Initialize playout status for this channel if it doesn't exist
        if channel_id not in playout_statuses:
            playout_statuses[channel_id] = {
                'status': 'stopped',
                'current_playlist': None,
                'current_item': None,
                'progress': 0,
                'last_updated': None,
                'ffmpeg_process': None,
                'error': None,
                'output_format': None,
                'timezone': channels[channel_id].get('timezone', DEFAULT_TIMEZONE),
                'channel_id': channel_id
            }
        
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
            
            # Check if there's already a running process for this channel
            if channel_id in ffmpeg_processes and ffmpeg_processes[channel_id] and ffmpeg_processes[channel_id].poll() is None:
                return {'message': f'Playout for channel {channel_id} is already running'}, 400
            
            # Get the playlist from the playlists dictionary (imported from playlist module)
            from .playlist import playlists
            if data['playlist_id'] not in playlists:
                return {'message': 'Playlist not found'}, 404
            
            playlist = playlists[data['playlist_id']]
            
            # Check if the playlist has items
            if not playlist['items']:
                return {'message': 'Playlist is empty'}, 400
            
            # Get the first item in the playlist
            current_item = playlist['items'][0]
            
            # Get output format from channel settings or request data
            output_format = data.get('output_format', channels[channel_id].get('output_format', 'rtmp')).lower()
            if output_format not in ['rtmp', 'srt', 'hls']:
                logger.warning(f"Unknown output format '{output_format}', defaulting to RTMP")
                output_format = 'rtmp'
                
            # Get timezone from channel settings or request data
            timezone = data.get('timezone', channels[channel_id].get('timezone', DEFAULT_TIMEZONE))
            # Validate timezone
            try:
                pytz.timezone(timezone)
            except pytz.exceptions.UnknownTimeZoneError:
                logger.warning(f"Unknown timezone '{timezone}', defaulting to {DEFAULT_TIMEZONE}")
                timezone = DEFAULT_TIMEZONE
            
            # Start the FFmpeg process for this channel
            try:
                self.start_ffmpeg(playlist, channel_id)
                
                # Update playout status for this channel
                playout_statuses[channel_id]['status'] = 'playing'
                playout_statuses[channel_id]['current_playlist'] = data['playlist_id']
                playout_statuses[channel_id]['current_item'] = current_item
                playout_statuses[channel_id]['progress'] = 0
                playout_statuses[channel_id]['last_updated'] = datetime.now().isoformat()
                playout_statuses[channel_id]['error'] = None
                playout_statuses[channel_id]['output_format'] = output_format
                playout_statuses[channel_id]['timezone'] = timezone
                
                return {'message': f'Playout started with {output_format.upper()} output for channel {channels[channel_id]["name"]}', 'status': playout_statuses[channel_id]}, 200
            except Exception as e:
                logger.error(f"Error starting FFmpeg for channel {channel_id}: {str(e)}")
                playout_statuses[channel_id]['error'] = str(e)
                return {'message': f'Error starting playout: {str(e)}', 'status': playout_statuses[channel_id]}, 500
            
        elif action == 'stop':
            # Stop the FFmpeg process for this channel
            if channel_id in ffmpeg_processes and ffmpeg_processes[channel_id]:
                self.stop_ffmpeg(channel_id)
            
            # Update playout status for this channel
            playout_statuses[channel_id]['status'] = 'stopped'
            playout_statuses[channel_id]['current_item'] = None
            playout_statuses[channel_id]['progress'] = 0
            playout_statuses[channel_id]['output_format'] = None
            playout_statuses[channel_id]['last_updated'] = datetime.now().isoformat()
            
            return {'message': f'Playout stopped for channel {channels[channel_id]["name"]}', 'status': playout_statuses[channel_id]}, 200
            
        elif action == 'pause':
            if playout_statuses[channel_id]['status'] != 'playing':
                return {'message': f'Cannot pause: playout for channel {channels[channel_id]["name"]} is not playing'}, 400
            
            # Pause the FFmpeg process (send SIGSTOP signal)
            if channel_id in ffmpeg_processes and ffmpeg_processes[channel_id] and ffmpeg_processes[channel_id].poll() is None:
                try:
                    if os.name == 'nt':  # Windows
                        # Windows doesn't support SIGSTOP, so we'll use a different approach
                        # For now, we'll just update the status without actually pausing
                        logger.warning("Pause functionality is limited on Windows")
                    else:  # Unix/Linux
                        os.kill(ffmpeg_processes[channel_id].pid, signal.SIGSTOP)
                    
                    playout_statuses[channel_id]['status'] = 'paused'
                    playout_statuses[channel_id]['last_updated'] = datetime.now().isoformat()
                    return {'message': f'Playout paused for channel {channels[channel_id]["name"]}', 'status': playout_statuses[channel_id]}, 200
                except Exception as e:
                    logger.error(f"Error pausing FFmpeg for channel {channel_id}: {str(e)}")
                    playout_statuses[channel_id]['error'] = str(e)
                    return {'message': f'Error pausing playout: {str(e)}', 'status': playout_statuses[channel_id]}, 500
            else:
                return {'message': f'No active FFmpeg process to pause for channel {channels[channel_id]["name"]}' }, 400
            
        elif action == 'resume':
            if playout_statuses[channel_id]['status'] != 'paused':
                return {'message': f'Cannot resume: playout for channel {channels[channel_id]["name"]} is not paused'}, 400
            
            # Resume the FFmpeg process (send SIGCONT signal)
            if channel_id in ffmpeg_processes and ffmpeg_processes[channel_id] and ffmpeg_processes[channel_id].poll() is None:
                try:
                    if os.name == 'nt':  # Windows
                        # Windows doesn't support SIGCONT, so we'll use a different approach
                        # For now, we'll just update the status without actually resuming
                        logger.warning("Resume functionality is limited on Windows")
                    else:  # Unix/Linux
                        os.kill(ffmpeg_processes[channel_id].pid, signal.SIGCONT)
                    
                    playout_statuses[channel_id]['status'] = 'playing'
                    playout_statuses[channel_id]['last_updated'] = datetime.now().isoformat()
                    return {'message': f'Playout resumed for channel {channels[channel_id]["name"]}', 'status': playout_statuses[channel_id]}, 200
                except Exception as e:
                    logger.error(f"Error resuming FFmpeg for channel {channel_id}: {str(e)}")
                    playout_statuses[channel_id]['error'] = str(e)
                    return {'message': f'Error resuming playout: {str(e)}', 'status': playout_statuses[channel_id]}, 500
            else:
                return {'message': f'No active FFmpeg process to resume for channel {channels[channel_id]["name"]}' }, 400
    
    def start_ffmpeg(self, playlist, channel_id):
        """Start the FFmpeg process with the given playlist for a specific channel"""
        global ffmpeg_processes, monitor_threads, monitor_running_flags
        
        # Build the input files list
        input_files = []
        for item in playlist['items']:
            # Get the media item path
            from .media import media_items
            if item['media_id'] in media_items:
                media_path = media_items[item['media_id']]['path']
                input_files.append(media_path)
            else:
                logger.warning(f"Media item {item['media_id']} not found")
        
        if not input_files:
            raise ValueError("No valid media items found in playlist")
        
        # Build the FFmpeg command
        # This is a basic example that concatenates the input files and streams to RTMP, SRT or HLS
        # In a real-world scenario, you would need more complex settings
        
        # Create a temporary concat file
        concat_file = "concat.txt"
        with open(concat_file, "w") as f:
            for input_file in input_files:
                f.write(f"file '{input_file}'\n")
        
        # Get output format from request data or use default
        data = request.get_json()
        output_format = data.get('output_format', 'rtmp').lower() if data else 'rtmp'
        
        # Check for subtitle files
        has_subtitles = False
        subtitle_format = None
        subtitle_files = []
        
        # Get subtitle information from playlist
        if 'has_subtitles' in playlist and playlist['has_subtitles']:
            has_subtitles = True
            subtitle_format = playlist.get('subtitle_format', 'both')
            
            # Collect subtitle files for each media item
            for item in playlist['items']:
                if 'subtitles' in item and item['subtitles']:
                    media_id = item['media_id']
                    if 'dvb' in item['subtitles'] and (subtitle_format == 'dvb' or subtitle_format == 'both'):
                        subtitle_files.append((media_id, item['subtitles']['dvb'], 'dvb'))
                    if 'vtt' in item['subtitles'] and (subtitle_format == 'vtt' or subtitle_format == 'both'):
                        subtitle_files.append((media_id, item['subtitles']['vtt'], 'vtt'))
        
        # Base FFmpeg command with input settings
        ffmpeg_cmd = [
            "ffmpeg",
            "-y",  # Overwrite output files without asking
            "-f", "concat",
            "-safe", "0",
            "-i", concat_file,
            "-c:v", "libx264",  # Video codec
            "-preset", "veryfast",
            "-b:v", "3000k",  # Video bitrate
            "-c:a", "aac",  # Audio codec
            "-b:a", "128k"  # Audio bitrate
        ]
        
        # Add subtitle inputs if available
        if has_subtitles and subtitle_files:
            logger.info(f"Adding {len(subtitle_files)} subtitle files to FFmpeg command")
            
            # For each subtitle file, add it as an input
            for i, (media_id, subtitle_file, format_type) in enumerate(subtitle_files):
                ffmpeg_cmd.extend([
                    "-i", subtitle_file
                ])
                
                # We'll map these inputs later based on the output format
        
        # Check if channel has a logo and add overlay filter if it does
        if channel_id in channels and channels[channel_id].get('logo_path'):
            logo_path = channels[channel_id]['logo_path']
            if logo_path and os.path.exists(logo_path):
                logger.info(f"Adding channel logo overlay from {logo_path}")
                # Add the logo as an input
                ffmpeg_cmd.extend([
                    "-i", logo_path
                ])
                # Add complex filter for overlay
                ffmpeg_cmd.extend([
                    "-filter_complex", "[0:v][1:v] overlay=10:10:enable='between(t,0,999999)'"
                ])
        
        # Configure output based on format
        if output_format == 'rtmp':
            # RTMP output
            output_url = data.get('output_url', "rtmp://localhost/live/stream")
            
            # RTMP doesn't support DVB subtitles well, so we'll skip them
            ffmpeg_cmd.extend([
                "-f", "flv",  # Output format
                output_url
            ])
            logger.info(f"Configured for RTMP output to {output_url}")
            
        elif output_format == 'srt':
            # SRT output
            srt_host = data.get('srt_host', 'localhost')
            srt_port = data.get('srt_port', '1234')
            srt_options = data.get('srt_options', 'latency=200')
            
            # Get PID configuration parameters
            mpegts_service_id = data.get('mpegts_service_id', '100')
            mpegts_transport_stream_id = data.get('mpegts_transport_stream_id', '1')
            mpegts_pmt_start_pid = data.get('mpegts_pmt_start_pid', '1000')
            mpegts_start_pid = data.get('mpegts_start_pid', '2000')
            
            # Get SCTE-35 configuration from channel settings
            scte35_pid = channels[channel_id].get('scte35_pid', '500')
            scte35_provider_id = channels[channel_id].get('scte35_provider_id', '1')
            scte35_event_id = channels[channel_id].get('scte35_event_id', '1')
            
            # Log SCTE-35 configuration
            logger.info(f"Using SCTE-35 configuration: PID={scte35_pid}, Provider ID={scte35_provider_id}, Event ID={scte35_event_id}")
            
            output_url = f"srt://{srt_host}:{srt_port}?{srt_options}"
            
            # Add DVB subtitle mapping for SRT output if available
            if has_subtitles and subtitle_files:
                dvb_subtitle_files = [s for s in subtitle_files if s[2] == 'dvb']
                if dvb_subtitle_files:
                    # Map video and audio streams
                    ffmpeg_cmd.extend([
                        "-map", "0:v",  # Map video from first input
                        "-map", "0:a"   # Map audio from first input
                    ])
                    
                    # Map subtitle streams
                    for i, (_, _, _) in enumerate(dvb_subtitle_files):
                        ffmpeg_cmd.extend([
                            "-map", f"{i+1}:s"  # Map subtitle from each subtitle input
                        ])
                    
                    # Set subtitle codec to DVB
                    ffmpeg_cmd.extend([
                        "-c:s", "dvbsub"  # Use DVB subtitle codec
                    ])
                    
                    # Add stream IDs for video, audio, and subtitle
                    ffmpeg_cmd.extend([
                        "-streamid", "0:v:256",  # Video stream ID
                        "-streamid", "0:a:257",  # Audio stream ID
                        "-streamid", "1:0:300"   # Subtitle stream ID
                    ])
                    
                    # Add metadata for subtitle language
                    ffmpeg_cmd.extend([
                        "-metadata:s:s:0", "language=eng"  # Set subtitle language to English
                    ])
            
            # Add MPEG-TS PID configuration
            ffmpeg_cmd.extend([
                "-mpegts_service_id", mpegts_service_id,
                "-mpegts_transport_stream_id", mpegts_transport_stream_id,
                "-mpegts_pmt_start_pid", mpegts_pmt_start_pid,
                "-mpegts_start_pid", mpegts_start_pid,
                "-scte35", f"0:{scte35_pid}"
            ])
            
            ffmpeg_cmd.extend([
                "-f", "mpegts",  # SRT typically uses MPEG-TS
                output_url
            ])
            logger.info(f"Configured for SRT output to {output_url} with PID configuration")
            
        elif output_format == 'hls':
            # HLS output
            hls_path = data.get('hls_path', 'hls')
            hls_segment_time = data.get('hls_segment_time', '6')  # Default to 6 seconds as per example
            hls_list_size = data.get('hls_list_size', '0')  # Default to 0 (keep all segments)
            
            # Create HLS directory if it doesn't exist
            os.makedirs(hls_path, exist_ok=True)
            
            has_vtt_subtitles = False
            
            # Add WebVTT subtitle mapping for HLS output if available
            if has_subtitles and subtitle_files:
                vtt_subtitle_files = [s for s in subtitle_files if s[2] == 'vtt']
                if vtt_subtitle_files:
                    has_vtt_subtitles = True
                    # Map video and audio streams
                    ffmpeg_cmd.extend([
                        "-map", "0:v",  # Map video from first input
                        "-map", "0:a"   # Map audio from first input
                    ])
                    
                    # Map subtitle streams
                    for i, (_, _, _) in enumerate(vtt_subtitle_files):
                        ffmpeg_cmd.extend([
                            "-map", f"{i+1}:s"  # Map subtitle from each subtitle input
                        ])
                    
                    # Set codec options - copy video and audio, convert subtitles to WebVTT
                    ffmpeg_cmd.extend([
                        "-c:v", "copy",  # Copy video codec
                        "-c:a", "copy",  # Copy audio codec
                        "-c:s", "webvtt"  # Use WebVTT subtitle codec
                    ])
                    
                    # Add metadata for subtitle language
                    ffmpeg_cmd.extend([
                        "-metadata:s:s:0", "language=eng"  # Set subtitle language to English
                    ])
                    
                    # Add var_stream_map for mapping streams to output
                    ffmpeg_cmd.extend([
                        "-var_stream_map", "v:0,a:0,s:0"  # Map video, audio, and subtitle streams
                    ])
            
            # Add HLS specific options
            ffmpeg_cmd.extend([
                "-f", "hls",
                "-hls_time", hls_segment_time,
                "-hls_list_size", hls_list_size
            ])
            
            # Add master playlist name
            ffmpeg_cmd.extend([
                "-master_pl_name", "master.m3u8"
            ])
            
            # Set output path based on whether we have subtitles or not
            if has_vtt_subtitles:
                # When using var_stream_map, use stream_%v.m3u8 format
                output_path = f"{hls_path}/stream_%v.m3u8"
            else:
                # Standard HLS output without subtitles
                ffmpeg_cmd.extend([
                    "-hls_flags", "delete_segments",
                    "-hls_segment_filename", f"{hls_path}/segment_%03d.ts",
                    "-hls_playlist_type", "event"  # Better for VOD content
                ])
                output_path = f"{hls_path}/playlist.m3u8"
            
            # Add the output path to the command
            ffmpeg_cmd.append(output_path)
            
            logger.info(f"Configured for HLS output to {output_path}")
            
        else:
            # Default to RTMP if unknown format
            output_url = "rtmp://localhost/live/stream"
            ffmpeg_cmd.extend([
                "-f", "flv",
                output_url
            ])
            logger.warning(f"Unknown output format '{output_format}', defaulting to RTMP")
        
        logger.info(f"Starting FFmpeg with command: {' '.join(ffmpeg_cmd)}")
        
        try:
            # Start the FFmpeg process
            ffmpeg_process = subprocess.Popen(
                ffmpeg_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )
            
            # Start the monitor thread
            monitor_running = True
            monitor_thread = threading.Thread(target=self.monitor_ffmpeg)
            monitor_thread.daemon = True
            monitor_thread.start()
            
            return ffmpeg_process
        except Exception as e:
            logger.error(f"Error starting FFmpeg: {str(e)}")
            raise
    
    def stop_ffmpeg(self):
        """Stop the FFmpeg process"""
        global ffmpeg_process, monitor_running
        
        if ffmpeg_process:
            logger.info("Stopping FFmpeg process")
            try:
                # Stop the monitor thread
                monitor_running = False
                
                # Terminate the FFmpeg process
                if ffmpeg_process.poll() is None:  # If process is still running
                    ffmpeg_process.terminate()
                    # Give it some time to terminate gracefully
                    time.sleep(1)
                    # If it's still running, kill it
                    if ffmpeg_process.poll() is None:
                        ffmpeg_process.kill()
                
                ffmpeg_process = None
                return True
            except Exception as e:
                logger.error(f"Error stopping FFmpeg: {str(e)}")
                return False
        return True
    
    def monitor_ffmpeg(self):
        """Monitor the FFmpeg process and update the playout status"""
        global ffmpeg_process, monitor_running
        
        logger.info("Starting FFmpeg monitor thread")
        
        while monitor_running and ffmpeg_process and ffmpeg_process.poll() is None:
            try:
                # Read a line from stderr (FFmpeg outputs progress to stderr)
                line = ffmpeg_process.stderr.readline().strip()
                
                if line:
                    logger.debug(f"FFmpeg: {line}")
                    
                    # Parse the line for progress information
                    # This is a simple example, you would need to adapt it to your FFmpeg output
                    if "time=" in line:
                        # Extract the time information
                        time_str = line.split("time=")[1].split(" ")[0]
                        # Convert to seconds
                        try:
                            h, m, s = time_str.split(":")
                            progress_seconds = int(h) * 3600 + int(m) * 60 + float(s)
                            playout_status['progress'] = progress_seconds
                            playout_status['last_updated'] = datetime.now().isoformat()
                        except Exception as e:
                            logger.error(f"Error parsing FFmpeg progress: {str(e)}")
                
                # Sleep a bit to avoid high CPU usage
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"Error in FFmpeg monitor: {str(e)}")
                break
        
        # If we exited the loop because the process ended
        if ffmpeg_process and ffmpeg_process.poll() is not None:
            exit_code = ffmpeg_process.poll()
            logger.info(f"FFmpeg process ended with exit code: {exit_code}")
            
            # Update the playout status
            playout_status['status'] = 'stopped'
            if exit_code != 0:
                # Read any error output
                error_output = ffmpeg_process.stderr.read()
                logger.error(f"FFmpeg error: {error_output}")
                playout_status['error'] = f"FFmpeg exited with code {exit_code}: {error_output}"
            
            # Reset the process
            ffmpeg_process = None
        
        logger.info("FFmpeg monitor thread ended")