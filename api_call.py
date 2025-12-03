import requests

url = "https://api.lumalabs.ai/dream-machine/v1/generations/video/reframe"

payload = {
    "generation_type": "reframe_video",
    "media": { "url": "https://replicate.delivery/pbxt/NAOh1kWFGdaSfwvwYzE7eIKypI9JB5rBs0kAb1HVeGDmmNtg/A_podcast_show_202506111026_uikpa.mp4" },
    "model": "ray-flash-2",
    "aspect_ratio": "9:16"
}
headers = {
    "accept": "application/json",
    "content-type": "application/json",
    "authorization": "Bearer luma-your_api_key_here"
}

response = requests.post(url, json=payload, headers=headers)

print(response.text)