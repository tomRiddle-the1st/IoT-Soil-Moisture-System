import serial
import time
import csv
import json
from datetime import datetime

# -------------------------
# CONFIGURATION
# -------------------------
SERIAL_PORT = "/dev/ttyACM0"
BAUD_RATE = 9600

CSV_FILE = "garden_log.csv"
SETTINGS_FILE = "garden_settings.json"

# Crop profiles with optimal moisture ranges and watering requirements
CROP_PROFILES = {
    "houseplants": {
        "name": "House Plants",
        "optimal_min": 40,
        "optimal_max": 60,
        "critical_low": 30,
        "critical_high": 80,
        "water_rate": 0.5,  # liters per minute
    },
    "vegetables": {
        "name": "Vegetables (Tomatoes, Peppers, etc.)",
        "optimal_min": 60,
        "optimal_max": 80,
        "critical_low": 50,
        "critical_high": 90,
        "water_rate": 1.0,
    },
    "maize": {
        "name": "Maize/Corn",
        "optimal_min": 55,
        "optimal_max": 75,
        "critical_low": 45,
        "critical_high": 85,
        "water_rate": 1.5,
    },
    "lettuce": {
        "name": "Leafy Greens (Lettuce, Spinach)",
        "optimal_min": 65,
        "optimal_max": 80,
        "critical_low": 55,
        "critical_high": 90,
        "water_rate": 0.8,
    },
    "succulents": {
        "name": "Succulents & Cacti",
        "optimal_min": 20,
        "optimal_max": 40,
        "critical_low": 15,
        "critical_high": 60,
        "water_rate": 0.3,
    },
    "herbs": {
        "name": "Herbs (Basil, Parsley, etc.)",
        "optimal_min": 50,
        "optimal_max": 70,
        "critical_low": 40,
        "critical_high": 80,
        "water_rate": 0.6,
    }
}


# -------------------------
# HELPER FUNCTIONS
# -------------------------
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


def calculate_watering(moisture_percent, crop_profile):
    """Calculate watering needs based on crop profile."""
    if moisture_percent >= crop_profile["optimal_max"]:
        return 0, 0.0, "Optimal/High"
    elif moisture_percent >= crop_profile["optimal_min"]:
        return 0, 0.0, "Optimal"
    elif moisture_percent >= crop_profile["critical_low"]:
        # Light watering needed
        minutes = 3
        liters = minutes * crop_profile["water_rate"]
        return minutes, round(liters, 2), "Low - Need Water"
    else:
        # Heavy watering needed
        minutes = 6
        liters = minutes * crop_profile["water_rate"]
        return minutes, round(liters, 2), "Critical - Urgent Water"


def log_to_csv(timestamp, raw, percent, status, watering_minutes, watering_liters):
    """Append a row to CSV log file."""
    header_needed = False
    try:
        with open(CSV_FILE, "r"):
            pass
    except FileNotFoundError:
        header_needed = True

    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        if header_needed:
            writer.writerow(["Timestamp", "Raw", "Percent", "Status", "WateringMinutes", "WateringLiters"])
        writer.writerow([timestamp, raw, percent, status, watering_minutes, watering_liters])


def check_reminders(settings):
    """Check if fertilizer or pesticide reminders are due."""
    now = datetime.now()
    reminders = []
    
    # Check fertilizer
    if settings["last_fertilizer"]:
        last_fert = datetime.fromisoformat(settings["last_fertilizer"])
        days_since = (now - last_fert).days
        if days_since >= settings["fertilizer_interval"]:
            reminders.append(f"🌾 FERTILIZER DUE: Last applied {days_since} days ago")
    else:
        reminders.append("🌾 FERTILIZER: No application recorded yet")
    
    # Check pesticide
    if settings["last_pesticide"]:
        last_pest = datetime.fromisoformat(settings["last_pesticide"])
        days_since = (now - last_pest).days
        if days_since >= settings["pesticide_interval"]:
            reminders.append(f"🪲 PESTICIDE DUE: Last applied {days_since} days ago")
    else:
        reminders.append("🪲 PESTICIDE: No application recorded yet")
    
    return reminders


def print_status_banner(crop_name):
    """Print a nice status banner."""
    print("\n" + "="*70)
    print("🌱 SMART IoT GARDEN MONITORING SYSTEM".center(70))
    print(f"Current Crop: {crop_name}".center(70))
    print("="*70 + "\n")


# -------------------------
# MAIN LOOP
# -------------------------
def main():
    print_status_banner("Loading...")
    
    # Load settings
    settings = load_settings()
    crop_profile = CROP_PROFILES[settings["crop_type"]]
    
    print_status_banner(crop_profile["name"])
    print(f"📊 Optimal Range: {crop_profile['optimal_min']}-{crop_profile['optimal_max']}%")
    print(f"⚠️  Critical Low: <{crop_profile['critical_low']}%")
    print(f"💧 Water Rate: {crop_profile['water_rate']}L/min")
    print(f"\nConnecting to Arduino on {SERIAL_PORT}...")
    
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        time.sleep(2)
        print("✅ Connected successfully!\n")
    except Exception as e:
        print(f"❌ Error connecting to Arduino: {e}")
        print("Please check:")
        print("  - Arduino is connected")
        print("  - Correct port is specified")
        print("  - You have permission to access the port")
        return

    reading_count = 0
    last_reminder_check = datetime.now()

    while True:
        try:
            # Reload settings periodically (in case changed by web interface)
            if reading_count % 10 == 0:
                settings = load_settings()
                crop_profile = CROP_PROFILES[settings["crop_type"]]
            
            line = ser.readline().decode().strip()
            if not line:
                continue

            # Parse Arduino data
            try:
                parts = {}
                for item in line.split(","):
                    if ":" not in item:
                        continue
                    key, value = item.split(":", 1)
                    parts[key.strip()] = value.strip()

                # Validate data
                if not all(k in parts for k in ["Raw", "Percent", "Status"]):
                    continue

                raw = int(parts["Raw"])
                percent = int(parts["Percent"])
                arduino_status = parts["Status"]  # Original Arduino status
                
                # Calculate watering based on crop profile
                watering_minutes, watering_liters, status = calculate_watering(percent, crop_profile)

                # Log to CSV
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                log_to_csv(timestamp, raw, percent, status, watering_minutes, watering_liters)

                reading_count += 1

                # Print status with color coding
                print(f"\n{'='*70}")
                print(f"📅 {timestamp} | Reading #{reading_count}")
                print(f"{'='*70}")
                print(f"🌱 Crop: {crop_profile['name']}")
                print(f"📊 Raw Sensor: {raw} | Moisture: {percent}%")
                print(f"📈 Status: {status}")
                
                if watering_minutes > 0:
                    print(f"\n💧 WATERING RECOMMENDATION:")
                    print(f"   ⏱️  Duration: {watering_minutes} minutes")
                    print(f"   💦 Volume: {watering_liters} liters")
                    print(f"   🎯 Target: {crop_profile['optimal_min']}-{crop_profile['optimal_max']}%")
                    
                    if percent < crop_profile["critical_low"]:
                        print(f"\n   🚨 URGENT: Moisture critically low!")
                else:
                    print(f"\n✅ No watering needed - moisture in acceptable range")

                # Check reminders every 30 minutes
                if (datetime.now() - last_reminder_check).total_seconds() > 1800:
                    reminders = check_reminders(settings)
                    if reminders:
                        print(f"\n{'─'*70}")
                        print("📋 MAINTENANCE REMINDERS:")
                        for reminder in reminders:
                            print(f"   {reminder}")
                        print(f"{'─'*70}")
                    last_reminder_check = datetime.now()

            except Exception as e:
                # Skip malformed lines silently
                continue

            time.sleep(2)

        except KeyboardInterrupt:
            print("\n\n" + "="*70)
            print("🛑 Shutting down gracefully...".center(70))
            print("="*70)
            print(f"\nTotal readings captured: {reading_count}")
            print("💾 All data saved to:", CSV_FILE)
            print("Thank you for using Smart IoT Garden Monitor! 🌱\n")
            break
        except Exception as e:
            print(f"\n❌ Unexpected error: {e}")
            print("Attempting to reconnect in 5 seconds...")
            time.sleep(5)
            continue


if __name__ == "__main__":
    main()