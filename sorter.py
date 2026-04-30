import json
import os
import shutil
from pathlib import Path

import numpy as np
import tensorflow as tf
from PIL import Image, UnidentifiedImageError

PROJECT_DIR = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_DIR / "animal_model.keras"
LABELS_PATH = PROJECT_DIR / "class_names.json"
OUTPUT_DIR = PROJECT_DIR / "output"

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model file not found at {MODEL_PATH}")

model = tf.keras.models.load_model(MODEL_PATH)

if LABELS_PATH.exists():
    with open(LABELS_PATH, "r", encoding="utf-8") as f:
        class_names = json.load(f)
else:
    class_names = ["cat", "dog", "horse"]


def predict_image(img_path: Path) -> str:
    with Image.open(img_path) as img:
        img = img.convert("RGB")
        img = img.resize((128, 128))
        img_array = np.array(img, dtype=np.float32) / 255.0

    img_array = np.expand_dims(img_array, axis=0)
    prediction = model.predict(img_array, verbose=0)
    predicted_index = int(np.argmax(prediction))

    if predicted_index >= len(class_names):
        raise ValueError("Predicted class index is outside class_names range.")

    return class_names[predicted_index]


def sort_images(input_folder: str, output_folder: str) -> str:
    input_path = Path(input_folder)
    print("=== SORT STARTED ===")
    print("Input folder:", input_folder)
    print("Exists:", Path(input_folder).exists())

    if not input_path.exists():
        raise FileNotFoundError(f"Input folder not found: {input_path}")

    output_path = Path(output_folder)

    if output_path.exists():
        shutil.rmtree(output_path)
    output_path.mkdir(parents=True, exist_ok=True)

    processed_count = 0
    skipped_count = 0

    for file_path in input_path.rglob("*"):
        print("Found:", file_path)
        if not file_path.is_file():
            print("Skipping (not a file)")
            continue

        if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
            print("Skipping (invalid extension):", file_path.suffix)
            skipped_count += 1
            continue

        try:
            print("Processing image:", file_path)
            predicted_label = predict_image(file_path)
            print("Predicted label:", predicted_label)
            label_folder = output_path / predicted_label
            label_folder.mkdir(parents=True, exist_ok=True)

            destination = label_folder / file_path.name

            if destination.exists():
                stem = destination.stem
                suffix = destination.suffix
                counter = 1
                while destination.exists():
                    destination = label_folder / f"{stem}_{counter}{suffix}"
                    counter += 1

            shutil.copy2(file_path, destination)
            print("Copying to:", destination)
            processed_count += 1

        except (UnidentifiedImageError, OSError, ValueError) as e:
            print("❌ Failed processing:", file_path)
            print("Error:", e)
            skipped_count += 1
        except Exception as e:
            print("💥 CRITICAL ERROR on:", file_path)
            import traceback
            traceback.print_exc()
            skipped_count += 1

    if processed_count == 0:
        raise RuntimeError("No images could be processed.")

    print(f"Processed: {processed_count}, skipped: {skipped_count}")
    return str(output_path)