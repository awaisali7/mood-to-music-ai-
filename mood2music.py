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
    initial_sidebar_state="collapsed"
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

def display_track_beautiful(track: Dict, index: int):
    """Display a single track with beautiful styling"""
    try:
        # Create beautiful track card
        st.markdown(f"""
        <div class="track-card">
            <div style="display: flex; align-items: center; gap: 1rem;">
                <div style="flex-shrink: 0;">
                    <img src="{track.get('album', {}).get('images', [{}])[0].get('url', '')}" 
                         style="width: 80px; height: 80px; border-radius: 10px; object-fit: cover;" />
                </div>
                <div style="flex-grow: 1;">
                    <h4 style="margin: 0; color: #2c3e50;">🎵 {track.get('name', 'Unknown Track')}</h4>
                    <p style="margin: 0.5rem 0; color: #34495e; font-weight: 500;">
                        👤 {', '.join([artist['name'] for artist in track.get('artists', [])])}
                    </p>
                    <p style="margin: 0; color: #7f8c8d;">
                        💿 {track.get('album', {}).get('name', 'Unknown Album')}
                    </p>
                    <div style="margin-top: 0.5rem;">
                        <a href="{track.get('external_urls', {}).get('spotify', '#')}" 
                           target="_blank" 
                           style="background: #1DB954; color: white; padding: 0.3rem 0.8rem; 
                                  border-radius: 20px; text-decoration: none; font-size: 0.9rem;">
                            🎧 Play on Spotify
                        </a>
                    </div>
                </div>
                <div style="flex-shrink: 0; font-size: 1.5rem; color: #e74c3c; font-weight: bold;">
                    #{index}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
    except Exception as e:
        st.error(f"Error displaying track: {str(e)}")

def main():
    # Custom CSS for beautiful styling
    st.markdown("""
    <style>
    .main-header {
        text-align: center;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 20px;
        margin-bottom: 2rem;
        color: white;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    }
    .mood-card {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
        box-shadow: 0 8px 25px rgba(0,0,0,0.15);
        border: none;
    }
    .playlist-header {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        padding: 1rem;
        border-radius: 15px;
        color: white;
        text-align: center;
        margin-bottom: 1rem;
        box-shadow: 0 5px 20px rgba(0,0,0,0.1);
    }
    .track-card {
        background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
        padding: 1rem;
        border-radius: 12px;
        margin: 0.5rem 0;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        border-left: 5px solid #ff6b6b;
    }
    .mood-button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.5rem 1rem;
        border-radius: 25px;
        margin: 0.2rem;
        box-shadow: 0 3px 10px rgba(0,0,0,0.2);
        transition: all 0.3s ease;
    }
    .mood-button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(0,0,0,0.3);
    }
    .stTextArea > div > div > textarea {
        border-radius: 15px;
        border: 2px solid #e0e0e0;
        padding: 1rem;
    }
    .connection-status {
        position: fixed;
        top: 10px;
        right: 10px;
        background: #4CAF50;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.8rem;
        z-index: 999;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Beautiful header
    st.markdown("""
    <div class="main-header">
        <h1>🎵 Mood2Music</h1>
        <h3>AI-Powered Musical Journey Based on Your Emotions</h3>
        <p>✨ Discover the perfect soundtrack for your soul ✨</p>
    </div>
    """, unsafe_allow_html=True)
    
    # ================================
    # 🔑 ADD YOUR SPOTIFY CREDENTIALS HERE
    # ================================
    SPOTIFY_CLIENT_ID = "b3053139bdb647a28cb076670a4f8b51"
    SPOTIFY_CLIENT_SECRET = "a7344cdfc60646cb8f189f3cc8c9cdd7"
    
    # Initialize session state
    if 'spotify_api' not in st.session_state:
        st.session_state.spotify_api = SpotifyAPI()
    if 'mood_detector' not in st.session_state:
        st.session_state.mood_detector = MoodDetector()
    
    # Auto-connect to Spotify
    if not st.session_state.spotify_api.is_token_valid():
        if SPOTIFY_CLIENT_ID != "your_client_id_here" and SPOTIFY_CLIENT_SECRET != "your_client_secret_here":
            with st.spinner("🔌 Connecting to Spotify..."):
                success = st.session_state.spotify_api.get_access_token(SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET)
                if not success:
                    st.error("❌ Failed to connect to Spotify. Check your credentials in the code.")
        else:
            st.error("🔑 Please add your Spotify credentials in the code!")
    
    # Connection status indicator
    if st.session_state.spotify_api.is_token_valid():
        st.markdown('<div class="connection-status">🟢 Spotify Connected</div>', unsafe_allow_html=True)
    
    # Main content in beautiful layout
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown('<div class="mood-card">', unsafe_allow_html=True)
        st.markdown("### 💭 How are you feeling right now?")
        
        # Initialize selected mood in session state
        if 'selected_mood' not in st.session_state:
            st.session_state.selected_mood = ""
        
        # Beautiful quick mood buttons
        st.markdown("### 🎭 Quick Mood Selection")
        
        # Create mood buttons in a grid
        mood_cols = st.columns(4)
        quick_moods = [
            ("😊", "Happy", "happy energetic joyful"),
            ("😢", "Melancholy", "sad melancholy blue"),
            ("😠", "Intense", "angry intense powerful"),
            ("😌", "Peaceful", "calm peaceful relaxed"),
            ("⚡", "Energetic", "energetic pumped motivated"),
            ("❤️", "Romantic", "romantic love intimate"),
            ("😴", "Sleepy", "tired sleepy mellow"),
            ("🌅", "Nostalgic", "nostalgic memories past")
        ]
        
        for i, (emoji, label, mood_desc) in enumerate(quick_moods):
            col = mood_cols[i % 4]
            if col.button(f"{emoji} {label}", key=f"mood_{i}", help=f"Set mood to {label.lower()}"):
                st.session_state.selected_mood = mood_desc
                st.rerun()
        
        # Mood input with beautiful styling - use selected mood as default
        default_mood = st.session_state.selected_mood if st.session_state.selected_mood else ""
        mood_text = st.text_area(
            "",
            value=default_mood,
            placeholder="Express your emotions... 🌟\n\n💡 Examples:\n• I'm feeling super energetic and want to dance!\n• Having a melancholy evening, need something soothing\n• Feeling nostalgic about summer memories\n• Need motivation for my workout session",
            height=150,
            key="mood_input"
        )
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Beautiful generate button
        st.markdown("<br>", unsafe_allow_html=True)
        generate_playlist = st.button(
            "🎵 Create My Perfect Playlist",
            type="primary",
            use_container_width=True,
            help="Generate a personalized playlist based on your mood"
        )
    
    # Playlist display area
    if generate_playlist or st.session_state.get('show_playlist', False):
        if not mood_text.strip():
            st.warning("✨ Please share your mood first to create the perfect playlist!")
        elif not st.session_state.spotify_api.is_token_valid():
            st.error("🔌 Spotify connection required!")
        else:
            st.session_state.show_playlist = True
            
            with st.spinner("🎨 Analyzing your mood and curating the perfect musical experience..."):
                # Detect mood
                detected_mood, mood_features = st.session_state.mood_detector.detect_mood(mood_text)
                
                # Beautiful mood display
                st.markdown(f"""
                <div class="playlist-header">
                    <h2>🎯 Detected Mood: {detected_mood.title()}</h2>
                    <p>Crafting your personalized musical journey...</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Get recommendations
                recommendations = st.session_state.spotify_api.get_recommendations(
                    mood_features, limit=15
                )
                
                if recommendations:
                    # Success message with mood analysis
                    col_a, col_b, col_c = st.columns(3)
                    with col_a:
                        st.metric("🎭 Happiness Level", f"{mood_features.get('valence', 0.5):.1f}", help="How positive the mood is")
                    with col_b:
                        st.metric("⚡ Energy Level", f"{mood_features.get('energy', 0.5):.1f}", help="How energetic the mood is")
                    with col_c:
                        st.metric("🎵 Tempo", f"{mood_features.get('tempo', 100):.0f} BPM", help="Beats per minute")
                    
                    st.markdown(f"""
                    <div style="text-align: center; padding: 1rem; background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%); border-radius: 15px; margin: 1rem 0;">
                        <h3>🎉 Found {len(recommendations)} Perfect Tracks For You!</h3>
                        <p>Your mood-matched playlist is ready ✨</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Display playlist in beautiful cards
                    for i, track in enumerate(recommendations, 1):
                        display_track_beautiful(track, i)
                else:
                    st.error("🎵 Couldn't find the perfect tracks this time. Try describing your mood differently!")
    
    # Beautiful footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; padding: 2rem; background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%); border-radius: 20px; margin-top: 2rem;'>
        <h4>🎵 Mood2Music</h4>
        <p>Powered by AI ❤️ Spotify Web API | Discover new music through emotions</p>
        <p><em>"Music is the universal language of emotions"</em> 🌟</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()