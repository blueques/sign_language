"""
Flat Image Dataset Preprocessing Script

Reads raw images from a single directory. It assumes the image's label is
part of its filename (e.g., 'Friend_001.jpg' -> label is 'Friend').

It extracts MediaPipe landmarks and saves them as NumPy arrays in
`data/processed/ksl_cnn_dataset`, organized by the extracted label.

Usage:
    python scripts/preprocess_flat_images.py
"""
import os
import csv
import json
import numpy as np
from tqdm import tqdm
from concurrent.futures import ProcessPoolExecutor, as_completed
import cv2

# Add project root to path
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.ml.landmark_extractor import LandmarkExtractor
from app.config import settings

# --- Configuration ---
RAW_DATA_DIR = "data/raw_images/ksl_dataset"
PROCESSED_DATA_DIR = "data/processed/ksl_cnn_dataset"
SPLITS_FILE = os.path.join(RAW_DATA_DIR, "splits_info.csv")
LABELS_FILE = os.path.join(PROCESSED_DATA_DIR, "ksl_cnn_labels.json")
FILENAME_DELIMITER = '_' # ASSUMPTION: Filename is LABEL_anything.jpg

def parse_splits_csv(filepath):
    splits = {}
    try:
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                splits[row['video_id']] = row['split'] # 'video_id' is the image filename
    except FileNotFoundError:
        print(f"Warning: {filepath} not found. All data will be in 'train' split.")
    return splits

def create_label_map_from_filenames(raw_dir):
    """
    Creates a label map by parsing filenames in a flat directory.
    """
    all_files = [f for f in os.listdir(raw_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    
    # Extract unique labels from filenames
    unique_labels = set()
    for filename in all_files:
        try:
            label = filename.split(FILENAME_DELIMITER)[0]
            unique_labels.add(label)
        except IndexError:
            print(f"Warning: Could not extract label from filename '{filename}'. Skipping.")
            continue
            
    if not unique_labels:
        raise ValueError(f"No labels could be extracted from filenames in {raw_dir}. Ensure filenames are in 'LABEL{FILENAME_DELIMITER}rest.jpg' format.")

    sorted_labels = sorted(list(unique_labels))
    label_map = {label: i for i, label in enumerate(sorted_labels)}
    
    os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)
    with open(LABELS_FILE, 'w') as f:
        json.dump(label_map, f, indent=2)
        
    print(f"✅ Created CNN label map with {len(label_map)} classes.")
    print(f"   Example labels found: {sorted_labels[:5]}")
    return label_map, all_files

def process_image_file(image_path, label, split):
    """Worker function to process a single image."""
    try:
        output_dir = os.path.join(PROCESSED_DATA_DIR, split, label)
        os.makedirs(output_dir, exist_ok=True)
        
        image_filename = os.path.basename(image_path)
        output_path = os.path.join(output_dir, f"{os.path.splitext(image_filename)[0]}.npy")

        if os.path.exists(output_path):
            return f"Skipped (exists): {output_path}"

        frame = cv2.imread(image_path)
        if frame is None:
            return f"Failed (cannot read): {image_path}"
        
        extractor = LandmarkExtractor(static_image_mode=True, include_face=False)
        landmarks = extractor.extract_from_frame(frame)
        extractor.close()

        if landmarks is None:
            return f"Failed (no landmarks): {image_path}"
        
        np.save(output_path, landmarks)
        return f"Processed: {output_path}"
    except Exception as e:
        return f"Error processing {image_path}: {e}"

if __name__ == "__main__":
    print("--- Starting FLAT Image Dataset Preprocessing (for CNN) ---")
    
    label_map, all_files = create_label_map_from_filenames(RAW_DATA_DIR)
    image_splits = parse_splits_csv(SPLITS_FILE)

    tasks = []
    print(f"🔎 Found {len(all_files)} images to process.")
    for image_file in all_files:
        try:
            label = image_file.split(FILENAME_DELIMITER)[0]
            if label not in label_map: continue # Should not happen, but a good safe guard
            
            image_path = os.path.join(RAW_DATA_DIR, image_file)
            split = image_splits.get(image_file, 'train') # Default to train if not in CSV
            tasks.append((image_path, label, split))
        except IndexError:
            continue
            
    print(f"Prepared {len(tasks)} tasks.")

    print(f"\n⚙️  Processing images using up to {os.cpu_count()} cores...")
    with ProcessPoolExecutor() as executor:
        futures = [executor.submit(process_image_file, *task) for task in tasks]
        
        for future in tqdm(as_completed(futures), total=len(tasks), desc="Extracting Landmarks"):
            result = future.result()
            if "Failed" in result or "Error" in result:
                print(result)

    print("\n--- Preprocessing Complete! ---")
    print(f"Processed data saved to: {PROCESSED_DATA_DIR}")
