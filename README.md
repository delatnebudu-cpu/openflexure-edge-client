# 🔬 OpenFlexure Edge Client

Raspberry Pi client pro OpenFlexure mikroskopy s real-time AI detekcí krevních buněk a cloud synchronizací.

[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-Zero%202%20W%20%7C%204-red.svg)](https://www.raspberrypi.org/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

---

## ✨ Features

- 🔬 **Real-time image capture** pomocí Picamera2
- 🧠 **On-device AI inference** (YOLOv8 TFLite INT8)
- 📡 **Cloud sync přes MQTT** - automatické odesílání výsledků
- ⚡ **Optimalizováno pro RPi Zero 2 W** (512MB RAM)
- 🔄 **Auto-reconnect** při výpadku sítě
- 📊 **Performance monitoring** (inference time, FPS)
- 🚀 **Systemd service** pro auto-start

---

## 🖥️ Hardware Requirements

### Doporučeno:
- **Raspberry Pi Zero 2 W** (512MB RAM)
- **Raspberry Pi Camera Module v2** nebo HQ Camera
- **microSD karta 16GB+** (doporučeno 32GB)
- **Power supply 5V/2.5A**

### Alternativy:
- Raspberry Pi 4 (2GB+) - více výkonu
- Raspberry Pi 3B+ - kompatibilní

---

## 🚀 Quick Start

### 1. Příprava SD karty

**Doporučený OS: OpenFlexure LiteOS** (obsahuje předinstalované camera libraries)

Alternativa: Raspberry Pi OS Lite (64-bit)

```bash
# Stáhni: https://www.raspberrypi.com/software/
# Nebo OpenFlexure LiteOS: https://openflexure.org/downloads/
```

**Při flashování nastav:**
- ✅ Enable SSH
- ✅ WiFi credentials
- ✅ Hostname: `openflexure-rpi001`

### 2. První boot a připojení

```bash
# Z tvého počítače:
ssh pi@openflexure-rpi001.local
# Nebo:
ssh pi@192.168.x.x
```

### 3. Instalace edge clienta

```bash
# Clone repository
git clone https://github.com/your-username/openflexure-edge-client.git
cd openflexure-edge-client

# Spusť instalační script
chmod +x install/setup.sh
./install/setup.sh
```

### 4. Konfigurace

```bash
# Zkopíruj example config
cp config.json.example config.json

# Uprav nastavení
nano config.json
```

**config.json:**
```json
{
  "device_id": "rpi001",
  "mqtt_broker": "your-server.com",
  "mqtt_port": 1883,
  "model_path": "/home/pi/models/yolov8_blood_cells.tflite",
  "capture_interval": 5,
  "confidence_threshold": 0.5,
  "image_width": 640,
  "image_height": 640
}
```

### 5. Stažení AI modelu

```bash
# Stáhni YOLOv8 TFLite model
# (nahraď URL svým modelem)
wget -O ~/models/yolov8_blood_cells.tflite https://your-server.com/model.tflite
```

### 6. Test

```bash
# Jednorázový test
python3 microscope_client.py --once

# Continuous mode
python3 microscope_client.py
```

**Očekávaný výstup:**
```
🔬 Microscope Client Starting - Device ID: rpi001
📦 Loading model: /home/pi/models/yolov8_blood_cells.tflite
✅ Model loaded - Input shape: [1, 640, 640, 3]
✅ Camera initialized: 640x640
🔌 Connecting to MQTT broker: your-server.com:1883
✅ MQTT connected to your-server.com:1883
📡 Sent online status
📤 Detection sent: {'RBC': 12, 'WBC': 2, 'platelet': 1} (15 objects)
✅ Cycle complete: 15 objects, 156.3ms, 6.4 FPS
```

### 7. Enable auto-start

```bash
# Aktivuj systemd service
sudo systemctl enable microscope
sudo systemctl start microscope

# Zkontroluj status
sudo systemctl status microscope

# Sleduj logy
sudo journalctl -u microscope -f
```

---

## 📊 Performance

**Typická výkonnost na RPi Zero 2 W:**
- **Inference time:** 150-200ms
- **FPS:** 5-7 FPS
- **RAM usage:** ~200MB
- **Power consumption:** ~500mA @ 5V

**Optimalizace:**
- ✅ INT8 kvantizace modelu (-75% velikost)
- ✅ TFLite Runtime (ne full TensorFlow)
- ✅ Batch size = 1
- ✅ Input resolution 640x640

---

## 🔧 Konfigurace

### config.json parametry

| Parameter | Typ | Default | Popis |
|-----------|-----|---------|-------|
| `device_id` | string | "rpi001" | Unique ID mikroskopu |
| `mqtt_broker` | string | - | Adresa backend serveru |
| `mqtt_port` | int | 1883 | MQTT port |
| `model_path` | string | - | Cesta k TFLite modelu |
| `capture_interval` | int | 5 | Sekund mezi detekcemi |
| `confidence_threshold` | float | 0.5 | Min. confidence pro detekci |
| `image_width` | int | 640 | Šířka zachyceného obrázku |
| `image_height` | int | 640 | Výška zachyceného obrázku |

---

## 📡 MQTT Komunikace

### Odesílané zprávy:

**1. Online Status**
```
Topic: microscope/{device_id}/status/online
Payload: {
  "firmware_version": "1.0.0",
  "hardware_version": "v2",
  "timestamp": "2026-02-14T12:00:00Z"
}
```

**2. Detection Results**
```
Topic: microscope/{device_id}/status/detection
Payload: {
  "detector_type": "yolov8_tflite",
  "detection_data": {
    "boxes": [
      {"class": "RBC", "confidence": 0.95, "bbox": [...]},
      ...
    ]
  },
  "total_objects": 15,
  "class_counts": {"RBC": 12, "WBC": 2, "platelet": 1},
  "inference_time_ms": 156.3,
  "fps": 6.4,
  "timestamp": "2026-02-14T12:00:05Z"
}
```

---

## 🐛 Troubleshooting

### Camera not detected
```bash
# Zkontroluj připojení kamery
vcgencmd get_camera

# Měl bys vidět:
# supported=1 detected=1

# Pokud ne:
sudo raspi-config
# → Interface Options → Camera → Enable
```

### MQTT connection failed
```bash
# Zkontroluj síťové připojení
ping your-server.com

# Testuj MQTT přímo
mosquitto_sub -h your-server.com -p 1883 -t test

# Zkontroluj firewall na serveru
# Port 1883 musí být otevřený
```

### Model not found
```bash
# Zkontroluj cestu k modelu
ls -la ~/models/yolov8_blood_cells.tflite

# Zkontroluj config.json
cat config.json | grep model_path
```

### Out of memory
```bash
# Zvětši swap (pro RPi Zero 2 W)
sudo dphys-swapfile swapoff
sudo nano /etc/dphys-swapfile
# CONF_SWAPSIZE=1024
sudo dphys-swapfile setup
sudo dphys-swapfile swapon

# Nebo sniž rozlišení v config.json
```

---

## 🔄 Integrace s OpenFlexure Server

Pokud používáš OpenFlexure LiteOS s existujícím OpenFlexure serverem:

```python
# V OpenFlexure serveru přidej hook:
from microscope_client import MicroscopeClient

# Inicializuj cloud client
cloud_client = MicroscopeClient("config.json")

# Při každém capture z OpenFlexure UI:
def on_capture_callback(image):
    # Spusť AI detekci
    detections, inference_time, fps = cloud_client.detector.detect(image)
    # Pošli do cloudu
    cloud_client.mqtt.send_detection(detections, inference_time, fps)
```

---

## 📖 Dokumentace

- [Hardware Setup](docs/HARDWARE.md) - Montáž a hardware
- [Installation Guide](docs/INSTALLATION.md) - Detailní instalace
- [OpenFlexure Integration](docs/OPENFLEXURE_INTEGRATION.md) - Integrace s OpenFlexure OS

---

## 🔐 Security

- ⚠️ **TODO:** MQTT SSL/TLS support
- ⚠️ **TODO:** Device authentication tokens
- ⚠️ **TODO:** Encrypted image transmission

---

## 🤝 Contributing

1. Fork repository
2. Vytvoř feature branch
3. Commit změny
4. Push do branche
5. Otevři Pull Request

---

## 📝 License

MIT License - viz [LICENSE](LICENSE) soubor.

---

## 🔗 Related Projects

- [openflexure-cloud-backend](https://github.com/your-username/openflexure-cloud-backend) - Cloud backend
- [OpenFlexure Microscope](https://openflexure.org/) - Hardware dokumentace

---

## 📞 Support

- 🐛 **Issues:** [GitHub Issues](https://github.com/your-username/openflexure-edge-client/issues)
- 📧 **Email:** your-email@example.com
- 💬 **Discord:** [OpenFlexure Community](https://discord.gg/openflexure)

---

**Vytvořeno s ❤️ pro open-source mikroskopii**
