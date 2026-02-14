#!/usr/bin/env python3
"""
OpenFlexure Edge Client - Raspberry Pi
Real-time AI blood cell detection with cloud sync via MQTT

Author: OpenFlexure Cloud Team
License: MIT
"""

import json
import time
import logging
import argparse
from datetime import datetime
from pathlib import Path

# Camera
try:
    from picamera2 import Picamera2
except ImportError:
    print("⚠️  Picamera2 not available - using mock camera")
    Picamera2 = None

# MQTT
import paho.mqtt.client as mqtt

# AI Inference
try:
    import tflite_runtime.interpreter as tflite
except ImportError:
    import tensorflow.lite as tflite

import numpy as np
import cv2

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== Configuration ====================

class Config:
    """Configuration loaded from config.json"""
    
    def __init__(self, config_path="config.json"):
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        self.device_id = config["device_id"]
        self.mqtt_broker = config["mqtt_broker"]
        self.mqtt_port = config.get("mqtt_port", 1883)
        self.model_path = config["model_path"]
        self.capture_interval = config.get("capture_interval", 5)
        self.confidence_threshold = config.get("confidence_threshold", 0.5)
        self.image_width = config.get("image_width", 640)
        self.image_height = config.get("image_height", 640)

# ==================== Camera ====================

class Camera:
    """Camera wrapper for Picamera2"""
    
    def __init__(self, width=640, height=640):
        self.width = width
        self.height = height
        
        if Picamera2 is None:
            logger.warning("⚠️  Using mock camera (Picamera2 not available)")
            self.camera = None
        else:
            self.camera = Picamera2()
            config = self.camera.create_still_configuration(
                main={"size": (width, height), "format": "RGB888"}
            )
            self.camera.configure(config)
            self.camera.start()
            logger.info(f"✅ Camera initialized: {width}x{height}")
    
    def capture(self):
        """Capture image from camera"""
        if self.camera is None:
            # Mock image for testing
            return np.random.randint(0, 255, (self.height, self.width, 3), dtype=np.uint8)
        
        return self.camera.capture_array()
    
    def stop(self):
        """Stop camera"""
        if self.camera:
            self.camera.stop()

# ==================== AI Detector ====================

class BloodCellDetector:
    """TFLite blood cell detector"""
    
    def __init__(self, model_path, confidence_threshold=0.5):
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self.class_names = ["RBC", "WBC", "platelet"]
        
        # Load model
        logger.info(f"📦 Loading model: {model_path}")
        self.interpreter = tflite.Interpreter(model_path=model_path)
        self.interpreter.allocate_tensors()
        
        # Get input/output details
        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()
        
        self.input_shape = self.input_details[0]['shape']
        logger.info(f"✅ Model loaded - Input shape: {self.input_shape}")
    
    def preprocess(self, image):
        """Preprocess image for model"""
        # Resize
        target_size = (self.input_shape[1], self.input_shape[2])
        resized = cv2.resize(image, target_size)
        
        # Normalize to [0, 1]
        normalized = resized.astype(np.float32) / 255.0
        
        # Add batch dimension
        batched = np.expand_dims(normalized, axis=0)
        
        return batched
    
    def detect(self, image):
        """Run detection on image"""
        start_time = time.time()
        
        # Preprocess
        input_data = self.preprocess(image)
        
        # Inference
        self.interpreter.set_tensor(self.input_details[0]['index'], input_data)
        self.interpreter.invoke()
        
        # Get outputs (assumes YOLOv8 format)
        boxes = self.interpreter.get_tensor(self.output_details[0]['index'])[0]
        scores = self.interpreter.get_tensor(self.output_details[1]['index'])[0]
        classes = self.interpreter.get_tensor(self.output_details[2]['index'])[0]
        
        # Postprocess
        detections = self.postprocess(boxes, scores, classes)
        
        # Calculate performance metrics
        inference_time = (time.time() - start_time) * 1000  # ms
        fps = 1000 / inference_time if inference_time > 0 else 0
        
        return detections, inference_time, fps
    
    def postprocess(self, boxes, scores, classes):
        """Filter and format detections"""
        detections = []
        class_counts = {"RBC": 0, "WBC": 0, "platelet": 0}
        
        for i in range(len(scores)):
            if scores[i] > self.confidence_threshold:
                class_id = int(classes[i])
                class_name = self.class_names[class_id]
                
                detections.append({
                    "class": class_name,
                    "confidence": float(scores[i]),
                    "bbox": boxes[i].tolist()
                })
                
                class_counts[class_name] += 1
        
        return {
            "boxes": detections,
            "class_counts": class_counts,
            "total_objects": len(detections)
        }

# ==================== MQTT Client ====================

class CloudMQTTClient:
    """MQTT client for cloud communication"""
    
    def __init__(self, device_id, broker, port=1883):
        self.device_id = device_id
        self.broker = broker
        self.port = port
        
        self.client = mqtt.Client(client_id=device_id)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.connected = False
    
    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.connected = True
            logger.info(f"✅ MQTT connected to {self.broker}:{self.port}")
            self.send_online_status()
        else:
            logger.error(f"❌ MQTT connection failed: {rc}")
    
    def _on_disconnect(self, client, userdata, rc):
        self.connected = False
        if rc != 0:
            logger.warning(f"⚠️  MQTT unexpected disconnect: {rc}")
    
    def connect(self):
        """Connect to MQTT broker"""
        logger.info(f"🔌 Connecting to MQTT broker: {self.broker}:{self.port}")
        self.client.connect(self.broker, self.port, keepalive=60)
        self.client.loop_start()
        
        # Wait for connection
        timeout = 10
        start = time.time()
        while not self.connected and (time.time() - start) < timeout:
            time.sleep(0.1)
        
        return self.connected
    
    def send_online_status(self):
        """Send device online status"""
        topic = f"microscope/{self.device_id}/status/online"
        payload = {
            "firmware_version": "1.0.0",
            "hardware_version": "v2",
            "timestamp": datetime.utcnow().isoformat()
        }
        self.client.publish(topic, json.dumps(payload), qos=1)
        logger.info("📡 Sent online status")
    
    def send_detection(self, detections, inference_time, fps):
        """Send detection results to cloud"""
        topic = f"microscope/{self.device_id}/status/detection"
        payload = {
            "detector_type": "yolov8_tflite",
            "detection_data": {"boxes": detections["boxes"]},
            "total_objects": detections["total_objects"],
            "class_counts": detections["class_counts"],
            "inference_time_ms": inference_time,
            "fps": fps,
            "image_storage_path": f"images/{self.device_id}/{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.jpg",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        self.client.publish(topic, json.dumps(payload), qos=1)
        logger.info(f"📤 Detection sent: {detections['class_counts']} ({detections['total_objects']} objects)")
    
    def disconnect(self):
        """Disconnect from MQTT"""
        self.client.loop_stop()
        self.client.disconnect()
        logger.info("🔌 MQTT disconnected")

# ==================== Main Application ====================

class MicroscopeClient:
    """Main microscope client application"""
    
    def __init__(self, config_path="config.json"):
        # Load configuration
        self.config = Config(config_path)
        logger.info(f"🔬 Microscope Client Starting - Device ID: {self.config.device_id}")
        
        # Initialize components
        self.camera = Camera(self.config.image_width, self.config.image_height)
        self.detector = BloodCellDetector(self.config.model_path, self.config.confidence_threshold)
        self.mqtt = CloudMQTTClient(self.config.device_id, self.config.mqtt_broker, self.config.mqtt_port)
        
        # Connect to cloud
        if not self.mqtt.connect():
            raise ConnectionError("Failed to connect to MQTT broker")
    
    def run_single_cycle(self):
        """Run single detection cycle"""
        # Capture image
        image = self.camera.capture()
        
        # Run AI detection
        detections, inference_time, fps = self.detector.detect(image)
        
        # Send to cloud
        self.mqtt.send_detection(detections, inference_time, fps)
        
        logger.info(f"✅ Cycle complete: {detections['total_objects']} objects, {inference_time:.1f}ms, {fps:.1f} FPS")
        
        return detections
    
    def run_continuous(self):
        """Run continuous detection loop"""
        logger.info(f"🔄 Starting continuous detection (interval: {self.config.capture_interval}s)")
        
        try:
            while True:
                self.run_single_cycle()
                time.sleep(self.config.capture_interval)
                
        except KeyboardInterrupt:
            logger.info("\n🛑 Stopping...")
        finally:
            self.stop()
    
    def stop(self):
        """Cleanup and stop"""
        self.camera.stop()
        self.mqtt.disconnect()
        logger.info("👋 Microscope client stopped")

# ==================== CLI ====================

def main():
    parser = argparse.ArgumentParser(description="OpenFlexure Edge Client")
    parser.add_argument("--config", default="config.json", help="Config file path")
    parser.add_argument("--once", action="store_true", help="Run single detection and exit")
    args = parser.parse_args()
    
    # Create client
    client = MicroscopeClient(args.config)
    
    # Run
    if args.once:
        client.run_single_cycle()
        client.stop()
    else:
        client.run_continuous()

if __name__ == "__main__":
    main()
