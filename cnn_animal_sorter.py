import tensorflow as tf
from tensorflow.keras import layers, models
import numpy as np
import matplotlib.pyplot as plt
import os
from PIL import Image
import json

# -----------------------------
# Step 1: Load and preprocess images
# -----------------------------
def load_images(folder, img_size=(128, 128)):
    X, y = [], []
    classes = sorted(os.listdir(folder))  # folder names = class names
    for label, cls in enumerate(classes):
        cls_folder = os.path.join(folder, cls)
        for file in os.listdir(cls_folder):
            img_path = os.path.join(cls_folder, file)
            img = Image.open(img_path).resize(img_size)
            X.append(np.array(img)/255.0)  # normalize pixels
            y.append(label)
    return np.array(X), np.array(y), classes

# Load your images
X, y, class_names = load_images(r"C:\Users\jmos6\Desktop\Computer_science\My_Own_Foto_recognizer\data\animals")  # replace with your path

# Shuffle dataset
indices = np.arange(len(X))
np.random.shuffle(indices)
X, y = X[indices], y[indices]

# Split train/test
split = int(0.8 * len(X))
X_train, X_test = X[:split], X[split:]
y_train, y_test = y[:split], y[split:]


model_path = r"C:\Users\jmos6\Desktop\Computer_science\My_Own_Foto_recognizer\animal_model.keras"

if os.path.exists(model_path):
    print("Loading existing model...")
    model = tf.keras.models.load_model(model_path)
else:
    print("Creating new model...")
    
    model = models.Sequential()
    model.add(layers.Conv2D(32, (3,3), activation='relu', input_shape=X_train.shape[1:]))
    model.add(layers.MaxPooling2D((2,2)))
    model.add(layers.Conv2D(64, (3,3), activation='relu'))
    model.add(layers.MaxPooling2D((2,2)))
    model.add(layers.Conv2D(64, (3,3), activation='relu'))

    model.add(layers.Flatten())
    model.add(layers.Dense(64, activation='relu'))
    model.add(layers.Dense(len(class_names), activation='softmax'))

    model.compile(
        optimizer='adam',
        loss='sparse_categorical_crossentropy',
        metrics=['accuracy']
    )

# -----------------------------
# Step 2: Build the CNN
# -----------------------------
#model = models.Sequential()
#model.add(layers.Conv2D(32, (3,3), activation='relu', input_shape=X_train.shape[1:]))
#model.add(layers.MaxPooling2D((2,2)))
#model.add(layers.Conv2D(64, (3,3), activation='relu'))
#model.add(layers.MaxPooling2D((2,2)))
#model.add(layers.Conv2D(64, (3,3), activation='relu'))

#model.add(layers.Flatten())
#model.add(layers.Dense(64, activation='relu'))
#model.add(layers.Dense(len(class_names), activation='softmax'))

#model.compile(optimizer='adam',
#              loss='sparse_categorical_crossentropy',
#              metrics=['accuracy'])

# -----------------------------
# Step 3: Train the model
# -----------------------------
history = model.fit(X_train, y_train, epochs=10, batch_size=32,
                    validation_data=(X_test, y_test))

model.save(model_path)
print("Model saved!")
labels_path = os.path.join(os.path.dirname(model_path), "class_names.json")
with open(labels_path, "w", encoding="utf-8") as f:
    json.dump(class_names, f)
print("Class names saved!")

# -----------------------------
# Step 4: Evaluate
# -----------------------------
test_loss, test_acc = model.evaluate(X_test, y_test)
print(f"Test Accuracy: {test_acc*100:.2f}%")

# -----------------------------
# Step 5: Make predictions
# -----------------------------
sample = X_test[0:1]
pred = model.predict(sample)
pred_class = class_names[np.argmax(pred)]
print("Predicted class:", pred_class)

#show the image
plt.imshow(sample[0])
plt.show()