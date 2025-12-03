import os
import subprocess
import json


def get_video_duration(input_path):
    """Get video duration using ffprobe."""
    cmd = [
        'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'json', input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout)
    return float(data['format']['duration'])


def split_video(input_path, output_folder, max_duration=30):
    """Split video into equal-sized chunks not exceeding max_duration."""
    os.makedirs(output_folder, exist_ok=True)
    
    total_duration = get_video_duration(input_path)
    num_chunks = int(total_duration / max_duration) + (1 if total_duration % max_duration > 0 else 0)
    chunk_duration = total_duration / num_chunks
    
    chunk_paths = []
    for i in range(num_chunks):
        start_time = i * chunk_duration
        end_time = min((i + 1) * chunk_duration, total_duration)
        chunk_path = os.path.join(output_folder, f"chunk_{i:04d}.mp4")
        
        cmd = [
            'ffmpeg', '-i', input_path, '-ss', str(start_time),
            '-t', str(end_time - start_time), '-c', 'copy', '-y', chunk_path
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        
        chunk_paths.append(chunk_path)
        print(f"Created chunk {i+1}: {start_time:.2f}s - {end_time:.2f}s ({end_time-start_time:.2f}s)")
    
    return chunk_paths


def merge_videos(chunks_folder, output_path):
    """Merge video chunks using ffmpeg concat (lossless)."""
    chunk_files = sorted([f for f in os.listdir(chunks_folder) if f.endswith('.mp4')])
    
    if not chunk_files:
        print("No chunks found to merge.")
        return
    
    concat_file = os.path.join(chunks_folder, 'concat_list.txt')
    with open(concat_file, 'w') as f:
        for chunk in chunk_files:
            f.write(f"file '{chunk}'\n")
    
    cmd = [
        'ffmpeg', '-f', 'concat', '-safe', '0', '-i', concat_file,
        '-c', 'copy', '-y', output_path
    ]
    subprocess.run(cmd, check=True)
    
    os.remove(concat_file)
    print(f"Merged video saved to: {output_path}")


def main():
    """Pipeline: Split video -> Merge chunks."""
    input_video = "sample.mp4"
    chunks_folder = "chunks"
    output_folder = "output"
    output_video = os.path.join(output_folder, "merged_output.mp4")
    
    os.makedirs(output_folder, exist_ok=True)
    
    print("Step 1: Splitting video into chunks...")
    chunk_paths = split_video(input_video, chunks_folder, max_duration=30)
    print(f"\nCreated {len(chunk_paths)} chunks.\n")
    
    print("Step 2: Merging chunks back together...")
    merge_videos(chunks_folder, output_video)
    print("\nPipeline completed successfully!")


if __name__ == "__main__":
    main()
