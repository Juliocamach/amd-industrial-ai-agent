# 🏭 AI-Driven Industrial Control Agent

An intelligent mechatronic control system that leverages the power of Large Language Models to perform real-time predictive maintenance and hardware control. Built for the AMD Hackathon.

## 📌 Project Overview
In industrial environments, undetected pressure drops can lead to critical system failures. This project replaces traditional PID controllers with an AI Agent running on the **AMD Developer Cloud**. The system monitors telemetry via MQTT and autonomously commands a pump to 100% PWM capacity when pressure drops below the critical 15.0 PSI threshold, maintaining a detailed audit log of the intervention.

## ⚙️ Architecture & Tech Stack
* **Hardware Edge:** ESP32 microcontroller reading analog pressure sensors and publishing telemetry.
* **Communication:** MQTT Protocol (HiveMQ broker).
* **AI Brain:** `Qwen2.5-7B-Instruct` deployed via vLLM on the **AMD Developer Cloud**.
* **Dashboard:** Streamlit (Python) for real-time visualization and incident logging.

## 🚀 How it Works
1. The ESP32 continuously sends pressure data to the `hackathon/bomba/sensores` MQTT topic.
2. The Python AI Agent (`agente_iot.py`) intercepts the data and queries the Qwen model on the AMD Cloud with strict mechatronic rules.
3. If pressure < 15.0 PSI, the system overrides to "Alert" mode, sending a 100% PWM signal to the pump.
4. The Streamlit Dashboard (`dashboard.py`) updates the live chart and logs the exact timestamp and duration of the autonomous intervention.

## 💻 Running the Project
1. Install dependencies:
        pip install -r requirements.txt

2. Start the AI Agent:
        python agente_iot.py

3. Launch the Monitor Dashboard:
        streamlit run dashboard.py

## 👨‍💻 Author
**Julio César Camacho Morales**
*Mechatronics Engineering Undergraduate, Escuela Superior Politécnica del Litoral (ESPOL)*