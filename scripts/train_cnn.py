"""
CNN Model Training Script

Loads the preprocessed single-frame landmark data, builds the SignLanguageCNN
model, trains it for static sign recognition, and saves the final weights.

Usage:
    python scripts/train_cnn.py --lang ksl --epochs 30
"""

import os
import json
import numpy as np
import argparse
from sklearn.model_selection import train_test_split
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, TensorBoard

# Add project root to path
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.ml.sign_language_model import SignLanguageCNN, REDUCED_LANDMARKS
from app.config import settings

# --- Configuration ---
PROCESSED_DATA_DIR = "data/processed/ksl_cnn_dataset"
LABELS_FILE = os.path.join(PROCESSED_DATA_DIR, "ksl_cnn_labels.json")
MODEL_SAVE_DIR = settings.MODELS_DIR
NUM_FEATURES = REDUCED_LANDMARKS # Pose + hands

def load_processed_data(data_dir, label_map):
    """Loads all .npy files from single-frame landmarks."""
    X, y = [], []
    for split in ['train', 'val', 'test']:
        split_dir = os.path.join(data_dir, split)
        if not os.path.isdir(split_dir): continue
            
        for label, label_idx in label_map.items():
            label_dir = os.path.join(split_dir, label)
            if not os.path.isdir(label_dir): continue
                
            for npy_file in os.listdir(label_dir):
                if npy_file.endswith('.npy'):
                    landmarks = np.load(os.path.join(label_dir, npy_file))
                    if landmarks.shape == (NUM_FEATURES,):
                        X.append(landmarks)
                        y.append(label_idx)
    
    return np.array(X), np.array(y)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Sign Language CNN Model")
    parser.add_argument("--lang", type=str, default="ksl", help="Language code for the model")
    parser.add_argument("--epochs", type=int, default=50, help="Number of training epochs")
    parser.add_argument("--batch_size", type=int, default=64, help="Training batch size")
    args = parser.parse_args()

    print(f"--- Starting CNN Model Training for '{args.lang}' ---")

    if not os.path.exists(LABELS_FILE):
        raise FileNotFoundError(f"Label file not found: {LABELS_FILE}. Run preprocess_images.py first.")
    with open(LABELS_FILE, 'r') as f:
        label_map = json.load(f)
    num_classes = len(label_map)
    print(f"Found {num_classes} classes.")

    print("💾 Loading preprocessed data...")
    X, y = load_processed_data(PROCESSED_DATA_DIR, label_map)
    if len(X) == 0:
        raise ValueError("No data loaded. Check the processed data directory.")
        
    print(f"Loaded {len(X)} samples.")
    
    y_cat = to_categorical(y, num_classes=num_classes)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_cat, test_size=0.2, random_state=42, stratify=y_cat
    )
    print(f"Train/Test split: {len(X_train)} / {len(X_test)}")

    print("🧠 Building CNN model...")
    model_wrapper = SignLanguageCNN(
        num_classes=num_classes,
        use_landmarks=True,
        landmark_size=NUM_FEATURES
    )
    model = model_wrapper.model
    model.summary()

    model_name = f"{args.lang}_cnn.keras"
    model_path = os.path.join(MODEL_SAVE_DIR, model_name)
    log_dir = os.path.join("logs", "fit", model_name.split('.')[0])

    callbacks = [
        ModelCheckpoint(model_path, monitor='val_accuracy', save_best_only=True, verbose=1),
        EarlyStopping(monitor='val_loss', patience=10, verbose=1, restore_best_weights=True),
        TensorBoard(log_dir=log_dir),
    ]

    print(f"\n🚀 Starting training for {args.epochs} epochs...")
    history = model.fit(
        X_train, y_train,
        epochs=args.epochs,
        batch_size=args.batch_size,
        validation_split=0.2,
        callbacks=callbacks,
    )

    print("\n📈 Evaluating model on test set...")
    test_loss, test_acc = model.evaluate(X_test, y_test)
    print(f"Test Accuracy: {test_acc:.4f}")

    print(f"\n--- Training Complete! ---")
    print(f"✅ Best model saved to: {model_path}")
    print(f"ℹ️  Labels for this model are in: {LABELS_FILE}")
