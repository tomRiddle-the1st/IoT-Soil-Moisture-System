from flask import Flask, render_template, jsonify, request
import pandas as pd
from datetime import datetime, timedelta
import json
import numpy as np
import threading
import serial
import time
import csv

app = Flask(__name__)

CSV_FILE = "garden_log.csv"
SETTINGS_FILE = "garden_settings.json"

# Arduino Configuration
SERIAL_PORT = "/dev/ttyACM0"
BAUD_RATE = 9600

# Crop profiles with optimal moisture ranges and watering requirements
CROP_PROFILES = {
    "houseplants": {
        "name": "House Plants",
        "optimal_min": 40,
        "optimal_max": 60,
        "critical_low": 30,
        "critical_high": 80,
        "water_rate": 0.5,
        "description": "Indoor decorative plants requiring moderate moisture"
    },
    "vegetables": {
        "name": "Vegetables (Tomatoes, Peppers, etc.)",
        "optimal_min": 60,
        "optimal_max": 80,
        "critical_low": 50,
        "critical_high": 90,
        "water_rate": 1.0,
        "description": "Garden vegetables requiring consistent moisture"
    },
    "maize": {
        "name": "Maize/Corn",
        "optimal_min": 55,
        "optimal_max": 75,
        "critical_low": 45,
        "critical_high": 85,
        "water_rate": 1.5,
        "description": "Field crop requiring deep watering"
    },
    "lettuce": {
        "name": "Leafy Greens (Lettuce, Spinach)",
        "optimal_min": 65,
        "optimal_max": 80,
        "critical_low": 55,
        "critical_high": 90,
        "water_rate": 0.8,
        "description": "Shallow-rooted crops needing frequent light watering"
    },
    "succulents": {
        "name": "Succulents & Cacti",
        "optimal_min": 20,
        "optimal_max": 40,
        "critical_low": 15,
        "critical_high": 60,
        "water_rate": 0.3,
        "description": "Drought-tolerant plants requiring minimal water"
    },
    "herbs": {
        "name": "Herbs (Basil, Parsley, etc.)",
        "optimal_min": 50,
        "optimal_max": 70,
        "critical_low": 40,
        "critical_high": 80,
        "water_rate": 0.6,
        "description": "Aromatic plants preferring moderate moisture"
    }
}


def arduino_data_collector():
    """Background thread that continuously reads from Arduino and logs data."""
    print("\n" + "="*70)
    print("🌱 ARDUINO DATA COLLECTOR STARTING".center(70))
    print("="*70 + "\n")
    
    reading_count = 0
    last_reminder_check = datetime.now()
    
    while True:
        try:
            settings = load_settings()
            crop_profile = CROP_PROFILES[settings["crop_type"]]
            
            print(f"📡 Connecting to Arduino on {SERIAL_PORT}...")
            ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            time.sleep(2)
            print("✅ Arduino connected successfully!\n")
            
            while True:
                try:
                    if reading_count % 10 == 0:
                        settings = load_settings()
                        crop_profile = CROP_PROFILES[settings["crop_type"]]
                    
                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    if not line:
                        continue

                    # Parse Arduino data
                    parts = {}
                    for item in line.split(","):
                        if ":" not in item:
                            continue
                        key, value = item.split(":", 1)
                        parts[key.strip()] = value.strip()

                    if not all(k in parts for k in ["Raw", "Percent", "Status"]):
                        continue

                    raw = int(parts["Raw"])
                    percent = int(parts["Percent"])
                    
                    watering_minutes, watering_liters, status = calculate_watering(percent, crop_profile)

                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    log_to_csv(timestamp, raw, percent, status, watering_minutes, watering_liters)

                    reading_count += 1

                    print(f"\n{'='*70}")
                    print(f"📅 {timestamp} | Reading #{reading_count}")
                    print(f"{'='*70}")
                    print(f"🌱 Crop: {crop_profile['name']}")
                    print(f"📊 Raw: {raw} | Moisture: {percent}%")
                    print(f"📈 Status: {status}")
                    
                    if watering_minutes > 0:
                        print(f"\n💧 WATERING: {watering_minutes} min (~{watering_liters}L)")
                        if percent < crop_profile["critical_low"]:
                            print(f"   🚨 URGENT: Moisture critically low!")
                    else:
                        print(f"✅ No watering needed")

                    if (datetime.now() - last_reminder_check).total_seconds() > 1800:
                        reminders = check_reminders(settings)
                        if reminders:
                            print(f"\n{'─'*70}")
                            print("📋 MAINTENANCE REMINDERS:")
                            for reminder in reminders:
                                print(f"   {reminder}")
                            print(f"{'─'*70}")
                        last_reminder_check = datetime.now()

                    time.sleep(2)

                except Exception as e:
                    continue
                    
        except serial.SerialException as e:
            print(f"\n❌ Arduino connection error: {e}")
            print("🔄 Retrying in 10 seconds...")
            time.sleep(10)
        except Exception as e:
            print(f"\n❌ Unexpected error: {e}")
            print("🔄 Retrying in 10 seconds...")
            time.sleep(10)


def log_to_csv(timestamp, raw, percent, status, watering_minutes, watering_liters):
    """Append a row to CSV log file with proper sanitization."""
    header_needed = False
    try:
        with open(CSV_FILE, "r"):
            pass
    except FileNotFoundError:
        header_needed = True

    # Sanitize status to remove any commas or special characters
    status = str(status).replace(',', ' ').replace('\n', ' ').replace('\r', ' ').strip()

    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        if header_needed:
            writer.writerow(["Timestamp", "Raw", "Percent", "Status", "WateringMinutes", "WateringLiters"])
        writer.writerow([timestamp, raw, percent, status, watering_minutes, watering_liters])


def check_reminders(settings):
    """Check if fertilizer or pesticide reminders are due."""
    now = datetime.now()
    reminders = []
    
    if settings["last_fertilizer"]:
        last_fert = datetime.fromisoformat(settings["last_fertilizer"])
        days_since = (now - last_fert).days
        if days_since >= settings["fertilizer_interval"]:
            reminders.append(f"🌾 FERTILIZER DUE: Last applied {days_since} days ago")
    
    if settings["last_pesticide"]:
        last_pest = datetime.fromisoformat(settings["last_pesticide"])
        days_since = (now - last_pest).days
        if days_since >= settings["pesticide_interval"]:
            reminders.append(f"🪲 PESTICIDE DUE: Last applied {days_since} days ago")
    
    return reminders


def load_settings():
    """Load user settings for crop type and preferences."""
    try:
        with open(SETTINGS_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        default_settings = {
            "crop_type": "houseplants",
            "fertilizer_interval": 14,
            "pesticide_interval": 30,
            "last_fertilizer": None,
            "last_pesticide": None
        }
        save_settings(default_settings)
        return default_settings


def save_settings(settings):
    """Save user settings."""
    with open(SETTINGS_FILE, 'w') as f:
        json.dump(settings, f, indent=2)


def load_data():
    """Load and preprocess garden log CSV with error handling."""
    try:
        # Try reading with error handling
        df = pd.read_csv(CSV_FILE, on_bad_lines='skip', encoding='utf-8')
        df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce')
        
        # Remove rows with invalid timestamps
        df = df.dropna(subset=['Timestamp'])
        
        # Ensure numeric columns are properly typed
        df['Raw'] = pd.to_numeric(df['Raw'], errors='coerce')
        df['Percent'] = pd.to_numeric(df['Percent'], errors='coerce')
        df['WateringMinutes'] = pd.to_numeric(df['WateringMinutes'], errors='coerce').fillna(0)
        df['WateringLiters'] = pd.to_numeric(df['WateringLiters'], errors='coerce').fillna(0)
        
        # Remove any rows with NaN values in critical columns
        df = df.dropna(subset=['Raw', 'Percent'])
        
        return df
        
    except FileNotFoundError:
        return pd.DataFrame(columns=["Timestamp", "Raw", "Percent", "Status", "WateringMinutes", "WateringLiters"])
    except Exception as e:
        print(f"Error loading CSV: {e}")
        print("Creating backup and starting fresh...")
        
        # Backup corrupted file
        try:
            import shutil
            backup_name = f"{CSV_FILE}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy(CSV_FILE, backup_name)
            print(f"Corrupted file backed up to: {backup_name}")
        except:
            pass
        
        return pd.DataFrame(columns=["Timestamp", "Raw", "Percent", "Status", "WateringMinutes", "WateringLiters"])


def calculate_watering(moisture_percent, crop_profile):
    """Calculate watering needs based on crop profile."""
    if moisture_percent >= crop_profile["optimal_max"]:
        return 0, 0, "optimal"
    elif moisture_percent >= crop_profile["optimal_min"]:
        return 0, 0, "optimal"
    elif moisture_percent >= crop_profile["critical_low"]:
        minutes = 3
        liters = minutes * crop_profile["water_rate"]
        return minutes, round(liters, 2), "low"
    else:
        minutes = 6
        liters = minutes * crop_profile["water_rate"]
        return minutes, round(liters, 2), "critical"


def generate_alerts(df, settings):
    """Generate current alerts based on last readings and crop profile."""
    alerts = []
    if df.empty:
        return [{"message": "No data available yet. System waiting for sensor readings.", "type": "info", "priority": 1}]

    crop_profile = CROP_PROFILES[settings["crop_type"]]
    last_row = df.iloc[-1]
    moisture = int(last_row['Percent'])
    
    if moisture < crop_profile["critical_low"]:
        minutes, liters, _ = calculate_watering(moisture, crop_profile)
        alerts.append({
            "message": f"🚨 CRITICAL: Soil moisture at {moisture}%! Immediate watering required.",
            "detail": f"Turn pump ON for {minutes} minutes (~{liters}L) to reach optimal range ({crop_profile['optimal_min']}-{crop_profile['optimal_max']}%)",
            "type": "critical",
            "priority": 1
        })
    elif moisture < crop_profile["optimal_min"]:
        minutes, liters, _ = calculate_watering(moisture, crop_profile)
        alerts.append({
            "message": f"⚠️ Low moisture detected: {moisture}%",
            "detail": f"Recommended: Water for {minutes} minutes (~{liters}L)",
            "type": "warning",
            "priority": 2
        })
    elif moisture > crop_profile["critical_high"]:
        alerts.append({
            "message": f"💧 Moisture level very high: {moisture}%",
            "detail": f"Risk of overwatering for {crop_profile['name']}. Ensure proper drainage.",
            "type": "warning",
            "priority": 2
        })
    elif moisture > crop_profile["optimal_max"]:
        alerts.append({
            "message": f"✓ Moisture slightly elevated: {moisture}%",
            "detail": "No action needed, monitoring continues.",
            "type": "info",
            "priority": 3
        })
    else:
        alerts.append({
            "message": f"✅ Optimal moisture level: {moisture}%",
            "detail": f"Perfect range for {crop_profile['name']}",
            "type": "success",
            "priority": 4
        })

    now = datetime.now()
    if settings["last_fertilizer"]:
        last_fert = datetime.fromisoformat(settings["last_fertilizer"])
        days_since = (now - last_fert).days
        if days_since >= settings["fertilizer_interval"]:
            alerts.append({
                "message": f"🌾 Fertilizer Application Due",
                "detail": f"Last applied {days_since} days ago. Apply fertilizer today.",
                "type": "reminder",
                "priority": 2
            })
        elif days_since >= settings["fertilizer_interval"] - 2:
            alerts.append({
                "message": f"🌾 Fertilizer Due Soon",
                "detail": f"Apply fertilizer in {settings['fertilizer_interval'] - days_since} days",
                "type": "info",
                "priority": 3
            })
    else:
        alerts.append({
            "message": "🌾 Fertilizer Schedule Not Set",
            "detail": "Mark when you apply fertilizer to track schedule",
            "type": "reminder",
            "priority": 2
        })

    if settings["last_pesticide"]:
        last_pest = datetime.fromisoformat(settings["last_pesticide"])
        days_since = (now - last_pest).days
        if days_since >= settings["pesticide_interval"]:
            alerts.append({
                "message": f"🪲 Pesticide Application Due",
                "detail": f"Last applied {days_since} days ago. Inspect plants and apply if needed.",
                "type": "reminder",
                "priority": 2
            })
        elif days_since >= settings["pesticide_interval"] - 3:
            alerts.append({
                "message": f"🪲 Pesticide Due Soon",
                "detail": f"Apply pesticide in {settings['pesticide_interval'] - days_since} days",
                "type": "info",
                "priority": 3
            })
    else:
        alerts.append({
            "message": "🪲 Pesticide Schedule Not Set",
            "detail": "Mark when you apply pesticide to track schedule",
            "type": "reminder",
            "priority": 2
        })

    alerts.sort(key=lambda x: x["priority"])
    return alerts


def calculate_statistics(df, settings):
    """Calculate various statistics for the dashboard."""
    if df.empty:
        return {}
    
    crop_profile = CROP_PROFILES[settings["crop_type"]]
    
    last_24h = df[df['Timestamp'] >= datetime.now() - timedelta(hours=24)]
    last_7d = df[df['Timestamp'] >= datetime.now() - timedelta(days=7)]
    
    stats = {
        "current_moisture": int(df.iloc[-1]['Percent']),
        "avg_moisture_24h": round(float(last_24h['Percent'].mean()), 1) if not last_24h.empty else 0,
        "avg_moisture_7d": round(float(last_7d['Percent'].mean()), 1) if not last_7d.empty else 0,
        "total_water_24h": round(float(last_24h['WateringLiters'].sum()), 2) if 'WateringLiters' in last_24h.columns else 0,
        "total_water_7d": round(float(last_7d['WateringLiters'].sum()), 2) if 'WateringLiters' in last_7d.columns else 0,
        "readings_24h": int(len(last_24h)),
        "readings_7d": int(len(last_7d)),
        "optimal_readings_percent": round(float((df['Percent'].between(crop_profile["optimal_min"], crop_profile["optimal_max"]).sum() / len(df) * 100)), 1),
        "crop_name": crop_profile["name"],
        "optimal_range": f"{crop_profile['optimal_min']}-{crop_profile['optimal_max']}%"
    }
    
    return stats


@app.route("/")
def index():
    return render_template("index.html", crop_profiles=CROP_PROFILES)


@app.route("/api/data")
def get_data():
    """API endpoint to fetch dashboard data."""
    df = load_data()
    settings = load_settings()
    
    chart_data = {}
    
    if not df.empty:
        recent_df = df.tail(100)
        crop_profile = CROP_PROFILES[settings["crop_type"]]
        
        chart_data['moisture'] = {
            'timestamps': recent_df['Timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist(),
            'values': [int(x) for x in recent_df['Percent'].tolist()],
            'optimal_min': crop_profile['optimal_min'],
            'optimal_max': crop_profile['optimal_max']
        }
        
        watering_df = df[df['WateringMinutes'] > 0].tail(50)
        chart_data['watering'] = {
            'timestamps': watering_df['Timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist(),
            'minutes': [int(x) for x in watering_df['WateringMinutes'].tolist()],
            'liters': [float(x) for x in watering_df['WateringLiters'].tolist()] if 'WateringLiters' in watering_df.columns else []
        }
        
        last_7d = df[df['Timestamp'] >= datetime.now() - timedelta(days=7)]
        if 'WateringLiters' in last_7d.columns:
            daily_usage = last_7d.groupby(last_7d['Timestamp'].dt.date)['WateringLiters'].sum()
            chart_data['daily_usage'] = {
                'dates': [str(d) for d in daily_usage.index],
                'liters': [float(x) for x in daily_usage.tolist()]
            }
        
        chart_data['distribution'] = {
            'critical_low': int(len(df[df['Percent'] < crop_profile['critical_low']])),
            'low': int(len(df[df['Percent'].between(crop_profile['critical_low'], crop_profile['optimal_min'], inclusive='left')])),
            'optimal': int(len(df[df['Percent'].between(crop_profile['optimal_min'], crop_profile['optimal_max'])])),
            'high': int(len(df[df['Percent'].between(crop_profile['optimal_max'], crop_profile['critical_high'], inclusive='left')])),
            'critical_high': int(len(df[df['Percent'] >= crop_profile['critical_high']]))
        }
    
    latest = []
    if not df.empty:
        for _, row in df.tail(15).iterrows():
            record = {
                'Timestamp': row['Timestamp'].strftime('%Y-%m-%d %H:%M:%S'),
                'Raw': int(row['Raw']),
                'Percent': int(row['Percent']),
                'Status': str(row['Status']),
                'WateringMinutes': int(row.get('WateringMinutes', 0)),
                'WateringLiters': float(row.get('WateringLiters', 0))
            }
            latest.append(record)
    
    response_data = {
        'alerts': generate_alerts(df, settings),
        'statistics': calculate_statistics(df, settings),
        'charts': chart_data,
        'latest_readings': latest,
        'settings': settings,
        'crop_profile': CROP_PROFILES[settings["crop_type"]]
    }
    
    return jsonify(response_data)


@app.route("/api/settings", methods=['POST'])
def update_settings():
    """Update system settings."""
    settings = load_settings()
    data = request.json
    
    if 'crop_type' in data and data['crop_type'] in CROP_PROFILES:
        settings['crop_type'] = data['crop_type']
    
    if 'fertilizer_applied' in data and data['fertilizer_applied']:
        settings['last_fertilizer'] = datetime.now().isoformat()
    
    if 'pesticide_applied' in data and data['pesticide_applied']:
        settings['last_pesticide'] = datetime.now().isoformat()
    
    save_settings(settings)
    return jsonify({"success": True, "settings": settings})


def start_arduino_thread():
    """Start the Arduino data collection in a background thread."""
    thread = threading.Thread(target=arduino_data_collector, daemon=True)
    thread.start()
    print("\n✅ Arduino data collector thread started!\n")


if __name__ == "__main__":
    start_arduino_thread()
    
    print("\n" + "="*70)
    print("🌍 STARTING FLASK WEB SERVER".center(70))
    print("="*70 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=True, use_reloader=False)