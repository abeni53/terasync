// ═══════════════════════════════════════════════════════════════
//  TeraSync Sensor Device — ESP32 Firmware v3.1 (No WiFi)
//  Arduino IDE / PlatformIO  |  Board: ESP32 DevKit V1
// ═══════════════════════════════════════════════════════════════
//  Reads: pH (via ADS1115 ADC) + NPK (via RS485 Modbus)
//  Stores: Locally on SPIFFS flash — NO WiFi (rural Ethiopia)
//  Transfer: Agent reads OLED screen or downloads CSV via USB-C
//  Power: Solar panel (5V 1W) → TP4056 → LiPo 3.7V 1500mAh
//  Upload to ESP32 via Arduino IDE (select "ESP32 Dev Module")
// ═══════════════════════════════════════════════════════════════

// ── LIBRARIES (install via Arduino Library Manager) ──
#include <Wire.h>                // I2C for OLED + ADS1115
#include <Adafruit_ADS1X15.h>   // ADS1115 16-bit ADC (pH sensor)
#include <Adafruit_GFX.h>       // OLED graphics
#include <Adafruit_SSD1306.h>   // OLED driver
#include <ArduinoJson.h>        // JSON formatting (install via Library Manager)
#include <SPIFFS.h>             // Flash storage for local recording


// ═══════════════════════════════════════════════════════════════
//  CONFIGURATION — Edit these for your deployment!
// ═══════════════════════════════════════════════════════════════

// NO WiFi — rural Ethiopia lacks coverage.
// Agent reads values from OLED or downloads via USB-C serial.

// Farm & agent identification (set per device)
const int   FARM_ID  = 1;       // Which farm this device is at
const int   AGENT_ID = 1;       // Which field agent deployed it

// Auto-read interval (deep sleep duration between readings)
const int   AUTO_READ_MINUTES  = 30;   // Read every 30 min
const int   MAX_BUFFERED       = 200;  // Max local readings to store

// Battery monitoring
const float BATTERY_FULL       = 4.2;  // LiPo full voltage
const float BATTERY_EMPTY      = 3.3;  // LiPo empty voltage
const float BATTERY_LOW_WARN   = 3.5;  // Low battery warning


// ═══════════════════════════════════════════════════════════════
//  PIN DEFINITIONS
// ═══════════════════════════════════════════════════════════════
// REMOVED: DS18B20 (temperature from TeraSync API / satellite)
// REMOVED: ADS1115 CH1 moisture (moisture from TeraSync API / satellite)

#define RS485_RX       16    // UART2 RX ← MAX485 RO
#define RS485_TX       17    // UART2 TX → MAX485 DI
#define RS485_DIR       5    // MAX485 DE+RE direction control
#define BTN_PIN        12    // Single button: short=READ, long=DOWNLOAD
#define LED_RED        25    // Status LED — Error / Low battery
#define LED_GREEN      26    // Status LED — Ready / Success
#define LED_BLUE       27    // Status LED — Reading in progress
#define BATT_ADC       34    // Battery voltage (via voltage divider)
// Note: GPIO34 is input-only, perfect for ADC battery monitoring
// Voltage divider: BAT+ → 100kΩ → GPIO34 → 100kΩ → GND
// This gives half the battery voltage to GPIO34 (safe for 3.3V ADC)


// ═══════════════════════════════════════════════════════════════
//  OLED DISPLAY
// ═══════════════════════════════════════════════════════════════
#define SCREEN_WIDTH  128
#define SCREEN_HEIGHT  64
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);


// ═══════════════════════════════════════════════════════════════
//  SENSORS
// ═══════════════════════════════════════════════════════════════
Adafruit_ADS1115 ads;  // ADS1115 on default I2C address 0x48


// ═══════════════════════════════════════════════════════════════
//  DATA STRUCTURES
// ═══════════════════════════════════════════════════════════════
struct SoilReading {
    float ph;            // 0-14 (from pH probe via ADS1115 CH0)
    float nitrogen;      // mg/kg (from NPK RS485 sensor)
    float phosphorus;    // mg/kg (from NPK RS485 sensor)
    float potassium;     // mg/kg (from NPK RS485 sensor)
    float battery_pct;   // 0-100% (from voltage divider on GPIO34)
    bool  valid;         // true if reading was successful
    // Temperature & Moisture: NOT measured by device!
    // TeraSync server fills these from satellite data.
} reading;


// ═══════════════════════════════════════════════════════════════
//  NPK SENSOR (RS485 Modbus)
// ═══════════════════════════════════════════════════════════════
// Default Modbus address for JXBS-3001-NPK is 0x01
// Baud rate: 9600 (check your sensor's spec sheet)
const byte npk_request[] = {0x01, 0x03, 0x00, 0x1E, 0x00, 0x03, 0xE4, 0x0C};
//  Address 0x01, Function 0x03 (read), Start 0x001E, Count 3


// ═══════════════════════════════════════════════════════════════
//  STATE
// ═══════════════════════════════════════════════════════════════
unsigned long buttonPressStart = 0;
bool buttonWasPressed = false;
bool hasReading = false;
int  totalRecorded = 0;  // Count of readings stored in SPIFFS


// ═══════════════════════════════════════════════════════════════
//  SETUP
// ═══════════════════════════════════════════════════════════════
void setup() {
    Serial.begin(115200);
    Serial2.begin(9600, SERIAL_8N1, RS485_RX, RS485_TX);  // RS485

    // Pins
    pinMode(RS485_DIR, OUTPUT);
    digitalWrite(RS485_DIR, LOW);  // Start in receive mode
    pinMode(BTN_PIN, INPUT_PULLUP);
    pinMode(LED_RED, OUTPUT);
    pinMode(LED_GREEN, OUTPUT);
    pinMode(LED_BLUE, OUTPUT);

    // Initialize I2C
    Wire.begin(21, 22);  // SDA=21, SCL=22

    // OLED startup screen
    if (display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
        showSplash();
    }

    // ADS1115 (16-bit ADC for pH)
    ads.begin(0x48);
    ads.setGain(GAIN_ONE);  // ±4.096V range

    // SPIFFS for local recording
    if (!SPIFFS.begin(true)) {
        Serial.println("SPIFFS mount failed!");
    }

    // Count existing stored readings
    totalRecorded = countStoredReadings();

    // Read battery level
    reading.battery_pct = readBatteryPercent();

    setLED(0, 1, 0);  // Green = ready

    // Check if woken by timer (auto-read mode)
    esp_sleep_wakeup_cause_t wakeup = esp_sleep_get_wakeup_cause();
    if (wakeup == ESP_SLEEP_WAKEUP_TIMER) {
        Serial.println("Auto-read: woken by timer");
        autoReadAndStore();
        goToSleep();  // Go right back to sleep
        return;
    }

    // Manual wake — show ready screen
    displayStatus();

    Serial.println("TeraSync Sensor v3.1 initialized (No WiFi — local recording).");
    Serial.printf("Records stored: %d | Battery: %.0f%%\n",
                  totalRecorded, reading.battery_pct);
}


// ═══════════════════════════════════════════════════════════════
//  MAIN LOOP
// ═══════════════════════════════════════════════════════════════
void loop() {
    // ── Button handling (short press = READ, long press = DOWNLOAD via USB) ──
    if (digitalRead(BTN_PIN) == LOW) {
        if (!buttonWasPressed) {
            buttonPressStart = millis();
            buttonWasPressed = true;
        }
    } else {
        if (buttonWasPressed) {
            unsigned long pressDuration = millis() - buttonPressStart;
            buttonWasPressed = false;

            if (pressDuration > 2000) {
                // ── LONG PRESS (>2s) = DOWNLOAD all readings via USB serial ──
                handleDownload();
            } else if (pressDuration > 50) {
                // ── SHORT PRESS (50ms-2s) = READ sensors ──
                handleRead();
            }
        }
    }

    // Update battery level periodically
    static unsigned long lastBattCheck = 0;
    if (millis() - lastBattCheck > 60000) {  // Every minute
        reading.battery_pct = readBatteryPercent();
        lastBattCheck = millis();

        // Low battery warning
        if (reading.battery_pct < 15) {
            setLED(1, 0, 0);  // Red blink
            delay(200);
            setLED(0, 1, 0);
        }
    }

    // Auto-sleep after 10 minutes of manual inactivity
    static unsigned long lastActivity = millis();
    if (digitalRead(BTN_PIN) == LOW) lastActivity = millis();
    if (millis() - lastActivity > 600000) {
        displayMessage("Sleeping...\nAuto-read every 30m\nPress button to wake");
        delay(2000);
        goToSleep();
    }
}


// ═══════════════════════════════════════════════════════════════
//  BUTTON ACTIONS
// ═══════════════════════════════════════════════════════════════

void handleRead() {
    setLED(0, 0, 1);  // Blue = reading
    displayMessage("Reading sensors...\npH + NPK");

    readAllSensors();

    if (reading.valid) {
        hasReading = true;
        // Store reading locally in SPIFFS
        bufferReading();
        totalRecorded++;
        displayReading();
        setLED(0, 1, 0);  // Green = success
    } else {
        displayMessage("Sensor error!\nCheck connections");
        setLED(1, 0, 0);  // Red = error
        delay(2000);
        displayStatus();
        setLED(0, 1, 0);
    }
}

void handleDownload() {
    // Dump all stored readings via USB serial as CSV
    // Agent connects USB-C cable to laptop and opens serial monitor
    setLED(0, 0, 1);  // Blue = downloading

    if (!SPIFFS.exists("/buffer.jsonl")) {
        displayMessage("No stored readings\nto download!");
        Serial.println("NO DATA: buffer is empty.");
        delay(2000);
        displayStatus();
        setLED(0, 1, 0);
        return;
    }

    displayMessage("Downloading via\nUSB-C serial...\nOpen serial monitor!");

    File file = SPIFFS.open("/buffer.jsonl", FILE_READ);
    if (!file) {
        displayMessage("File open error!");
        delay(2000);
        displayStatus();
        return;
    }

    // Print CSV header
    Serial.println("=== TeraSync Data Download ===");
    Serial.println("farm_id,agent_id,ph,nitrogen,phosphorus,potassium,battery_pct,data_source");

    int count = 0;
    while (file.available()) {
        String line = file.readStringUntil('\n');
        line.trim();
        if (line.length() < 5) continue;

        // Parse JSON and output as CSV for easy import
        StaticJsonDocument<256> doc;
        if (deserializeJson(doc, line) == DeserializationOk) {
            Serial.printf("%d,%d,%.2f,%.0f,%.0f,%.0f,%.0f,%s\n",
                doc["farm_id"].as<int>(),
                doc["agent_id"].as<int>(),
                doc["ph"].as<float>(),
                doc["n"].as<float>(),
                doc["p"].as<float>(),
                doc["k"].as<float>(),
                doc["battery_pct"] | 0.0,
                "hybrid");
            count++;
        }
    }
    file.close();

    Serial.printf("=== %d readings downloaded ===\n", count);
    Serial.println("Copy the CSV above into TeraSync dashboard.");

    displayMessage(String("Downloaded!\n" + String(count) + " readings\nvia USB serial").c_str());
    setLED(0, 1, 0);  // Green = done
    delay(3000);

    // Ask to clear buffer (next short press after download clears it)
    displayMessage("Long press again\nto CLEAR stored data\nShort press = keep");
    
    // Wait for button
    unsigned long waitStart = millis();
    while (millis() - waitStart < 10000) {
        if (digitalRead(BTN_PIN) == LOW) {
            delay(50);
            unsigned long pressStart = millis();
            while (digitalRead(BTN_PIN) == LOW) delay(10);
            unsigned long dur = millis() - pressStart;
            
            if (dur > 2000) {
                // Long press — clear buffer
                SPIFFS.remove("/buffer.jsonl");
                totalRecorded = 0;
                displayMessage("Buffer cleared!\nReady for new\nreadings.");
                Serial.println("Buffer cleared.");
                delay(2000);
            }
            break;
        }
    }

    displayStatus();
}


// ═══════════════════════════════════════════════════════════════
//  AUTO-READ MODE (called when woken by timer)
// ═══════════════════════════════════════════════════════════════
void autoReadAndStore() {
    Serial.println("Auto-read: reading sensors...");

    readAllSensors();

    if (!reading.valid) {
        Serial.println("Auto-read: sensor error, going back to sleep");
        return;
    }

    // Store locally
    bufferReading();
    totalRecorded++;
    Serial.printf("Auto-read: stored locally (total: %d)\n", totalRecorded);

    // Print to serial (for USB debugging)
    printReadingJSON();
}


// ═══════════════════════════════════════════════════════════════
//  SENSOR READING FUNCTIONS
// ═══════════════════════════════════════════════════════════════

void readAllSensors() {
    reading.valid = true;

    // 1. Battery level
    reading.battery_pct = readBatteryPercent();

    // 2. pH (via ADS1115 channel 0)
    int16_t ph_raw = ads.readADC_SingleEnded(0);
    float ph_voltage = ph_raw * 0.000125;  // ADS1115 GAIN_ONE: 0.125mV/bit
    // pH calibration: adjust based on YOUR pH sensor!
    // Typical SEN0161: pH 7 = 2.5V, slope = -5.7 pH/V
    reading.ph = 7.0 + ((2.5 - ph_voltage) / 0.18);
    reading.ph = constrain(reading.ph, 0.0f, 14.0f);
    Serial.printf("pH: %.2f (voltage: %.3fV)\n", reading.ph, ph_voltage);

    // 3. NPK (via RS485 Modbus)
    readNPK();

    // Temperature & Moisture are NOT read here!
    // TeraSync server fills them from satellite data.
    Serial.println("Note: Temp & Moisture → server fills from satellite");
}

void readNPK() {
    // Send Modbus request to NPK sensor
    digitalWrite(RS485_DIR, HIGH);  // Transmit mode
    delay(10);
    Serial2.write(npk_request, sizeof(npk_request));
    Serial2.flush();
    delay(10);
    digitalWrite(RS485_DIR, LOW);   // Receive mode
    delay(200);

    // Read response (expected: 11 bytes)
    byte response[11];
    int idx = 0;
    unsigned long start = millis();
    while (millis() - start < 500 && idx < 11) {
        if (Serial2.available()) {
            response[idx++] = Serial2.read();
        }
    }

    if (idx >= 9 && response[0] == 0x01 && response[1] == 0x03) {
        // Parse: data starts at byte 3, each value is 2 bytes (big-endian)
        reading.nitrogen   = (response[3] << 8) | response[4];
        reading.phosphorus = (response[5] << 8) | response[6];
        reading.potassium  = (response[7] << 8) | response[8];
        Serial.printf("N: %.0f mg/kg, P: %.0f mg/kg, K: %.0f mg/kg\n",
                      reading.nitrogen, reading.phosphorus, reading.potassium);
    } else {
        Serial.printf("NPK read failed (got %d bytes)\n", idx);
        reading.valid = false;
        reading.nitrogen = -1;
        reading.phosphorus = -1;
        reading.potassium = -1;
    }
}


// ═══════════════════════════════════════════════════════════════
//  LOCAL STORAGE (SPIFFS flash — readings stored until USB download)
// ═══════════════════════════════════════════════════════════════

void bufferReading() {
    // Save reading to SPIFFS as a JSON line (local storage)
    File file = SPIFFS.open("/buffer.jsonl", FILE_APPEND);
    if (!file) {
        Serial.println("Failed to open buffer file!");
        return;
    }

    StaticJsonDocument<200> doc;
    doc["ph"] = reading.ph;
    doc["n"]  = reading.nitrogen;
    doc["p"]  = reading.phosphorus;
    doc["k"]  = reading.potassium;
    doc["battery_pct"] = reading.battery_pct;
    doc["farm_id"]  = FARM_ID;
    doc["agent_id"] = AGENT_ID;
    doc["data_source"] = "hybrid";

    String line;
    serializeJson(doc, line);
    file.println(line);
    file.close();

    Serial.printf("Stored reading locally (%d bytes, total: %d)\n", line.length(), totalRecorded);
}

int countStoredReadings() {
    if (!SPIFFS.exists("/buffer.jsonl")) return 0;

    File file = SPIFFS.open("/buffer.jsonl", FILE_READ);
    if (!file) return 0;

    int count = 0;
    while (file.available()) {
        String line = file.readStringUntil('\n');
        line.trim();
        if (line.length() >= 5) count++;
    }
    file.close();
    return count;
}


// ═══════════════════════════════════════════════════════════════
//  BATTERY MONITORING (Solar charge level)
// ═══════════════════════════════════════════════════════════════

float readBatteryPercent() {
    // Read battery voltage through voltage divider (100k/100k)
    // GPIO34 ADC: 12-bit (0-4095), 3.3V reference
    int raw = analogRead(BATT_ADC);
    float voltage = (raw / 4095.0) * 3.3 * 2.0;  // ×2 for voltage divider

    // Map voltage to percentage
    float pct = ((voltage - BATTERY_EMPTY) / (BATTERY_FULL - BATTERY_EMPTY)) * 100.0;
    pct = constrain(pct, 0.0f, 100.0f);

    Serial.printf("Battery: %.2fV → %.0f%%\n", voltage, pct);
    return pct;
}


// ═══════════════════════════════════════════════════════════════
//  DISPLAY FUNCTIONS
// ═══════════════════════════════════════════════════════════════

void showSplash() {
    display.clearDisplay();
    display.setTextSize(2);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(8, 5);
    display.println("TeraSync");
    display.setTextSize(1);
    display.setCursor(10, 27);
    display.println("pH + NPK Sensor v3.1");
    display.drawLine(0, 38, 128, 38, SSD1306_WHITE);
    display.setCursor(5, 42);
    display.println("Solar | Local | IP68");
    display.setCursor(5, 54);
    display.println("Initializing...");
    display.display();
}

void displayStatus() {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);

    // Header
    display.setCursor(0, 0);
    display.printf("TeraSync v3.1  R:%d", totalRecorded);

    display.drawLine(0, 10, 128, 10, SSD1306_WHITE);

    if (hasReading) {
        // Show last reading
        display.setCursor(0, 14);
        display.printf("pH:  %.2f", reading.ph);
        display.setCursor(0, 24);
        display.printf("N: %.0f  P: %.0f  K: %.0f",
                       reading.nitrogen, reading.phosphorus, reading.potassium);
    } else {
        display.setCursor(0, 14);
        display.println("Press button:");
        display.setCursor(0, 24);
        display.println("  Short = READ");
        display.setCursor(0, 34);
        display.println("  Long  = DOWNLOAD");
    }

    display.drawLine(0, 44, 128, 44, SSD1306_WHITE);

    // Battery & solar status
    display.setCursor(0, 48);
    display.printf("Batt: %.0f%%", reading.battery_pct);
    if (reading.battery_pct > 95) {
        display.print(" [FULL]");
    } else if (reading.battery_pct > 50) {
        display.print(" [Charging]");
    } else {
        display.print(" [LOW]");
    }

    display.setCursor(0, 58);
    display.println("Temp+Moist: via Server");

    display.display();
}

void displayReading() {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);

    // Header
    display.setCursor(0, 0);
    display.printf("TeraSync Reading R:%d", totalRecorded);
    display.drawLine(0, 10, 128, 10, SSD1306_WHITE);

    // Sensor values
    display.setCursor(0, 14);
    display.printf("pH:   %.2f", reading.ph);

    display.setCursor(0, 24);
    display.printf("N:    %.0f mg/kg", reading.nitrogen);

    display.setCursor(0, 34);
    display.printf("P:    %.0f mg/kg", reading.phosphorus);

    display.setCursor(0, 44);
    display.printf("K:    %.0f mg/kg", reading.potassium);

    display.drawLine(0, 53, 128, 53, SSD1306_WHITE);

    // Footer
    display.setCursor(0, 56);
    display.printf("Batt:%.0f%%  ", reading.battery_pct);
    display.print("Long=DOWNLOAD");

    display.display();
}

void displayMessage(const char* msg) {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(5, 20);

    // Handle multi-line messages (split on \n)
    String text(msg);
    int y = 20;
    int start = 0;
    for (int i = 0; i <= text.length(); i++) {
        if (i == text.length() || text.charAt(i) == '\n') {
            String line = text.substring(start, i);
            display.setCursor(5, y);
            display.println(line);
            y += 12;
            start = i + 1;
        }
    }
    display.display();
}


// ═══════════════════════════════════════════════════════════════
//  DEEP SLEEP (Solar-optimized)
// ═══════════════════════════════════════════════════════════════

void goToSleep() {
    Serial.printf("Going to deep sleep for %d minutes...\n", AUTO_READ_MINUTES);
    Serial.flush();

    // Turn off LEDs
    setLED(0, 0, 0);

    // Turn off OLED
    display.clearDisplay();
    display.display();
    display.ssd1306_command(SSD1306_DISPLAYOFF);

    // Configure wake sources:
    // 1. Timer — auto-read every N minutes
    esp_sleep_enable_timer_wakeup(AUTO_READ_MINUTES * 60ULL * 1000000ULL);
    // 2. Button — GPIO12 (external wake)
    esp_sleep_enable_ext0_wakeup(GPIO_NUM_12, 0);  // Wake on LOW

    // Enter deep sleep (~10µA — solar easily compensates)
    esp_deep_sleep_start();
}


// ═══════════════════════════════════════════════════════════════
//  OUTPUT FUNCTIONS (Serial / USB-C)
// ═══════════════════════════════════════════════════════════════

void printReadingJSON() {
    // JSON format for USB serial download / debugging
    Serial.println("--- TeraSync v3.1 Data Packet ---");
    Serial.printf("{\n");
    Serial.printf("  \"ph\": %.2f,\n", reading.ph);
    Serial.printf("  \"n\": %.0f,\n", reading.nitrogen);
    Serial.printf("  \"p\": %.0f,\n", reading.phosphorus);
    Serial.printf("  \"k\": %.0f,\n", reading.potassium);
    Serial.printf("  \"battery_pct\": %.0f,\n", reading.battery_pct);
    Serial.printf("  \"farm_id\": %d,\n", FARM_ID);
    Serial.printf("  \"stored_locally\": true,\n");
    Serial.printf("  \"data_source\": \"hybrid\",\n");
    Serial.printf("  \"note\": \"temp & moisture added by server from satellite\"\n");
    Serial.printf("}\n");
    Serial.println("---------------------------------");
}


// ═══════════════════════════════════════════════════════════════
//  UTILITY
// ═══════════════════════════════════════════════════════════════

void setLED(bool r, bool g, bool b) {
    digitalWrite(LED_RED, r);
    digitalWrite(LED_GREEN, g);
    digitalWrite(LED_BLUE, b);
}


// ═══════════════════════════════════════════════════════════════
//  NOTES FOR DEVELOPERS
// ═══════════════════════════════════════════════════════════════
//
//  DATA FLOW (NO WiFi — rural Ethiopia has no coverage):
//  1. Device reads pH + NPK from soil sensors every 30 min
//  2. Readings stored locally on SPIFFS flash memory
//  3. Agent visits farm, reads OLED or plugs USB-C cable
//  4. Long press button → dumps all readings as CSV via serial
//  5. Agent enters data into TeraSync Field Agent Dashboard
//  6. Server adds temperature & moisture from satellite data
//  7. Complete 6-param SensorReading saved in database
//
//  POWER:
//  - Solar panel (5V 1W) → TP4056 → LiPo 3.7V 1500mAh
//  - Deep sleep: ~10µA | Active: ~80mA (no WiFi = much less!)
//  - With 30min interval: ~0.4mAh per reading cycle
//  - Solar provides ~200mAh/day (Ethiopia sun) → huge surplus!
//  - Device can run indefinitely in the field
//
//  STORAGE:
//  - SPIFFS: 1MB partition → ~200+ readings before full
//  - Each reading: ~100 bytes JSON
//  - At 48 readings/day → ~4 days before agent must download
//  - Agent visits weekly: plenty of margin
//
//  REQUIRED LIBRARIES (install via Arduino Library Manager):
//  - Adafruit ADS1X15 (by Adafruit)
//  - Adafruit SSD1306 (by Adafruit)
//  - Adafruit GFX Library (by Adafruit)
//  - ArduinoJson (by Benoit Blanchon)
//  - ESP32 Board Package (by Espressif)
//
//  UPLOAD SETTINGS:
//  Board: ESP32 Dev Module
//  Upload Speed: 921600
//  Flash Size: 4MB (with SPIFFS 1MB)
//  Partition: Default 4MB with spiffs
//
// ═══════════════════════════════════════════════════════════════
