# 🎬 Luma Reframer | Video to 9:16 Converter

A Streamlit web application that converts videos to 9:16 aspect ratio using Luma AI's Dream Machine API. Perfect for creating TikTok, Instagram Reels, and YouTube Shorts content.

## ✨ Features

- **Blazing Fast Parallel Processing**: All chunks processed simultaneously for 3x+ speed improvement
- **Automatic Video Splitting**: Handles videos longer than 30 seconds by splitting into chunks
- **Smart Processing**: Each chunk is processed individually and merged seamlessly
- **9:16 Aspect Ratio**: Converts any video to vertical format for social media
- **Simple Interface**: Upload video → Click convert → Download result
- **Generation History**: Maintains timestamped records of all generations
- **Free Hosting**: Uses tmpfiles.org for temporary video hosting

## 🚀 How It Works

1. **Upload**: Upload your video file (MP4, MOV, or WEBM)
2. **Split**: Videos >30s are automatically split into 25-second chunks
3. **Parallel Processing**: All chunks are processed simultaneously:
   - Upload to tmpfiles.org
   - Send to Luma AI for 9:16 reframing
   - Poll for completion
   - Download results
4. **Merge**: All processed chunks are merged back into one video
5. **Download**: Get your final 9:16 video

**Speed**: 3-minute video processes in ~60 seconds instead of ~180 seconds!

## 📋 Requirements

- Python 3.8+
- FFmpeg (for video splitting/merging)
- Luma AI API key

## 🛠️ Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd luma_wrapper
```

2. Install uv (if not already installed):
```bash
pip install uv
```

3. Install dependencies:
```bash
uv sync
```

4. Install FFmpeg:
   - **Windows**: Download from [ffmpeg.org](https://ffmpeg.org/download.html)
   - **Mac**: `brew install ffmpeg`
   - **Linux**: `sudo apt install ffmpeg`

4. Create `.streamlit/secrets.toml`:
```toml
LUMA_API_KEY = "luma-your-api-key-here"
```

## 🎯 Usage

### Local Development

1. Run the app:
```bash
streamlit run luma_wrapper.py
```

2. Open browser at `http://localhost:8501`

3. Enter your Luma API key in the sidebar (or use secrets.toml)

4. Upload a video and click "Convert to 9:16"

5. Wait for processing and download the result

### VPS Deployment

1. Install FFmpeg on your VPS:
```bash
chmod +x install_ffmpeg.sh
./install_ffmpeg.sh
```

Or manually:
```bash
# Ubuntu/Debian
sudo apt update && sudo apt install -y ffmpeg

# CentOS/RHEL
sudo yum install -y ffmpeg
```

2. Run with network access:
```bash
streamlit run luma_wrapper.py --server.address 0.0.0.0 --server.port 8501
```

3. Access via `http://your-vps-ip:8501`

## 📁 Project Structure

```
luma_wrapper/
├── luma_wrapper.py          # Main Streamlit app
├── main.py                  # Video splitting/merging functions
├── api_response.py          # API testing script
├── pyproject.toml           # Dependencies
├── .streamlit/
│   └── secrets.toml         # API key storage
├── chunks/                  # Temporary split chunks (auto-created)
├── output/                  # Processed chunks (auto-created)
├── generation_ids.json      # Current session data (auto-created)
└── generation_history.json  # Permanent generation records with timestamps
```

## 🔧 Configuration

- **Max chunk duration**: 25 seconds (configurable in `process_long_video()`)
- **Polling interval**: 7 seconds (configurable in `poll_generation_silent()`)
- **Timeout**: 10 minutes per generation
- **Model**: ray-flash-2 (Luma AI's reframe model)
- **Parallel workers**: Unlimited (processes all chunks simultaneously)

## 🌐 API Details

- **Endpoint**: `https://api.lumalabs.ai/dream-machine/v1/generations/video/reframe`
- **Model**: ray-flash-2
- **Aspect Ratio**: 9:16
- **Status States**: queued → dreaming → processing → completed

## 🐛 Troubleshooting

**FFmpeg not found error:**
- Install FFmpeg: `sudo apt install ffmpeg` (Ubuntu/Debian)
- Verify installation: `ffmpeg -version`

**Upload fails with connection error:**
- Your network/firewall may be blocking uploads
- Try using a VPN or different network

**Video not merging correctly:**
- Ensure FFmpeg is installed and in PATH
- Check that all chunks completed successfully

**API errors:**
- Verify your Luma API key is valid
- Check API rate limits

## 👨‍💻 Developer

**Contact**: [LinkedIn](https://www.linkedin.com/in/osamatech786)

## 📝 License

MIT License - Feel free to use and modify
