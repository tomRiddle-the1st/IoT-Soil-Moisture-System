# 🚀 Quick Start Guide
## Smart IoT Garden Monitoring System

---

## ⚡ 5-Minute Setup

### Prerequisites Checklist

- [ ] Arduino board (Uno/Nano)
- [ ] Soil moisture sensor
- [ ] Raspberry Pi (3B+ or newer)
- [ ] USB cable (Arduino to Pi)
- [ ] MicroSD card with Raspberry Pi OS
- [ ] Power supplies for both devices

---

## 📋 Step-by-Step Installation

### Step 1: Hardware Assembly (5 minutes)

```
1. Connect soil moisture sensor to Arduino:
   ┌─────────────┐
   │   Arduino   │
   ├─────────────┤
   │ 5V  ←──── VCC (Red wire)
   │ GND ←──── GND (Black wire)
   │ A0  ←──── A0  (Yellow wire)
   └─────────────┘

2. Connect Arduino to Raspberry Pi via USB cable

3. Insert sensor into soil (don't submerge electronics!)
```

### Step 2: Arduino Setup (10 minutes)

```cpp
1. Open Arduino IDE on your computer
2. Copy the Arduino_SoilMoisture.ino code
3. Select: Tools → Board → Arduino Uno (or your board)
4. Select: Tools → Port → (your Arduino port)
5. Click Upload button
6. Open Serial Monitor (Tools → Serial Monitor)
7. Verify you see readings like:
   "Raw: 350, Percent: 45, Status: Dry"
```

**Calibration (Optional but Recommended):**
```
1. Note the "Raw" value with sensor in AIR (dry value)
2. Note the "Raw" value with sensor in WATER (wet value)
3. Update DRY_VALUE and WET_VALUE in Arduino code
4. Re-upload sketch
```

### Step 3: Raspberry Pi Setup (15 minutes)

```bash
# 1. Connect to your Raspberry Pi (via SSH or directly)
ssh pi@raspberrypi.local
# Default password: raspberry

# 2. Update system
sudo apt update && sudo apt upgrade -y

# 3. Install Python packages
sudo apt install python3-pip python3-venv -y

# 4. Create project directory
mkdir ~/smart_garden && cd ~/smart_garden

# 5. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 6. Install required libraries
pip install flask pandas pyserial

# 7. Create templates directory
mkdir templates
```

### Step 4: Copy Project Files (5 minutes)

**Option A: Manual Copy (Recommended for Beginners)**

1. Create `app.py` - copy Flask application code
2. Create `InterpretArduino.py` - copy Arduino interpreter code
3. Create `templates/index.html` - copy dashboard HTML
4. Save all files in `~/smart_garden/`

**Option B: Using SCP (If files are on another computer)**

```bash
# From your computer, copy files to Pi
scp app.py pi@raspberrypi.local:~/smart_garden/
scp InterpretArduino.py pi@raspberrypi.local:~/smart_garden/
scp index.html pi@raspberrypi.local:~/smart_garden/templates/
```

### Step 5: Configure Serial Port (2 minutes)

```bash
# Find Arduino port
ls /dev/tty*

# Look for: /dev/ttyACM0 or /dev/ttyUSB0

# Grant permissions
sudo chmod 666 /dev/ttyACM0

# Edit InterpretArduino.py if port is different:
# nano InterpretArduino.py
# Change: SERIAL_PORT = "/dev/ttyACM0"
```

### Step 6: Start the System (1 minute)

**Terminal 1: Start Data Logger**

```bash
cd ~/smart_garden
source venv/bin/activate
python InterpretArduino.py
```

You should see:
```
🌱 SMART IoT GARDEN MONITORING SYSTEM
Current Crop: House Plants
✅ Connected successfully!
```

**Terminal 2: Start Web Server**

```bash
# Open new terminal (or SSH session)
cd ~/smart_garden
source venv/bin/activate
python app.py
```

You should see:
```
 * Running on http://0.0.0.0:5000
```

### Step 7: Access Dashboard (30 seconds)

Open web browser and go to:

```
http://raspberrypi.local:5000
or
http://192.168.1.XXX:5000  (your Pi's IP address)
```

---

## 🎯 First-Time Configuration

### 1. Select Your Crop

- Click the "Crop Type" dropdown in header
- Choose your plant type
- System automatically adjusts moisture targets

### 2. Wait for Initial Data

- First readings appear in 2-10 seconds
- Charts populate after 5-10 readings
- Statistics update continuously

### 3. Set Maintenance Baseline

- Click "Mark Fertilizer Applied" (if recently fertilized)
- Click "Mark Pesticide Applied" (if recently applied)
- This starts your reminder schedules

---

## ✅ Verification Checklist

Test each component:

- [ ] Arduino LED blinks every 2 seconds
- [ ] Serial monitor shows moisture readings
- [ ] InterpretArduino.py displays formatted output
- [ ] CSV file created: `garden_log.csv`
- [ ] Web server runs without errors
- [ ] Dashboard loads in browser
- [ ] Statistics cards show data
- [ ] Charts render properly
- [ ] Alerts appear based on moisture
- [ ] Crop selector works
- [ ] Refresh button updates data

---

## 🔧 Common Issues & Fixes

### Arduino Not Found

```bash
# Check USB connection
lsusb

# Should see: "Arduino" or "CH340" or "FTDI"

# If not found:
# - Try different USB port
# - Check cable (must be data cable, not charge-only)
# - Restart Arduino (unplug/replug)
```

### Permission Denied on Serial Port

```bash
# Add user to dialout group
sudo usermod -a -G dialout $USER

# Logout and login again, OR:
sudo chmod 666 /dev/ttyACM0
```

### No Data in Dashboard

```bash
# Check if CSV file exists and has data
cat garden_log.csv

# If empty, check InterpretArduino.py is running
ps aux | grep InterpretArduino

# Check Arduino serial output
cat /dev/ttyACM0
```

### Flask Won't Start

```bash
# Check if port 5000 is already in use
sudo netstat -tlnp | grep 5000

# If in use, kill process or change port in app.py:
# app.run(host="0.0.0.0", port=5001, debug=True)
```

### Charts Not Showing

```bash
# Check browser console (F12) for errors
# Ensure Plotly.js loads:
# Network tab should show plotly-2.26.0.min.js loaded

# If blocked, check Pi internet connection
ping 8.8.8.8
```

---

## 🎓 Testing the System

### Manual Tests

**Test 1: Sensor Response**
```
1. Touch sensor probes with wet finger
2. Watch moisture % increase in terminal
3. Remove finger, % should decrease
```

**Test 2: Watering Alert**
```
1. Lift sensor out of soil (dry reading)
2. Check dashboard for critical alert
3. Verify watering recommendation appears
```

**Test 3: Crop Change**
```
1. Note current moisture status
2. Change crop type in dropdown
3. Verify optimal ranges update
4. Check alerts adjust for new crop
```

**Test 4: Data Persistence**
```
1. Stop both Python scripts (Ctrl+C)
2. Check CSV file has data: cat garden_log.csv
3. Restart scripts
4. Verify old data still shows in dashboard
```

---

## 📊 Understanding Your First Readings

### Normal Behavior

- **Raw values**: 200-600 (sensor dependent)
- **Moisture %**: 0-100%
- **Reading interval**: Every 2 seconds
- **Initial charts**: Need 5-10 points to render

### Interpreting Alerts

| Alert Color | Meaning | Action |
|------------|---------|--------|
| 🔴 Red | Critical - urgent action | Water immediately |
| 🟠 Orange | Warning - action soon | Plan to water |
| 🔵 Blue | Info - FYI only | Monitor |
| 🟢 Green | Success - all good | No action needed |
| 🟣 Purple | Reminder - maintenance | Check schedule |

---

## 🚀 Next Steps

### After 24 Hours

- Review daily water usage chart
- Check moisture trend patterns
- Adjust watering schedule if needed
- Verify crop profile is appropriate

### After 1 Week

- Analyze optimal readings percentage
- Review 7-day statistics
- Check fertilizer reminder timing
- Consider sensor placement optimization

### Optimization

1. **Fine-tune watering**: Adjust amounts based on results
2. **Calibrate sensor**: Update dry/wet values for accuracy
3. **Customize schedules**: Adjust fertilizer/pesticide intervals
4. **Add automation**: Connect relay for automatic watering

---

## 📱 Mobile Access

Access from phone/tablet:

```
1. Find Pi IP address: hostname -I
2. On mobile browser, go to: http://192.168.1.XXX:5000
3. Bookmark for quick access
4. Dashboard is fully responsive
```

---

## 💾 Backup Your Data

```bash
# Manual backup
cp garden_log.csv garden_log_backup_$(date +%Y%m%d).csv

# Or automate with cron:
crontab -e

# Add this line (backs up daily at midnight):
0 0 * * * cp ~/smart_garden/garden_log.csv ~/backups/garden_log_$(date +\%Y\%m\%d).csv
```

---

## 🎉 Success Indicators

You'll know it's working when:

✅ Terminal shows continuous moisture readings  
✅ Dashboard displays current statistics  
✅ Charts update with each refresh  
✅ Alerts change based on moisture levels  
✅ CSV file grows with each reading  
✅ Crop changes affect recommendations  

---

## 📞 Getting Help

If stuck after following this guide:

1. **Check error messages** - they're usually helpful
2. **Review troubleshooting** section in README.md
3. **Verify each component** individually
4. **Check connections** - 90% of issues are hardware
5. **Restart everything** - sometimes that's all it takes

---

---

**Ready to grow smarter! 🌱**

For detailed documentation, see `README.md`