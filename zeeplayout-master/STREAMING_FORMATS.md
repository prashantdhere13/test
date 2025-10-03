# Streaming Output Formats

The playout system now supports multiple streaming output formats:

## Supported Formats

1. **RTMP** (Real-Time Messaging Protocol) - Default
2. **SRT** (Secure Reliable Transport)
3. **HLS** (HTTP Live Streaming)

## How to Use

When starting a playout, you can specify the output format and related parameters in the request body:

```json
{
  "action": "start",
  "playlist_id": "your-playlist-id",
  "output_format": "rtmp|srt|hls",
  
  // RTMP specific parameters
  "output_url": "rtmp://your-server/live/stream",
  
  // SRT specific parameters
  "srt_host": "localhost",
  "srt_port": "1234",
  "srt_options": "latency=200",
  
  // HLS specific parameters
  "hls_path": "hls",
  "hls_segment_time": "4"
}
```

## Format Details

### RTMP

RTMP is the default output format and is suitable for streaming to services like YouTube, Facebook Live, or a local RTMP server.

**Parameters:**
- `output_url`: The RTMP URL to stream to (default: "rtmp://localhost/live/stream")

### SRT

SRT is designed for reliable low-latency streaming over unpredictable networks.

**Parameters:**
- `srt_host`: The SRT host to stream to (default: "localhost")
- `srt_port`: The SRT port to use (default: "1234")
- `srt_options`: Additional SRT options (default: "latency=200")

### HLS

HLS creates a playlist and video segments that can be served over HTTP for playback in browsers and media players.

**Parameters:**
- `hls_path`: Directory to store HLS segments and playlist (default: "hls")
- `hls_segment_time`: Duration of each segment in seconds (default: "4")

## Example Usage

### Start RTMP Stream

```json
{
  "action": "start",
  "playlist_id": "123456",
  "output_format": "rtmp",
  "output_url": "rtmp://streaming-server.example.com/live/channel1"
}
```

### Start SRT Stream

```json
{
  "action": "start",
  "playlist_id": "123456",
  "output_format": "srt",
  "srt_host": "srt.example.com",
  "srt_port": "1234",
  "srt_options": "latency=200&pbkeylen=16"
}
```

### Start HLS Stream

```json
{
  "action": "start",
  "playlist_id": "123456",
  "output_format": "hls",
  "hls_path": "public/hls",
  "hls_segment_time": "2"
}
```

## Notes

- When using SRT output format, you can specify the SCTE-35 PID using the `scte35_pid` parameter.
- The default SCTE-35 PID is 500 if not specified.

## SCTE-35 Configuration

When using SRT output format with SCTE-35 markers, you can configure the following SCTE-35 parameters:

```json
{
  "action": "start",
  "playlist_id": "123456",
  "output_format": "srt",
  "srt_host": "srt.example.com",
  "srt_port": "1234",
  "srt_options": "latency=200",
  "scte35_pid": "600",  // Custom SCTE-35 PID (default is 500)
  "scte35_provider_id": "2",  // Custom SCTE-35 Provider ID (default is 1)
  "scte35_event_id": "3"  // Custom SCTE-35 Event ID (default is 1)
}
```

This configuration allows you to control:

- **SCTE-35 PID**: The Program ID used for SCTE-35 markers in the transport stream.
- **Provider ID**: The provider identification for the SCTE-35 metadata, used by downstream systems to identify the source of the SCTE-35 marker.
- **Event ID**: A unique identifier for the SCTE-35 event, used by downstream systems to identify specific ad insertion opportunities.