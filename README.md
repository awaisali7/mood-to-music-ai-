# Mood2Music

AI-based mood-to-music playlist generator using Streamlit and Spotify API.

## Features

- Text-based mood detection
- Spotify playlist recommendations
- 8 supported mood categories
- Web-based interface

## Installation

1. Clone the repository
2. Install dependencies:
   ```
   pip install streamlit requests
   ```
3. Get Spotify API credentials from [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
4. Add your credentials to `mood2music.py`:
   ```python
   SPOTIFY_CLIENT_ID = "your_client_id"
   SPOTIFY_CLIENT_SECRET = "your_client_secret"
   ```
5. Run the application:
   ```
   streamlit run mood2music.py
   ```

## Usage

1. Enter your mood in the text area
2. Click "Generate Playlist"
3. View recommended songs with Spotify links

## Supported Moods

- Happy
- Sad  
- Angry
- Calm
- Energetic
- Romantic
- Tired
- Nostalgic

## Requirements

- Python 3.7+
- Streamlit
- Requests
- Spotify Developer Account
