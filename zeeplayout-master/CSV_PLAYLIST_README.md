# CSV Playlist with SCTE Markers

This extension to the FFPlayout system allows you to create playlists from CSV files that include SCTE-35 marker information for ad slate insertion.

## CSV File Format

The CSV file must include the following columns:

- **asset_id**: The ID of the media asset to play
- **duration**: The duration of the content in seconds
- **cue_point**: The time in seconds when the SCTE marker should be inserted
- **title**: The title of the content segment
- **event_type** (optional): The type of event - 'recorded' (default) or 'live'
- **input_protocol** (optional): The protocol for live stream input - 'rtmp' or 'srt' (required when event_type is 'live')
- **source_url** (optional): The URL for live stream input (required when event_type is 'live')

Example CSV format:

```
asset_id,duration,cue_point,title,event_type,input_protocol,source_url
asset001,120,30,News Segment 1,recorded,,
asset002,180,60,Sports Highlight,recorded,,
asset003,240,120,Weather Report,recorded,,
asset004,300,180,Entertainment News,recorded,,
asset005,150,90,Breaking News,recorded,,
live001,1800,900,Live Sports Event,live,rtmp,rtmp://example.com/live/stream1
live002,1800,900,Live News Event,live,srt,srt://example.com:1234?latency=200
```

Note: For recorded events, the `event_type` can be omitted (defaults to 'recorded') and `input_protocol` and `source_url` should be empty. For live events, all three fields are required.

## How It Works

1. **Upload CSV File**: Use the CSV Playlist Upload page to upload your CSV file.
2. **Playlist Creation**: The system will parse the CSV and create a playlist with SCTE marker information.
3. **Playout with SCTE Markers**: When you start playout, the system will insert SCTE-35 markers at the specified cue points.
4. **Ad Slate Insertion**: These SCTE-35 markers can be used by downstream systems to trigger ad slate insertion.

## SCTE-35 Implementation

The system uses FFmpeg's metadata filter to insert SCTE-35 markers at the specified cue points. When the playout reaches a cue point, an SCTE-35 marker is inserted into the stream, which can be detected by downstream systems for ad insertion.

## API Endpoints

### CSV Playlist Endpoints

- `GET /api/csv-playlists`: Get all CSV playlists
- `POST /api/csv-playlists`: Upload a new CSV playlist
- `GET /api/csv-playlists/<playlist_id>`: Get a specific CSV playlist
- `DELETE /api/csv-playlists/<playlist_id>`: Delete a CSV playlist

### SCTE Playout Endpoints

- `GET /api/scte-playout`: Get current SCTE playout status
- `POST /api/scte-playout`: Control SCTE playout (start, stop, pause, resume)

## Frontend Components

- **CSV Playlist List**: View and manage uploaded CSV playlists
- **CSV Playlist Upload**: Upload new CSV files with SCTE marker information
- **Dashboard Integration**: Start playout with SCTE markers directly from the dashboard

## Technical Implementation

The SCTE marker insertion is implemented using FFmpeg's metadata filter. When a CSV playlist is played out, the system extracts the cue points and creates appropriate metadata filters to insert SCTE-35 markers at those points in the stream.

Example FFmpeg command with SCTE marker insertion:

```
ffmpeg -i input.mp4 -vf "metadata=key=SCTE35_MARKER:value='SCTE35_DATA':timestamp=30" -c:v libx264 -c:a aac output.mp4
```

This inserts a SCTE-35 marker at the 30-second mark in the stream.