"""
Person Detection Model Training Script
Edge AI Safety Kit - Binary Classification (Person / Not Person)

Uses Visual Wake Words (VWW) dataset derived from COCO.
Model: MobileNetV1 alpha=0.25, input 96x96x3, output 2 classes.
"""

import os
import numpy as np
import tensorflow as tf
from tensorflow import keras

# ============================================================================
# Configuration
# ============================================================================
IMG_SIZE = (96, 96)
INPUT_SHAPE = (96, 96, 3)
NUM_CLASSES = 2
BATCH_SIZE = 32
EPOCHS = 30
MODEL_SAVE_DIR = os.path.join(os.path.dirname(__file__), "Models")
MODEL_SAVE_PATH = os.path.join(MODEL_SAVE_DIR, "person_detect.h5")

os.makedirs(MODEL_SAVE_DIR, exist_ok=True)

# ============================================================================
# Dataset Loading - Visual Wake Words (VWW)
# ============================================================================
print("=" * 60)
print("Loading Visual Wake Words Dataset...")
print("=" * 60)

try:
    import tensorflow_datasets as tfds
    
    # VWW dataset: binary classification - "person" vs "not person"
    # Derived from COCO dataset, specifically designed for microcontrollers
    ds_train, ds_val = tfds.load(
        'visual_wake_words',
        split=['train', 'validation'],
        as_supervised=False,
        shuffle_files=True
    )
    
    def preprocess_vww(example):
        """Preprocess VWW dataset examples."""
        image = example['image']
        label = example['label']  # 0: not person, 1: person
        
        # Resize to target size
        image = tf.image.resize(image, IMG_SIZE)
        image = tf.cast(image, tf.float32) / 255.0
        
        # One-hot encode labels
        label = tf.one_hot(label, NUM_CLASSES)
        return image, label
    
    train_ds = ds_train.map(preprocess_vww, num_parallel_calls=tf.data.AUTOTUNE)
    val_ds = ds_val.map(preprocess_vww, num_parallel_calls=tf.data.AUTOTUNE)
    
    # Apply batching and prefetching
    train_ds = train_ds.shuffle(10000).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    val_ds = val_ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    
    USE_TFDS = True
    print("VWW dataset loaded successfully!")
    
except Exception as e:
    print(f"Could not load VWW dataset: {e}")
    print("\nFalling back to COCO-based person detection dataset...")
    print("Generating synthetic dataset for testing purposes...")
    print("NOTE: For production, install tensorflow_datasets and download VWW:")
    print("  pip install tensorflow_datasets")
    print("  The dataset will auto-download on first use.")
    
    USE_TFDS = False
    
    # Fallback: Use a simple approach with CIFAR-10 as a stand-in
    # Map CIFAR-10 categories to person/not_person for testing pipeline
    # In production, replace this with actual VWW or custom COCO subset
    print("\nUsing CIFAR-10 as stand-in dataset for pipeline testing...")
    print("(Deer/Horse/Frog = 'person-like', rest = 'not person')")
    print("WARNING: This is only for testing the pipeline. Use VWW for real training!")
    
    (train_images, train_labels), (val_images, val_labels) = keras.datasets.cifar10.load_data()
    
    # Resize to 96x96
    train_images = tf.image.resize(train_images, IMG_SIZE).numpy()
    val_images = tf.image.resize(val_images, IMG_SIZE).numpy()
    
    # Normalize
    train_images = train_images.astype(np.float32) / 255.0
    val_images = val_images.astype(np.float32) / 255.0
    
    # Binary labels: certain classes as "person-like" for testing
    # CIFAR-10: 0=airplane, 1=automobile, 2=bird, 3=cat, 4=deer,
    #           5=dog, 6=frog, 7=horse, 8=ship, 9=truck
    person_classes = [3, 4, 5, 7]  # Animals as person-like for testing
    train_labels_binary = np.isin(train_labels.flatten(), person_classes).astype(np.int32)
    val_labels_binary = np.isin(val_labels.flatten(), person_classes).astype(np.int32)
    
    train_labels_onehot = keras.utils.to_categorical(train_labels_binary, NUM_CLASSES)
    val_labels_onehot = keras.utils.to_categorical(val_labels_binary, NUM_CLASSES)
    
    train_ds = tf.data.Dataset.from_tensor_slices((train_images, train_labels_onehot))
    train_ds = train_ds.shuffle(10000).batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    
    val_ds = tf.data.Dataset.from_tensor_slices((val_images, val_labels_onehot))
    val_ds = val_ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)

# ============================================================================
# Data Augmentation
# ============================================================================
data_augmentation = keras.Sequential([
    keras.layers.RandomFlip("horizontal"),
    keras.layers.RandomRotation(0.1),
    keras.layers.RandomZoom(0.1),
    keras.layers.RandomBrightness(0.1),
    keras.layers.RandomContrast(0.1),
])

# ============================================================================
# Model Architecture - MobileNetV1 alpha=0.25
# ============================================================================
print("\n" + "=" * 60)
print("Building MobileNetV1 alpha=0.25 model...")
print("=" * 60)

# Load MobileNetV1 with alpha=0.25 (very small model, ~0.5M params)
base_model = keras.applications.MobileNet(
    input_shape=INPUT_SHAPE,
    alpha=0.25,
    depth_multiplier=1,
    include_top=False,
    weights='imagenet',
    pooling='avg'
)

# Freeze base model layers initially
base_model.trainable = False

# Build the complete model
inputs = keras.Input(shape=INPUT_SHAPE)
x = data_augmentation(inputs)
x = base_model(x, training=False)
x = keras.layers.Dropout(0.2)(x)
outputs = keras.layers.Dense(NUM_CLASSES, activation='softmax')(x)

model = keras.Model(inputs, outputs)

model.summary()

# ============================================================================
# Phase 1: Train top layers only
# ============================================================================
print("\n" + "=" * 60)
print("Phase 1: Training top layers (base frozen)...")
print("=" * 60)

model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=1e-3),
    loss='categorical_crossentropy',
    metrics=['accuracy']
)

callbacks_phase1 = [
    keras.callbacks.EarlyStopping(
        monitor='val_loss',
        patience=5,
        restore_best_weights=True,
        verbose=1
    ),
]

history1 = model.fit(
    train_ds,
    epochs=10,
    validation_data=val_ds,
    callbacks=callbacks_phase1,
    verbose=1
)

# ============================================================================
# Phase 2: Fine-tune with unfrozen base model
# ============================================================================
print("\n" + "=" * 60)
print("Phase 2: Fine-tuning entire model...")
print("=" * 60)

# Unfreeze base model
base_model.trainable = True

# Use lower learning rate for fine-tuning
model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=1e-4),
    loss='categorical_crossentropy',
    metrics=['accuracy']
)

callbacks_phase2 = [
    keras.callbacks.ModelCheckpoint(
        MODEL_SAVE_PATH,
        monitor='val_accuracy',
        save_best_only=True,
        mode='max',
        verbose=1
    ),
    keras.callbacks.EarlyStopping(
        monitor='val_loss',
        patience=5,
        restore_best_weights=True,
        verbose=1
    ),
    keras.callbacks.ReduceLROnPlateau(
        monitor='val_loss',
        factor=0.5,
        patience=3,
        min_lr=1e-6,
        verbose=1
    ),
]

history2 = model.fit(
    train_ds,
    epochs=EPOCHS,
    validation_data=val_ds,
    callbacks=callbacks_phase2,
    verbose=1
)

# ============================================================================
# Evaluation
# ============================================================================
print("\n" + "=" * 60)
print("Evaluating model...")
print("=" * 60)

# Load best model
model = keras.models.load_model(MODEL_SAVE_PATH)
loss, accuracy = model.evaluate(val_ds, verbose=1)
print(f"\nValidation Loss: {loss:.4f}")
print(f"Validation Accuracy: {accuracy:.4f}")
print(f"\nModel saved to: {MODEL_SAVE_PATH}")
print(f"Model size: {os.path.getsize(MODEL_SAVE_PATH) / 1024:.1f} KB")
