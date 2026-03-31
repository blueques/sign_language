import os
import json
import numpy as np
from typing import Optional, Tuple, List, Dict
from loguru import logger

from app.config import settings

# --- (The SignLanguageCNN and SignLanguageLSTM classes are unchanged) ---
# --- (To save space, we will just rewrite the ModelManager class) ---

# Re-paste the TF loader and model classes from the original file first
_tf = None
_keras = None
def _load_tf():
    global _tf, _keras
    if _tf is None:
        os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
        import tensorflow as tf
        _tf = tf
        _keras = tf.keras
        logger.info(f"TensorFlow {tf.__version__} loaded")
    return _tf, _keras

NUM_HAND_LANDMARKS = 21 * 3
NUM_POSE_LANDMARKS = 33 * 4
NUM_FACE_LANDMARKS = 468 * 3
TOTAL_LANDMARKS = NUM_HAND_LANDMARKS * 2 + NUM_POSE_LANDMARKS + NUM_FACE_LANDMARKS
REDUCED_LANDMARKS = NUM_HAND_LANDMARKS * 2 + NUM_POSE_LANDMARKS
IMG_SIZE = settings.SIGN_MODEL_IMG_SIZE
SEQUENCE_LENGTH = settings.SIGN_MODEL_SEQUENCE_LENGTH

class SignLanguageCNN:
    def __init__(self, num_classes: int = 29, use_landmarks: bool = True, use_images: bool = False, landmark_size: int = REDUCED_LANDMARKS):
        self.num_classes = num_classes
        self.use_landmarks = use_landmarks
        self.use_images = use_images
        self.landmark_size = landmark_size
        self.model = None
        self._build()
    def _build(self):
        tf, keras = _load_tf()
        layers, regularizers = keras.layers, keras.regularizers
        inputs = []
        branches = []
        if self.use_landmarks:
            landmark_input = keras.Input(shape=(self.landmark_size,), name="landmark_input")
            inputs.append(landmark_input)
            x = layers.BatchNormalization()(landmark_input)
            x = layers.Dense(512, activation="relu", kernel_regularizer=regularizers.l2(0.001))(x)
            x = layers.Dropout(0.3)(x)
            x = layers.Dense(256, activation="relu", kernel_regularizer=regularizers.l2(0.001))(x)
            x = layers.Dropout(0.3)(x)
            x = layers.Dense(128, activation="relu")(x)
            branches.append(x)
        if len(branches) > 1: combined = layers.Concatenate()(branches)
        else: combined = branches[0]
        z = layers.Dense(256, activation="relu")(combined)
        z = layers.Dropout(0.4)(z)
        z = layers.Dense(128, activation="relu")(z)
        z = layers.Dropout(0.3)(z)
        output = layers.Dense(self.num_classes, activation="softmax", name="output")(z)
        self.model = keras.Model(inputs=inputs, outputs=output, name="SignLanguageCNN")
        self.model.compile(optimizer=keras.optimizers.Adam(learning_rate=0.001), loss="categorical_crossentropy", metrics=["accuracy"])
        logger.info(f"SignLanguageCNN built: params={self.model.count_params():,}")
    def predict(self, landmarks: Optional[np.ndarray] = None, image: Optional[np.ndarray] = None) -> Tuple[int, float]:
        inputs = []
        if self.use_landmarks and landmarks is not None:
            if landmarks.ndim == 1: landmarks = landmarks[np.newaxis, :]
            inputs.append(landmarks)
        if not inputs: raise ValueError("No input provided")
        preds = self.model.predict(inputs, verbose=0)
        class_idx = int(np.argmax(preds[0]))
        confidence = float(preds[0][class_idx])
        return class_idx, confidence
    def load(self, path: str):
        _, keras = _load_tf()
        if os.path.exists(path): self.model = keras.models.load_model(path); logger.info(f"CNN model loaded from {path}")
        else: logger.warning(f"Model file not found: {path}")

class SignLanguageLSTM:
    def __init__(self, num_classes: int = 100, sequence_length: int = SEQUENCE_LENGTH, num_features: int = REDUCED_LANDMARKS, use_attention: bool = True):
        self.num_classes, self.sequence_length, self.num_features, self.use_attention = num_classes, sequence_length, num_features, use_attention
        self.model = None
        self._build()
    def _build(self):
        tf, keras = _load_tf()
        layers, regularizers = keras.layers, keras.regularizers
        inp = keras.Input(shape=(self.sequence_length, self.num_features), name="sequence_input")
        x = layers.LayerNormalization()(inp)
        x = layers.Bidirectional(layers.LSTM(256, return_sequences=True, dropout=0.2, recurrent_dropout=0.2))(x)
        x = layers.Bidirectional(layers.LSTM(128, return_sequences=self.use_attention, dropout=0.2, recurrent_dropout=0.2))(x)
        if self.use_attention:
            attention = layers.Dense(1, activation="tanh")(x)
            attention = layers.Flatten()(attention)
            attention = layers.Activation("softmax")(attention)
            attention = layers.RepeatVector(256)(attention)
            attention = layers.Permute([2, 1])(attention)
            x = layers.Multiply()([x, attention])
            x = layers.Lambda(lambda z: tf.reduce_sum(z, axis=1))(x)
        x = layers.Dense(128, activation="relu", kernel_regularizer=regularizers.l2(0.001))(x)
        x = layers.Dropout(0.4)(x)
        x = layers.Dense(64, activation="relu")(x)
        x = layers.Dropout(0.3)(x)
        output = layers.Dense(self.num_classes, activation="softmax", name="output")(x)
        self.model = keras.Model(inputs=inp, outputs=output, name="SignLanguageLSTM")
        self.model.compile(optimizer=keras.optimizers.Adam(learning_rate=0.0005), loss="categorical_crossentropy", metrics=["accuracy"])
        logger.info(f"SignLanguageLSTM built: params={self.model.count_params():,}")
    def predict(self, sequence: np.ndarray) -> Tuple[int, float]:
        if sequence.ndim == 2: sequence = sequence[np.newaxis, :]
        preds = self.model.predict(sequence, verbose=0)
        class_idx = int(np.argmax(preds[0]))
        confidence = float(preds[0][class_idx])
        return class_idx, confidence
    def predict_top_k(self, sequence: np.ndarray, k: int = 5) -> List[Tuple[int, float]]:
        if sequence.ndim == 2: sequence = sequence[np.newaxis, :]
        preds = self.model.predict(sequence, verbose=0)[0]
        top_indices = np.argsort(preds)[::-1][:k]
        return [(int(i), float(preds[i])) for i in top_indices]
    def load(self, path: str):
        _, keras = _load_tf()
        if os.path.exists(path): self.model = keras.models.load_model(path); logger.info(f"LSTM model loaded from {path}")
        else: logger.warning(f"Model file not found: {path}")

# =======================================================================
# UPDATED ModelManager for CNN
# =======================================================================
class ModelManager:
    _instance = None
    def __new__(cls):
        if cls._instance is None: cls._instance = super().__new__(cls); cls._instance._initialized = False
        return cls._instance
    def __init__(self):
        if self._initialized: return
        self._initialized = True
        self._cnn_asl, self._cnn_ksl = None, None
        self._lstm_asl, self._lstm_ksl = None, None
        self._asl_cnn_labels, self._ksl_cnn_labels = [], []
        self._asl_lstm_labels, self._ksl_lstm_labels = [], []
        logger.info("ModelManager singleton created")

    def _load_labels(self, label_path: str) -> List[str]:
        if not os.path.exists(label_path): logger.warning(f"Label file not found: {label_path}"); return []
        with open(label_path, 'r') as f: label_map = json.load(f)
        labels = [""] * len(label_map)
        for label, index in label_map.items():
            if 0 <= index < len(labels): labels[index] = label
        return labels

    def get_cnn(self, language: str = "ASL") -> SignLanguageCNN:
        lang = language.upper()
        if lang == "ASL":
            if self._cnn_asl is None:
                self._asl_cnn_labels = self._default_cnn_labels()
                self._cnn_asl = SignLanguageCNN(num_classes=len(self._asl_cnn_labels))
                self._cnn_asl.load(os.path.join(settings.MODELS_DIR, "asl_cnn.keras"))
            return self._cnn_asl
        else: # KSL
            if self._cnn_ksl is None:
                label_path = os.path.join(settings.DATA_DIR, "processed/ksl_cnn_dataset/ksl_cnn_labels.json")
                self._ksl_cnn_labels = self._load_labels(label_path)
                if not self._ksl_cnn_labels: raise RuntimeError("KSL CNN model labels not found.")
                self._cnn_ksl = SignLanguageCNN(num_classes=len(self._ksl_cnn_labels))
                self._cnn_ksl.load(os.path.join(settings.MODELS_DIR, "ksl_cnn.keras"))
            return self._cnn_ksl

    def get_lstm(self, language: str = "ASL") -> SignLanguageLSTM:
        # This part remains the same, for dynamic signs
        lang = language.upper()
        if lang == "ASL":
            if self._lstm_asl is None:
                self._asl_lstm_labels = self._default_lstm_labels()
                self._lstm_asl = SignLanguageLSTM(num_classes=len(self._asl_lstm_labels))
                self._lstm_asl.load(os.path.join(settings.MODELS_DIR, "asl_lstm.keras"))
            return self._lstm_asl
        else:
            if self._lstm_ksl is None:
                # Fallback to default labels if no specific KSL LSTM model is trained
                self._ksl_lstm_labels = self._default_lstm_labels() 
                self._lstm_ksl = SignLanguageLSTM(num_classes=len(self._ksl_lstm_labels))
                self._lstm_ksl.load(os.path.join(settings.MODELS_DIR, "ksl_lstm.keras"))
            return self._lstm_ksl

    def get_cnn_labels(self, language: str = "ASL") -> List[str]:
        self.get_cnn(language)
        return self._asl_cnn_labels if language.upper() == "ASL" else self._ksl_cnn_labels

    def get_lstm_labels(self, language: str = "ASL") -> List[str]:
        self.get_lstm(language)
        return self._asl_lstm_labels if language.upper() == "ASL" else self._ksl_lstm_labels

    @staticmethod
    def _default_cnn_labels() -> List[str]:
        return list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ["space", "del", "nothing"]

    @staticmethod
    def _default_lstm_labels() -> List[str]:
        return ["hello", "thank you", "i love you"]

    def models_status(self) -> Dict[str, bool]:
        # (Unchanged)
        return {
            "asl_cnn_loaded": self._cnn_asl is not None, "ksl_cnn_loaded": self._cnn_ksl is not None,
            "asl_lstm_loaded": self._lstm_asl is not None, "ksl_lstm_loaded": self._lstm_ksl is not None,
            "asl_cnn_weights": os.path.exists(os.path.join(settings.MODELS_DIR, "asl_cnn.keras")),
            "ksl_cnn_weights": os.path.exists(os.path.join(settings.MODELS_DIR, "ksl_cnn.keras")),
            "asl_lstm_weights": os.path.exists(os.path.join(settings.MODELS_DIR, "asl_lstm.keras")),
            "ksl_lstm_weights": os.path.exists(os.path.join(settings.MODELS_DIR, "ksl_lstm.keras")),
        }
model_manager = ModelManager()

