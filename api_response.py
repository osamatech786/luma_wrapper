import requests
import json
import time

API_KEY = "luma-your_api_key_here"
# GEN_ID = "7bfbb925-e34e-4753-8b36-ffd3b9a091d4"
# GEN_ID = "4ff88a45-d607-4591-9d7d-16f7cdeb33cb"
GEN_ID = "c3bc90f5-1711-42ed-a109-92652054693e"


headers = {"authorization": f"Bearer {API_KEY}"}
poll_url = f"https://api.lumalabs.ai/dream-machine/v1/generations/{GEN_ID}"

print("Fetching generation details...")
response = requests.get(poll_url, headers=headers)
if response.status_code != 200:
    print(f"API Error {response.status_code}: {response.text}")
    exit(1)

data = response.json()
print("=== FULL RESPONSE JSON ===")
print(json.dumps(data, indent=2))
print("=== END JSON ===\n")

status = data.get("state", "unknown")
print(f"Current Status: {status}")

if status == "completed":
    # Common paths for video URL (try these based on Luma's typical structure)
    video_url = None
    if "assets" in data and "video" in data["assets"]:
        # assets.video can be a direct string URL or an object with url property
        if isinstance(data["assets"]["video"], str):
            video_url = data["assets"]["video"]
        elif isinstance(data["assets"]["video"], dict) and "url" in data["assets"]["video"]:
            video_url = data["assets"]["video"]["url"]
    elif "video" in data and "url" in data["video"]:
        video_url = data["video"]["url"]
    elif "output" in data and "url" in data["output"]:
        video_url = data["output"]["url"]
    
    if video_url:
        print(f"🎉 Video ready! Direct URL: {video_url}")
        # Auto-download
        dl_response = requests.get(video_url)
        if dl_response.status_code == 200:
            output_file = f"reframed_{GEN_ID}.mp4"
            with open(output_file, "wb") as f:
                f.write(dl_response.content)
            print(f"Downloaded to {output_file}")
        else:
            print("Download failed—check URL manually.")
    else:
        print("Completed but no video URL found—check Luma dashboard: https://dream-machine.lumalabs.ai/generations")
elif status in ["queued", "dreaming", "processing"]:
    print(f"⏳ Still running ({status})... Estimated time: 30-90 seconds.")
    print("Run this script again in 30s, or add the polling loop below:")
    # Uncomment the loop below to wait automatically
    completed = False
    while not completed:
        time.sleep(10)
        response = requests.get(poll_url, headers=headers)
        data = response.json()
        status = data.get("state")
        print(f"Updated Status: {status}")
        if status == "completed":
            completed = True
            # Repeat the video extraction code above
        elif status == "failed":
            print("Failed:", data.get("failure_reason", "Unknown"))
            break
else:
    print(f"❌ Unexpected status: {status}")
    print("Check for errors in the JSON above (e.g., 'failure_reason').")
    print("Or view in Luma dashboard: https://dream-machine.lumalabs.ai/generations")