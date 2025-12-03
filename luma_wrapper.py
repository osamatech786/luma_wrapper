import streamlit as st
import requests
import httpx
import time
import os
import tempfile
import shutil
import json
import asyncio
from concurrent.futures import ThreadPoolExecutor
from main import split_video, merge_videos, get_video_duration

GEN_IDS_FILE = 'generation_ids.json'
HISTORY_FILE = 'generation_history.json'

def save_gen_ids(ids):
    with open(GEN_IDS_FILE, 'w') as f:
        json.dump(ids, f, indent=2)

def load_gen_ids():
    if os.path.exists(GEN_IDS_FILE):
        with open(GEN_IDS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_to_history(gen_id, chunk_num, total_chunks):
    history = []
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r') as f:
            history = json.load(f)
    
    history.append({
        "generation_id": gen_id,
        "chunk": f"{chunk_num}/{total_chunks}",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    })
    
    with open(HISTORY_FILE, 'w') as f:
        json.dump(history, f, indent=2)

def clear_workspace():
    """Clear chunks and output folders before new operation."""
    for folder in ['chunks', 'output']:
        if os.path.exists(folder):
            shutil.rmtree(folder)
    os.makedirs('chunks', exist_ok=True)
    os.makedirs('output', exist_ok=True)
    if os.path.exists(GEN_IDS_FILE):
        os.remove(GEN_IDS_FILE)
    # Keep generation_history.json for records

st.set_page_config(page_title="Video to 9:16 Converter", layout="centered")
st.title("🎬 Luma Reframer | Video to 9:16 Converter")
st.caption("Dev contact: [LinkedIn](https://www.linkedin.com/in/osamatech786)")

API_KEY = st.sidebar.text_input("Luma API Key (luma-…)", type="password", value=st.secrets.get("LUMA_API_KEY", ""))
BASE_URL_V1 = "https://api.lumalabs.ai/dream-machine/v1"
BASE_URL_V2 = "https://api.lumalabs.ai/dream-machine/v2"

if not API_KEY.startswith("luma-"):
    st.warning("Paste your luma-… key 👈")
    st.stop()

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "accept": "application/json",
    "content-type": "application/json"
}

# Create persistent session
session = requests.Session()
session.headers.update(headers)

# ===================== UPLOAD HELPER =====================
def upload_file(file_path):
    try:
        with open(file_path, 'rb') as f:
            files = {'file': f}
            r = requests.post('https://tmpfiles.org/api/v1/upload', files=files, timeout=300)
        
        if r.status_code == 200:
            data = r.json()
            if data.get('status') == 'success':
                # tmpfiles.org returns URL in format: https://tmpfiles.org/12345
                # Need to convert to direct link: https://tmpfiles.org/dl/12345
                url = data['data']['url']
                return url.replace('tmpfiles.org/', 'tmpfiles.org/dl/')
        
        return None
    except Exception as e:
        return None

def process_long_video(video_path, aspect_ratio):
    """Split, reframe, and merge videos longer than 30 seconds."""
    clear_workspace()
    duration = get_video_duration(video_path)
    
    if duration <= 30:
        with st.status("Uploading video...") as status:
            video_url = upload_file(video_path)
            status.update(label="✅ Upload complete", state="complete")
        
        payload = {
            "generation_type": "reframe_video",
            "media": {"url": video_url},
            "model": "ray-flash-2",
            "aspect_ratio": aspect_ratio
        }
        gen_id = create_generation(payload)
        if gen_id:
            return poll_generation(gen_id)
        return None
    
    with st.status(f"📹 Splitting {duration:.1f}s video...") as status:
        chunk_paths = split_video(video_path, 'chunks', max_duration=25)
        status.update(label=f"✅ Split into {len(chunk_paths)} chunks", state="complete")
    
    # Process all chunks in parallel
    with st.status(f"🎨 Processing {len(chunk_paths)} chunks in parallel...") as status:
        errors = []
        
        def process_chunk(i, chunk_path):
            try:
                # Upload chunk
                video_url = upload_file(chunk_path)
                if not video_url:
                    errors.append(f"Chunk {i}: Upload failed")
                    return None
                
                payload = {
                    "generation_type": "reframe_video",
                    "media": {"url": video_url},
                    "model": "ray-flash-2",
                    "aspect_ratio": aspect_ratio
                }
                
                # Create generation
                gen_id = create_generation_silent(payload)
                if not gen_id:
                    errors.append(f"Chunk {i}: Generation creation failed")
                    return None
                
                # Save to history
                save_to_history(gen_id, i, len(chunk_paths))
                
                # Poll for completion
                result_url = poll_generation_silent(gen_id)
                if not result_url:
                    errors.append(f"Chunk {i}: Polling failed or timeout")
                    return None
                
                # Download result
                reframed_path = os.path.join('output', f"reframed_{i:04d}.mp4")
                with open(reframed_path, 'wb') as f:
                    f.write(requests.get(result_url).content)
                
                return reframed_path
            except Exception as e:
                errors.append(f"Chunk {i}: {str(e)}")
                return None
        
        # Process chunks in parallel using ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=len(chunk_paths)) as executor:
            futures = [executor.submit(process_chunk, i+1, path) for i, path in enumerate(chunk_paths)]
            reframed_chunks = [f.result() for f in futures]
        
        # Check if any chunk failed
        if None in reframed_chunks:
            st.error("One or more chunks failed to process")
            for error in errors:
                st.error(error)
            return None
        
        status.update(label=f"✅ All {len(chunk_paths)} chunks complete", state="complete")
    
    with st.status("🔗 Merging chunks...") as status:
        final_output = os.path.join('output', "final_merged.mp4")
        merge_videos('output', final_output)
        status.update(label="✅ Processing complete!", state="complete")
    
    with open(final_output, 'rb') as f:
        return f.read()

# ===================== CREATE & POLL =====================
def create_generation(payload):
    st.write(f"Sending generation request...")
    time.sleep(1)
    r = requests.post(f"{BASE_URL_V1}/generations/video/reframe", json=payload, headers=headers)
    st.write(f"Response status: {r.status_code}")
    if r.status_code not in [200, 201]:
        st.error(f"API error {r.status_code}: {r.text}")
        return None
    result = r.json()
    st.write(f"✅ Generation created: {result.get('id', 'N/A')}")
    return result["id"]

def create_generation_silent(payload):
    """Create generation without UI output (for parallel processing)."""
    r = requests.post(f"{BASE_URL_V1}/generations/video/reframe", json=payload, headers=headers)
    if r.status_code not in [200, 201]:
        return None
    result = r.json()
    return result["id"]

def poll_generation(gen_id):
    url = f"{BASE_URL_V1}/generations/{gen_id}"
    start_time = time.time()
    
    while True:
        r = requests.get(url, headers=headers)
        data = r.json()
        status = data.get("state", data.get("status", "unknown"))
        elapsed = int(time.time() - start_time)
        
        # Debug: Show full response on first check
        if elapsed < 10:
            st.write(f"Debug - Full API response: {data}")
        
        if status == "completed":
            # Try multiple paths for video URL
            video_url = None
            if "assets" in data and "video" in data["assets"]:
                # assets.video can be a direct string URL or an object
                video_url = data["assets"]["video"] if isinstance(data["assets"]["video"], str) else data["assets"]["video"].get("url")
            elif "video" in data and isinstance(data["video"], dict):
                video_url = data["video"].get("url")
            
            if video_url:
                st.success(f"✅ Completed in {elapsed}s")
                return video_url
            else:
                st.error("Completed but no video URL found")
                st.write(f"Response: {data}")
                return None
        if status in ["failed", "cancelled"]:
            st.error(f"Failed: {data.get('failure_reason', 'Unknown')}")
            st.write(f"Full error response: {data}")
            return None
        
        # Valid processing states: queued, dreaming, processing
        if status in ["queued", "dreaming", "processing"]:
            st.info(f"⏳ Status: {status} | Elapsed: {elapsed}s")
        else:
            st.warning(f"⚠️ Unknown status: {status} | Elapsed: {elapsed}s")
        
        # Timeout after 10 minutes
        if elapsed > 600:
            st.error("Timeout: Generation took longer than 10 minutes")
            st.write(f"Last response: {data}")
            return None
        
        time.sleep(7)

def poll_generation_silent(gen_id):
    """Poll generation without UI output (for parallel processing)."""
    url = f"{BASE_URL_V1}/generations/{gen_id}"
    start_time = time.time()
    
    while True:
        r = requests.get(url, headers=headers)
        data = r.json()
        status = data.get("state", data.get("status", "unknown"))
        elapsed = int(time.time() - start_time)
        
        if status == "completed":
            video_url = None
            if "assets" in data and "video" in data["assets"]:
                video_url = data["assets"]["video"] if isinstance(data["assets"]["video"], str) else data["assets"]["video"].get("url")
            elif "video" in data and isinstance(data["video"], dict):
                video_url = data["video"].get("url")
            return video_url
        
        if status in ["failed", "cancelled"]:
            return None
        
        if elapsed > 600:
            return None
        
        time.sleep(7)

# ===================== MAIN UI =====================
video_file = st.file_uploader("Upload video", type=["mp4", "mov", "webm"])

if st.button("Convert to 9:16", type="primary") and video_file:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
        tmp.write(video_file.read())
        tmp_path = tmp.name
    
    try:
        result = process_long_video(tmp_path, "9:16")
        
        if result:
            timestamp = int(time.time())
            if isinstance(result, bytes):
                st.video(result)
                st.download_button("Download", result,
                                 file_name=f"reframed_{timestamp}.mp4", 
                                 mime="video/mp4",
                                 key=f"download_{timestamp}")
            else:
                st.video(result)
                video_data = requests.get(result).content
                st.download_button("Download", video_data,
                                 file_name=f"reframed_{timestamp}.mp4", 
                                 mime="video/mp4",
                                 key=f"download_{timestamp}")
    finally:
        os.unlink(tmp_path)

# ------------------- Upscale to 4K -------------------
# with tab2:
#     st.subheader("True AI Upscale → 4K HDR")
#     upscale_file = st.file_uploader("Upload 720p/1080p video", type=["mp4", "mov"], key="upscale")
#
#     if st.button("Upscale to 4K HDR", type="primary") and upscale_file:
#         with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
#             tmp.write(upscale_file.read())
#             tmp_path = tmp.name
#         
#         try:
#             video_url = upload_file(tmp_path)
#
#             payload = {
#                 "prompt": "enhance to maximum quality, sharp details, rich colors",
#                 "input": {"type": "video", "url": video_url},
#                 "model": "ray3",
#                 "resolution": "2160p",
#                 "output_format": "mp4"
#             }
#
#             gen_id = create_generation(payload)
#             if gen_id:
#                 result = poll_generation(gen_id)
#                 if result:
#                     st.video(result)
#                     st.download_button("Download 4K HDR", requests.get(result).content,
#                                      file_name=f"4k_{int(time.time())}.mp4", mime="video/mp4")
#         finally:
#             os.unlink(tmp_path)

st.sidebar.success("Ready!")
st.sidebar.caption("Automatically splits, processes, and merges videos")

st.divider()
st.caption("Dev contact: [LinkedIn](https://www.linkedin.com/in/osamatech786)")