"""
Person Detection Model - TFLite Conversion Script
Converts trained Keras model to INT8 quantized TFLite and exports as C array.

Usage:
    python convert_person_model.py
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
MODEL_DIR = os.path.join(os.path.dirname(__file__), "Models")
KERAS_MODEL_PATH = os.path.join(MODEL_DIR, "person_detect.h5")
TFLITE_MODEL_PATH = os.path.join(MODEL_DIR, "person_detect.tflite")

# Export paths (C array for STM32)
EXPORT_DIR = os.path.join(
    os.path.dirname(__file__),
    "F746NG_SafetyKit", "Core", "Src"
)
EXPORT_HEADER_DIR = os.path.join(
    os.path.dirname(__file__),
    "F746NG_SafetyKit", "Core", "Inc"
)

os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(EXPORT_HEADER_DIR, exist_ok=True)

# ============================================================================
# Load Representative Dataset for Quantization
# ============================================================================
print("=" * 60)
print("Loading representative dataset for quantization...")
print("=" * 60)

try:
    import tensorflow_datasets as tfds
    
    ds_train = tfds.load('visual_wake_words', split='train', as_supervised=False)
    
    def get_representative_images():
        """Get images from VWW dataset for representative dataset."""
        images = []
        for example in ds_train.take(200):
            image = tf.image.resize(example['image'], IMG_SIZE)
            image = tf.cast(image, tf.float32) / 255.0
            images.append(image.numpy())
        return np.array(images, dtype=np.float32)
    
    representative_images = get_representative_images()
    print(f"Loaded {len(representative_images)} representative images from VWW")
    
except Exception as e:
    print(f"VWW not available: {e}")
    print("Using CIFAR-10 as fallback for representative dataset...")
    
    (train_images, _), _ = keras.datasets.cifar10.load_data()
    train_images = tf.image.resize(train_images[:200], IMG_SIZE).numpy()
    representative_images = train_images.astype(np.float32) / 255.0
    print(f"Loaded {len(representative_images)} representative images from CIFAR-10")


def representative_dataset():
    """Generator for representative dataset (used in INT8 quantization)."""
    for i in range(0, len(representative_images), 1):
        yield [representative_images[i:i+1]]

# ============================================================================
# Load and Convert Model
# ============================================================================
print("\n" + "=" * 60)
print("Loading Keras model...")
print("=" * 60)

model = keras.models.load_model(KERAS_MODEL_PATH)
print(f"Model loaded: {KERAS_MODEL_PATH}")
print(f"Input shape: {model.input_shape}")
print(f"Output shape: {model.output_shape}")

# Convert to TFLite with INT8 quantization
print("\n" + "=" * 60)
print("Converting to INT8 quantized TFLite...")
print("=" * 60)

converter = tf.lite.TFLiteConverter.from_keras_model(model)
converter.optimizations = [tf.lite.Optimize.DEFAULT]
converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
converter.representative_dataset = representative_dataset
converter.inference_input_type = tf.uint8
converter.inference_output_type = tf.uint8

tflite_model = converter.convert()

# Save .tflite file
with open(TFLITE_MODEL_PATH, "wb") as f:
    f.write(tflite_model)

tflite_size_kb = len(tflite_model) / 1024
print(f"TFLite model saved: {TFLITE_MODEL_PATH}")
print(f"TFLite model size: {tflite_size_kb:.1f} KB")

# ============================================================================
# Verify TFLite Model
# ============================================================================
print("\n" + "=" * 60)
print("Verifying TFLite model...")
print("=" * 60)

interpreter = tf.lite.Interpreter(model_path=TFLITE_MODEL_PATH)
interpreter.allocate_tensors()

input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()

print(f"Input: shape={input_details[0]['shape']}, dtype={input_details[0]['dtype']}")
print(f"Output: shape={output_details[0]['shape']}, dtype={output_details[0]['dtype']}")
print(f"Input quantization: {input_details[0].get('quantization', 'N/A')}")
print(f"Output quantization: {output_details[0].get('quantization', 'N/A')}")

# Quick inference test
test_input = np.random.randint(0, 256, size=(1, 96, 96, 3)).astype(np.uint8)
interpreter.set_tensor(input_details[0]['index'], test_input)
interpreter.invoke()
test_output = interpreter.get_tensor(output_details[0]['index'])
print(f"Test inference output: {test_output}")
print(f"  not_person={test_output[0][0]}, person={test_output[0][1]}")

# ============================================================================
# Export as C Array
# ============================================================================
print("\n" + "=" * 60)
print("Exporting as C array for STM32...")
print("=" * 60)

def convert_tflite_to_c_array(tflite_data, cpp_path, h_path, var_name="person_detect_model_tflite"):
    """Convert TFLite model binary to C array files."""
    
    # Write .cpp file
    with open(cpp_path, 'w') as f:
        f.write('/*\n')
        f.write(' * Person Detection Model - TFLite INT8 Quantized\n')
        f.write(f' * Model size: {len(tflite_data)} bytes ({len(tflite_data)/1024:.1f} KB)\n')
        f.write(' * Input: 96x96x3 uint8 RGB\n')
        f.write(' * Output: 2 uint8 values [not_person, person]\n')
        f.write(' *\n')
        f.write(' * Auto-generated by convert_person_model.py\n')
        f.write(' */\n\n')
        f.write(f'const unsigned char {var_name}[] = {{\n')
        
        for i, byte in enumerate(tflite_data):
            if i % 12 == 0:
                f.write('  ')
            f.write(f'0x{byte:02x}, ')
            if (i + 1) % 12 == 0:
                f.write('\n')
        
        f.write('\n};\n')
        f.write(f'const unsigned int {var_name}_len = {len(tflite_data)};\n')
    
    # Write .h file
    with open(h_path, 'w') as f:
        f.write('#ifndef PERSON_DETECT_MODEL_H_\n')
        f.write('#define PERSON_DETECT_MODEL_H_\n\n')
        f.write(f'extern const unsigned char {var_name}[];\n')
        f.write(f'extern const unsigned int {var_name}_len;\n\n')
        f.write('#endif /* PERSON_DETECT_MODEL_H_ */\n')
    
    print(f"C++ source: {cpp_path}")
    print(f"Header:     {h_path}")
    print(f"Array size: {len(tflite_data)} bytes")

cpp_path = os.path.join(EXPORT_DIR, "person_detect_model.cpp")
h_path = os.path.join(EXPORT_HEADER_DIR, "person_detect_model.h")

convert_tflite_to_c_array(tflite_model, cpp_path, h_path)

print("\n" + "=" * 60)
print("DONE! Model is ready for STM32 deployment.")
print("=" * 60)
print(f"\nSummary:")
print(f"  Keras model:  {KERAS_MODEL_PATH}")
print(f"  TFLite model: {TFLITE_MODEL_PATH} ({tflite_size_kb:.1f} KB)")
print(f"  C++ source:   {cpp_path}")
print(f"  C++ header:   {h_path}")

if tflite_size_kb > 300:
    print(f"\n⚠️  WARNING: Model size ({tflite_size_kb:.1f} KB) exceeds 300 KB!")
    print("    Consider using smaller alpha or reducing input size.")
else:
    print(f"\n✅ Model size ({tflite_size_kb:.1f} KB) is within limits for STM32F746.")
