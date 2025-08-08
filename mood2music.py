import streamlit as st
import requests
import base64
import json
import re
import random
from typing import Dict, List, Tuple
import time

# Configure Streamlit page
st.set_page_config(
    page_title="Mood2Music 🎵",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded"
)

class MoodDetector:
    """Simple rule-based mood detection from text input"""
    
    def __init__(self):
        # Define mood keywords and their associated audio features
        self.mood_patterns = {
            'happy': {
                'keywords': ['happy', 'joy', 'excited', 'cheerful', 'upbeat', 'energetic', 'positive', 'great', 'amazing', 'wonderful'],
                'features': {'valence': 0.8, 'energy': 0.7, 'danceability': 0.7, 'tempo': 120}
            },
            'sad': {
                'keywords': ['sad', 'depressed', 'down', 'blue', 'melancholy', 'heartbroken', 'lonely', 'crying', 'hurt'],
                'features': {'valence': 0.2, 'energy': 0.3, 'danceability': 0.3, 'tempo': 70}
            },
            'angry': {
                'keywords': ['angry', 'mad', 'furious', 'rage', 'frustrated', 'annoyed', 'pissed', 'hate'],
                'features': {'valence': 0.3, 'energy': 0.9, 'danceability': 0.6, 'tempo': 140}
            },
            'calm': {
                'keywords': ['calm', 'peaceful', 'relaxed', 'serene', 'tranquil', 'zen', 'chill', 'mellow'],
                'features': {'valence': 0.6, 'energy': 0.4, 'danceability': 0.4, 'tempo': 80}
            },
            'energetic': {
                'keywords': ['energetic', 'pumped', 'hyped', 'motivated', 'active', 'workout', 'gym', 'running'],
                'features': {'valence': 0.8, 'energy': 0.9, 'danceability': 0.8, 'tempo': 130}
            },
            'romantic': {
                'keywords': ['love', 'romantic', 'crush', 'valentine', 'date', 'intimate', 'passion'],
                'features': {'valence': 0.7, 'energy': 0.5, 'danceability': 0.6, 'tempo': 90}
            },
            'nostalgic': {
                'keywords': ['nostalgic', 'memories', 'past', 'remember', 'miss', 'throwback', 'old'],
                'features': {'valence': 0.5, 'energy': 0.4, 'danceability': 0.4, 'tempo': 85}
            },
            'tired': {
                'keywords': ['tired', 'exhausted', 'sleepy', 'fatigue', 'worn out', 'drained'],
                'features': {'valence': 0.4, 'energy': 0.2, 'danceability': 0.3, 'tempo': 65}
            }
        }
    
    def detect_mood(self, text: str) -> Tuple[str, Dict]:
        """Detect mood from text input"""
        text = text.lower()
        mood_scores = {}
        
        for mood, data in self.mood_patterns.items():
            score = 0
            for keyword in data['keywords']:
                if keyword in text:
                    score += 1
            mood_scores[mood] = score
        
        # Get the mood with highest score
        if max(mood_scores.values()) == 0:
            # Default to calm if no mood detected
            return 'calm', self.mood_patterns['calm']['features']
        
        detected_mood = max(mood_scores, key=mood_scores.get)
        return detected_mood, self.mood_patterns[detected_mood]['features']

class SpotifyAPI:
    """Handle Spotify Web API interactions"""
    
    def __init__(self):
        self.access_token = None
        self.token_expires_at = None
    
    def get_access_token(self, client_id: str, client_secret: str) -> bool:
        """Get access token using Client Credentials flow"""
        try:
            # Encode credentials
            credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
            
            headers = {
                'Authorization': f'Basic {credentials}',
                'Content-Type': 'application/x-www-form-urlencoded'
            }
            
            data = {'grant_type': 'client_credentials'}
            
            response = requests.post(
                'https://accounts.spotify.com/api/token',
                headers=headers,
                data=data,
                timeout=10
            )
            
            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data['access_token']
                self.token_expires_at = time.time() + token_data['expires_in']
                return True
            else:
                st.error(f"Failed to get access token: {response.status_code}")
                return False
                
        except Exception as e:
            st.error(f"Error getting access token: {str(e)}")
            return False
    
    def is_token_valid(self) -> bool:
        """Check if current token is still valid"""
        return (self.access_token is not None and 
                self.token_expires_at is not None and 
                time.time() < self.token_expires_at - 60)  # 60 second buffer
    
    def search_tracks(self, query: str, limit: int = 20) -> List[Dict]:
        """Search for tracks on Spotify"""
        if not self.is_token_valid():
            return []
        
        try:
            headers = {'Authorization': f'Bearer {self.access_token}'}
            params = {
                'q': query,
                'type': 'track',
                'limit': limit,
                'market': 'US'
            }
            
            response = requests.get(
                'https://api.spotify.com/v1/search',
                headers=headers,
                params=params,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('tracks', {}).get('items', [])
            else:
                st.error(f"Search failed: {response.status_code}")
                return []
                
        except Exception as e:
            st.error(f"Error searching tracks: {str(e)}")
            return []
    
    def get_recommendations(self, mood_features: Dict, limit: int = 20) -> List[Dict]:
        """Get track recommendations based on mood features"""
        if not self.is_token_valid():
            return []
        
        try:
            headers = {'Authorization': f'Bearer {self.access_token}'}
            
            # Try multiple approaches for getting recommendations
            
            # Approach 1: Use seed genres (most common genres)
            seed_genres = ['pop', 'rock', 'indie', 'electronic', 'hip-hop', 'alternative', 'dance', 'folk']
            selected_genres = random.sample(seed_genres, min(2, len(seed_genres)))
            
            params = {
                'seed_genres': ','.join(selected_genres),
                'limit': min(limit, 50),  # Spotify max is 100, but let's be conservative
                'target_valence': mood_features.get('valence', 0.5),
                'target_energy': mood_features.get('energy', 0.5),
                'target_danceability': mood_features.get('danceability', 0.5),
                'target_tempo': mood_features.get('tempo', 100),
            }
            
            response = requests.get(
                'https://api.spotify.com/v1/recommendations',
                headers=headers,
                params=params,
                timeout=15
            )
            
            if response.status_code == 200:
                data = response.json()
                tracks = data.get('tracks', [])
                if tracks:
                    return tracks
            else:
                st.warning(f"Genre-based recommendations failed: {response.status_code}")
            
            # Approach 2: Fallback to popular seed tracks
            return self._get_fallback_recommendations(mood_features, limit)
                
        except Exception as e:
            st.error(f"Error getting recommendations: {str(e)}")
            return self._get_fallback_recommendations(mood_features, limit)
    
    def _get_fallback_recommendations(self, mood_features: Dict, limit: int = 20) -> List[Dict]:
        """Fallback method using search instead of recommendations API"""
        try:
            # Define mood-based search queries
            mood_queries = {
                'happy': ['happy songs', 'upbeat music', 'feel good hits', 'pop hits'],
                'sad': ['sad songs', 'melancholy music', 'heartbreak songs', 'emotional ballads'],
                'angry': ['rock music', 'metal songs', 'aggressive music', 'punk rock'],
                'calm': ['chill music', 'relaxing songs', 'ambient music', 'peaceful songs'],
                'energetic': ['workout music', 'high energy songs', 'dance hits', 'pump up songs'],
                'romantic': ['love songs', 'romantic music', 'date night playlist', 'slow dance'],
                'nostalgic': ['classic hits', '90s music', 'throwback songs', 'oldies'],
                'tired': ['soft music', 'sleepy songs', 'lullabies', 'quiet music']
            }
            
            # Determine which mood category to use
            valence = mood_features.get('valence', 0.5)
            energy = mood_features.get('energy', 0.5)
            
            if valence > 0.7 and energy > 0.7:
                query_list = mood_queries['happy']
            elif valence < 0.3:
                query_list = mood_queries['sad']
            elif energy > 0.8:
                query_list = mood_queries['energetic']
            elif energy < 0.3:
                query_list = mood_queries['tired']
            else:
                query_list = mood_queries['calm']
            
            # Search for tracks
            all_tracks = []
            for query in query_list[:2]:  # Use first 2 queries
                tracks = self.search_tracks(query, limit=10)
                all_tracks.extend(tracks)
            
            # Remove duplicates and limit results
            seen_ids = set()
            unique_tracks = []
            for track in all_tracks:
                if track.get('id') not in seen_ids and len(unique_tracks) < limit:
                    seen_ids.add(track.get('id'))
                    unique_tracks.append(track)
            
            return unique_tracks[:limit]
            
        except Exception as e:
            st.error(f"Fallback method failed: {str(e)}")
            return []

def display_track(track: Dict, index: int):
    """Display a single track in the playlist"""
    try:
        col1, col2 = st.columns([1, 4])
        
        with col1:
            # Display album cover
            if track.get('album', {}).get('images'):
                image_url = track['album']['images'][0]['url']
                st.image(image_url, width=80)
        
        with col2:
            # Track info
            track_name = track.get('name', 'Unknown Track')
            artists = ', '.join([artist['name'] for artist in track.get('artists', [])])
            album_name = track.get('album', {}).get('name', 'Unknown Album')
            
            st.write(f"**{index}. {track_name}**")
            st.write(f"👤 {artists}")
            st.write(f"💿 {album_name}")
            
            # Add Spotify link if available
            if track.get('external_urls', {}).get('spotify'):
                st.markdown(f"[🎵 Listen on Spotify]({track['external_urls']['spotify']})")
            
            st.divider()
            
    except Exception as e:
        st.error(f"Error displaying track: {str(e)}")

def main():
    # App header
    st.title("🎵 Mood2Music")
    st.markdown("### AI-Powered Mood-to-Music Playlist Generator")
    st.markdown("Tell me how you're feeling, and I'll create the perfect playlist for your mood!")
    
    # Initialize session state
    if 'spotify_api' not in st.session_state:
        st.session_state.spotify_api = SpotifyAPI()
    if 'mood_detector' not in st.session_state:
        st.session_state.mood_detector = MoodDetector()
    
    # ================================
    # 🔑 ADD YOUR SPOTIFY CREDENTIALS HERE
    # ================================
    SPOTIFY_CLIENT_ID = "b3053139bdb647a28cb076670a4f8b51"
    SPOTIFY_CLIENT_SECRET = "a7344cdfc60646cb8f189f3cc8c9cdd7"
    
    # Auto-connect to Spotify on app start
    if not st.session_state.spotify_api.is_token_valid():
        if SPOTIFY_CLIENT_ID != "your_client_id_here" and SPOTIFY_CLIENT_SECRET != "your_client_secret_here":
            with st.spinner("🔌 Connecting to Spotify..."):
                success = st.session_state.spotify_api.get_access_token(SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET)
                if success:
                    st.success("✅ Connected to Spotify!", icon="🎵")
                else:
                    st.error("❌ Failed to connect to Spotify. Check your credentials in the code.")
        else:
            st.error("🔑 Please add your Spotify credentials in the code!")
            st.markdown("""
            **To set up:**
            1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
            2. Create a new app
            3. Copy your Client ID and Client Secret
            4. Replace the credentials in the code (lines ~175-176)
            """)
    
    # Sidebar for connection status
    with st.sidebar:
        st.header("🎵 Spotify Status")
        if st.session_state.spotify_api.is_token_valid():
            st.success("🟢 Spotify Connected")
            if st.button("🔄 Refresh Connection"):
                st.session_state.spotify_api.get_access_token(SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET)
                st.rerun()
        else:
            st.error("🔴 Spotify Not Connected")
        
        st.markdown("---")
        st.header("📝 About")
        st.markdown("""
        **How it works:**
        1. Describe your mood
        2. AI detects your emotion
        3. Spotify finds matching songs
        4. Enjoy your personalized playlist!
        """)
        
        st.header("🎭 Supported Moods")
        st.markdown("""
        - 😊 Happy / Joyful
        - 😢 Sad / Melancholy  
        - 😠 Angry / Frustrated
        - 😌 Calm / Peaceful
        - ⚡ Energetic / Pumped
        - ❤️ Romantic / Loving
        - 😴 Tired / Sleepy
        - 🌅 Nostalgic / Reflective
        """)
    
    # Main app interface
    col1, col2 = st.columns([2, 3])
    
    with col1:
        st.header("💭 How are you feeling?")
        
        # Mood input
        mood_text = st.text_area(
            "Describe your current mood:",
            placeholder="e.g., I feel happy and energetic today!\nI'm a bit sad and want something mellow...",
            height=120
        )
        
        # Quick mood buttons
        st.markdown("**Or choose a quick mood:**")
        mood_buttons = st.columns(4)
        quick_moods = ["😊 Happy", "😢 Sad", "😠 Angry", "😌 Calm", "⚡ Energetic", "❤️ Romantic", "😴 Tired", "🌅 Nostalgic"]
        
        for i, mood_btn in enumerate(quick_moods):
            if i < 4:
                col = mood_buttons[i]
            else:
                col = mood_buttons[i-4]
            
            if col.button(mood_btn, key=f"mood_{i}"):
                mood_text = mood_btn.split(' ', 1)[1].lower()
        
        # Generate playlist button
        generate_playlist = st.button("🎵 Generate My Playlist!", type="primary")
    
    with col2:
        st.header("🎶 Your Personalized Playlist")
        
        if generate_playlist:
            if not mood_text.strip():
                st.warning("Please describe your mood first!")
            elif not st.session_state.spotify_api.is_token_valid():
                st.error("Please connect to Spotify first using the sidebar!")
            else:
                with st.spinner("Analyzing your mood and finding perfect tracks..."):
                    # Detect mood
                    detected_mood, mood_features = st.session_state.mood_detector.detect_mood(mood_text)
                    
                    # Display detected mood
                    st.info(f"🎯 **Detected Mood:** {detected_mood.title()}")
                    
                    # Get recommendations
                    recommendations = st.session_state.spotify_api.get_recommendations(
                        mood_features, limit=15
                    )
                    
                    if recommendations:
                        st.success(f"🎉 Found {len(recommendations)} perfect tracks for you!")
                        
                        # Display mood characteristics
                        with st.expander("🔍 Mood Analysis Details"):
                            col_a, col_b = st.columns(2)
                            with col_a:
                                st.metric("Happiness", f"{mood_features.get('valence', 0.5):.1f}")
                                st.metric("Energy", f"{mood_features.get('energy', 0.5):.1f}")
                            with col_b:
                                st.metric("Danceability", f"{mood_features.get('danceability', 0.5):.1f}")
                                st.metric("Tempo", f"{mood_features.get('tempo', 100):.0f} BPM")
                        
                        st.markdown("---")
                        
                        # Display playlist
                        for i, track in enumerate(recommendations, 1):
                            display_track(track, i)
                    else:
                        st.error("Sorry, couldn't find recommendations. Try again!")
        else:
            # Show placeholder content
            st.info("🎭 Enter your mood above to get started!")
            st.markdown("""
            **Examples of mood descriptions:**
            - "I'm feeling super happy and want to dance!"
            - "Having a rough day, need something calming"
            - "Feeling nostalgic about old memories"
            - "Need motivation for my workout"
            - "In a romantic mood tonight"
            """)
    
    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: #666;'>
        Made with ❤️ using Streamlit and Spotify Web API<br>
        🎵 Discover new music based on your emotions!
        </div>
        """,
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()