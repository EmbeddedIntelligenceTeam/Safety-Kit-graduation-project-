# Safety Kit Graduation Project

Welcome to the **Safety Kit Graduation Project**! This project is an advanced, embedded AI-powered safety monitoring system built for the **STM32F746G-Discovery (Cortex-M7)** board. The system leverages on-device Machine Learning (TinyML) to provide real-time, proactive safety alerts across four distinct environmental and physical domains: Temperature, Motion (Fall Detection), Vision (Person Detection), and Audio (Keyword/Alarm Spotting).

## Project Overview

The Safety Kit is composed of four independent modules that run on the STM32 MCU. It utilizes a combination of **TensorFlow Lite for Microcontrollers (TFLite Micro)**, **CMSIS-DSP**, and custom pure-C ML inference engines to process sensor data locally without needing a cloud connection. Some modules are paired with Python-based PC dashboards for real-time telemetry, cross-verification, and logging over a high-speed UART connection.

### Core Modules

#### 1. Temperature Module (Proactive Anomaly Detection)
- **Sensor:** HTS221 (I2C) Temperature/Humidity sensor.
- **ML Model:** Linear Regression (5-feature sliding window) running completely in C.
- **Functionality:** Predicts the *next* temperature reading based on the last 5 readings to proactively trigger warnings before critical thresholds (40°C) are reached.
- **Dashboard:** A Python terminal dashboard (`py_safety_dashboard.py`) displays real-time actual vs. predicted temperatures, prediction errors, and color-coded alarms (NORMAL, WARNING, CRITICAL) logging to `safety_log.csv`.

#### 2. Accelerometer Module (Fall Detection)
- **Sensor:** Bosch BNO055 9-axis IMU (I2C).
- **ML Model:** Decision Tree Classifier trained on the public SisFall dataset. Model exported to C arrays using `sklearn2c`.
- **Functionality:** Extracts 10 features (mean, positive counts, FFT standard deviation, SMA) over 64-sample windows using CMSIS-DSP. Runs inference on-chip to detect falls (ADL vs. FALL). Triggers a 5-second LED alarm upon fall detection.
- **Dashboard:** A Python dashboard (`py_fall_dashboard.py`) runs the exact same model on the PC to cross-verify the MCU's classification and log events.

#### 3. Camera Module (Person Detection)
- **Sensor:** OV5640 5MP CMOS camera (DCMI + DMA).
- **ML Model:** HOG (Histogram of Oriented Gradients) + INT8 Quantized MLP Neural Network (deployed via TFLite Micro). A CNN MobileNetV1 model was also trained as an experimental alternative.
- **Functionality:** Captures 640x480 RGB565 frames, resizes to 96x96 grayscale, extracts a 900-dimensional HOG feature vector, and runs inference through TFLM to detect the presence of a person. Illuminates an LED when a person is detected.
- **Memory Management:** Effectively utilizes the external SDRAM for image buffering and internal RAM for the TFLite tensor arena to avoid DMA conflicts.

#### 4. Microphone Module (Alarm/Keyword Spotting)
- **Sensor:** On-board MEMS Microphone (SAI2, 16kHz mono).
- **ML Model:** Custom CNN model via TFLite Micro for binary classification ("alarm" vs. "not_alarm").
- **Functionality:** Captures 1-second audio buffers. Extracts 13 MFCCs (Mel-Frequency Cepstral Coefficients) over 30 frames using a custom pipeline powered by CMSIS-DSP. Runs inference to detect specific safety-related alarm sounds.
- **Alert:** Triggers a 5-second LED alarm if the alarm confidence threshold is met.

## Technology Stack

- **Hardware:** STM32F746G-Discovery (Cortex-M7), BNO055 IMU, OV5640 Camera
- **Embedded Software:** C/C++, STM32 HAL, CMSIS-DSP, TensorFlow Lite for Microcontrollers (TFLM)
- **PC Software (Dashboards):** Python, `pyserial`, `numpy`, `scikit-learn`
- **Machine Learning Training:** TensorFlow/Keras, Scikit-learn, `sklearn2c`

## Repository Structure

```
📦 Safety-Kit-graduation-project
 ┣ 📂 accelerometer       # Fall detection firmware and PC dashboard
 ┣ 📂 camera              # Person detection firmware, TFLite models, and training scripts
 ┣ 📂 microphone          # KWS / Alarm sound detection firmware
 ┗ 📂 temperature         # Temp prediction firmware, dataset, and PC dashboard
```

## Communication Protocol

The PC dashboards (for the Temperature and Accelerometer modules) communicate with the STM32 board via a high-speed UART connection at **2,000,000 baud** (2 Mbps). A custom binary packet protocol is implemented in both C (`lib_serial.c`) and Python (`py_serial.py`) to transmit features, predictions, and telemetry reliably.

## Team

- **Taner Kahyaoğlu** ([@tnrkhy](https://github.com/tnrkhy))
- **Yusuf Zivaroğlu** ([@yusufzvr](https://github.com/yusufzvr))

Both members worked jointly on all four modules, from model training to firmware integration.
