"""
Image Dataset Preprocessing Script

Reads raw images from `data/raw_images/ksl_dataset`, extracts MediaPipe
landmarks for a single frame, and saves them as NumPy arrays in
`data/processed/ksl_cnn_dataset`.

It uses `splits_info.csv` to organize files into `train`, `val`, `test`.

Usage:
    python scripts/preprocess_images.py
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

def parse_splits_csv(filepath):
    splits = {}
    try:
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            # Assuming 'video_id' column now refers to image filenames
            for row in reader:
                splits[row['video_id']] = row['split']
    except FileNotFoundError:
        print(f"Warning: {filepath} not found. All data will be in 'train' split.")
    return splits

def create_label_map(raw_dir):
    labels = sorted([
        d for d in os.listdir(raw_dir) if os.path.isdir(os.path.join(raw_dir, d))
    ])
    label_map = {label: i for i, label in enumerate(labels)}
    
    os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)
    with open(LABELS_FILE, 'w') as f:
        json.dump(label_map, f, indent=2)
        
    print(f"✅ Created CNN label map with {len(labels)} classes: {LABELS_FILE}")
    return label_map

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
    print("--- Starting Image Dataset Preprocessing (for CNN) ---")
    
    label_map = create_label_map(RAW_DATA_DIR)
    image_splits = parse_splits_csv(SPLITS_FILE)
    if not image_splits:
        print("Could not find splits file, proceeding without train/val/test split.")

    tasks = []
    print("🔎 Scanning image files...")
    for label in label_map.keys():
        label_dir = os.path.join(RAW_DATA_DIR, label)
        if not os.path.isdir(label_dir): continue
        
        for image_file in os.listdir(label_dir):
            if not image_file.lower().endswith(('.png', '.jpg', '.jpeg')):
                continue
            
            image_path = os.path.join(label_dir, image_file)
            split = image_splits.get(image_file, 'train')
            tasks.append((image_path, label, split))
            
    print(f"Found {len(tasks)} images to process.")

    print(f"\n⚙️  Processing images using up to {os.cpu_count()} cores...")
    with ProcessPoolExecutor() as executor:
        futures = [executor.submit(process_image_file, *task) for task in tasks]
        
        for future in tqdm(as_completed(futures), total=len(tasks), desc="Extracting Landmarks"):
            result = future.result()
            if "Failed" in result or "Error" in result:
                print(result)

    print("\n--- Preprocessing Complete! ---")
    print(f"Processed data saved to: {PROCESSED_DATA_DIR}")
