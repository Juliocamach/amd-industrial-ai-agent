import paho.mqtt.client as mqtt
from openai import OpenAI
import json
import time
import os
import tempfile

# Define a common and safe path for both scripts
log_path = os.path.join(tempfile.gettempdir(), "event_history.json")
dash_path = os.path.join(tempfile.gettempdir(), "dashboard_data.json")

# ==========================================
# 1. AI BRAIN CONFIGURATION (AMD vLLM)
# ==========================================
ai_client = OpenAI(
    api_key="YOUR_API_KEY_HERE",
    base_url="http://129.212.184.27:8000/v1" 
)

system_prompt = """
You are an industrial controller. Your goal is to stabilize system pressure at 15.0 PSI using a proportional approach.
- If pressure is >= 15.0 PSI: state is "Normal", power_pwm is 0.
- If pressure is between 14.1 and 14.9 PSI: state is "Alert", power_pwm must be between 30 and 55.
- If pressure is between 13.0 and 14.0 PSI: state is "Alert", power_pwm must be between 56 and 85.
- If pressure is below 13.0 PSI: state is "Alert", power_pwm must be 100.
Respond ONLY in JSON format: {"state": "Alert", "power_pwm": 45}
"""

# ==========================================
# 2. CONTROL LOGIC
# ==========================================
def on_connect(client, userdata, flags, rc):
    print("✅ Connected to MQTT broker.")
    client.subscribe("hackathon/bomba/sensores")

# Global variables to track pump state
pump_active = False
pump_start_time = None

def on_message(client, userdata, msg):
    global pump_active, pump_start_time
    
    try:
        raw_data = msg.payload.decode()
        current_pressure = json.loads(raw_data)["presion_psi"]
        now = time.strftime("%Y-%m-%d %H:%M:%S")

        # REQUEST DECISION FROM AMD CLOUD
        response = ai_client.chat.completions.create(
            model="Qwen/Qwen2.5-7B-Instruct",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Current system pressure: {current_pressure} PSI. Determine required PWM."}
            ],
            response_format={ "type": "json_object" }
        )
        
        # Parse AI Decision
        ai_decision = json.loads(response.choices[0].message.content)
        final_power = ai_decision.get("power_pwm", 0)
        current_state = ai_decision.get("state", "Normal")

        # LOGIC: TRACK PUMP USAGE
        if final_power > 0:
            # DETECT USAGE START
            if not pump_active:
                pump_active = True
                pump_start_time = now
                print(f"🚀 Pump started at {pump_start_time}")
        else:
            # DETECT USAGE END
            if pump_active:
                pump_active = False
                end_time = now
                # Create log entry
                new_incident = {
                    "time": f"{pump_start_time}",
                    "pressure": f"Finished at {end_time.split(' ')[1]}",
                    "analysis": f"Auxiliary pump cycle completed. Closing pressure: {current_pressure} PSI."
                }
                
                # Save to event_history.json
                try:
                    with open(log_path, "r") as f:
                        history = json.load(f)
                except:
                    history = []
                
                history.insert(0, new_incident)
                with open(log_path, "w") as f:
                    json.dump(history[:10], f) # Keep last 10 records
                
                print(f"✅ Pump usage recorded in log.")

        # Hardware Control & Dashboard Update
        client.publish("hackathon/bomba/control", f"PWM:{final_power}")
        
        with open(dash_path, "w") as f:
            json.dump({
                "pressure": current_pressure, 
                "state": current_state, 
                "action": f"Pump at {final_power}%"
            }, f)

    except Exception as e:
        print(f"❌ Error: {e}")

# ==========================================
# 3. INITIALIZATION
# ==========================================
mqtt_client = mqtt.Client()
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message

print(f"🚀 Starting Agent. Logs at: {log_path}")
mqtt_client.connect("broker.hivemq.com", 1883, 60)
mqtt_client.loop_forever()