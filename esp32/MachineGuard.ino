#include <Wire.h>
#include <BluetoothSerial.h>
#include <OneWire.h>
#include <DallasTemperature.h>

// =====================================================
// BLUETOOTH
// =====================================================
BluetoothSerial SerialBT;

// =====================================================
// PIN DEFINITIONS
// =====================================================
#define SDA_PIN       21
#define SCL_PIN       22

#define DS18B20_PIN   4
#define BUZZER_PIN    25

// =====================================================
// DS18B20
// =====================================================
OneWire oneWire(DS18B20_PIN);
DallasTemperature sensors(&oneWire);

// =====================================================
// MPU6050
// =====================================================
#define MPU6050_ADDR  0x68

#define PWR_MGMT_1    0x6B
#define ACCEL_CONFIG  0x1C
#define ACCEL_XOUT_H  0x3B

// =====================================================
// TEMPERATURE LIMITS
// =====================================================
#define TEMP_NORMAL_MAX   50.0
#define TEMP_WARNING_MAX  65.0
#define TEMP_ALERT_MAX    80.0

// =====================================================
// VIBRATION LIMITS
// =====================================================
// These are starting values for your college prototype.
// Calibrate them according to your machine.
#define VIB_NORMAL_MAX    0.15
#define VIB_WARNING_MAX   0.30
#define VIB_ALERT_MAX     0.50

// =====================================================
// VARIABLES
// =====================================================
float temperature = 0.0;

float ax = 0;
float ay = 0;
float az = 0;

float vibrationRMS = 0.0;

float healthScore = 100.0;

String tempStatus;
String vibrationStatus;
String machineStatus;

// =====================================================
// MPU6050 WRITE FUNCTION
// =====================================================
void writeMPU(byte reg, byte data)
{
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(reg);
  Wire.write(data);
  Wire.endTransmission();
}

// =====================================================
// READ MPU6050
// =====================================================
void readMPU()
{
  Wire.beginTransmission(MPU6050_ADDR);
  Wire.write(ACCEL_XOUT_H);
  Wire.endTransmission(false);

  Wire.requestFrom(MPU6050_ADDR, 6, true);

  if (Wire.available() >= 6)
  {
    int16_t rawX = (Wire.read() << 8) | Wire.read();
    int16_t rawY = (Wire.read() << 8) | Wire.read();
    int16_t rawZ = (Wire.read() << 8) | Wire.read();

    // MPU6050 ±2g range
    ax = rawX / 16384.0;
    ay = rawY / 16384.0;
    az = rawZ / 16384.0;
  }
}

// =====================================================
// CALCULATE VIBRATION RMS
// =====================================================
float calculateVibration()
{
  const int samples = 100;

  float sumSquare = 0;

  for (int i = 0; i < samples; i++)
  {
    readMPU();

    // Calculate total acceleration
    float accelerationMagnitude =
      sqrt((ax * ax) +
           (ay * ay) +
           (az * az));

    // Remove approximately 1g gravity
    float vibrationValue =
      accelerationMagnitude - 1.0;

    // Make value positive
    vibrationValue = abs(vibrationValue);

    sumSquare +=
      vibrationValue * vibrationValue;

    delay(5);
  }

  return sqrt(sumSquare / samples);
}

// =====================================================
// TEMPERATURE STATUS
// =====================================================
void getTemperatureStatus()
{
  if (temperature <= TEMP_NORMAL_MAX)
  {
    tempStatus = "NORMAL";
  }
  else if (temperature <= TEMP_WARNING_MAX)
  {
    tempStatus = "WARNING";
  }
  else if (temperature <= TEMP_ALERT_MAX)
  {
    tempStatus = "ALERT";
  }
  else
  {
    tempStatus = "CRITICAL";
  }
}

// =====================================================
// VIBRATION STATUS
// =====================================================
void getVibrationStatus()
{
  if (vibrationRMS <= VIB_NORMAL_MAX)
  {
    vibrationStatus = "NORMAL";
  }
  else if (vibrationRMS <= VIB_WARNING_MAX)
  {
    vibrationStatus = "WARNING";
  }
  else if (vibrationRMS <= VIB_ALERT_MAX)
  {
    vibrationStatus = "ALERT";
  }
  else
  {
    vibrationStatus = "CRITICAL";
  }
}

// =====================================================
// CALCULATE MACHINE HEALTH
// =====================================================
void calculateHealth()
{
  float temperatureScore = 100;
  float vibrationScore = 100;

  // -------------------------------------------------
  // TEMPERATURE SCORE
  // -------------------------------------------------
  if (temperature <= 40)
  {
    temperatureScore = 100;
  }
  else if (temperature <= 50)
  {
    temperatureScore = 90;
  }
  else if (temperature <= 65)
  {
    temperatureScore = 70;
  }
  else if (temperature <= 80)
  {
    temperatureScore = 40;
  }
  else
  {
    temperatureScore = 10;
  }

  // -------------------------------------------------
  // VIBRATION SCORE
  // -------------------------------------------------
  if (vibrationRMS <= 0.10)
  {
    vibrationScore = 100;
  }
  else if (vibrationRMS <= 0.15)
  {
    vibrationScore = 90;
  }
  else if (vibrationRMS <= 0.30)
  {
    vibrationScore = 70;
  }
  else if (vibrationRMS <= 0.50)
  {
    vibrationScore = 40;
  }
  else
  {
    vibrationScore = 10;
  }

  // -------------------------------------------------
  // FINAL HEALTH SCORE
  // -------------------------------------------------
  healthScore =
    (temperatureScore * 0.50) +
    (vibrationScore * 0.50);

  // -------------------------------------------------
  // MACHINE CONDITION
  // -------------------------------------------------
  if (healthScore >= 90)
  {
    machineStatus = "EXCELLENT";
  }
  else if (healthScore >= 75)
  {
    machineStatus = "GOOD";
  }
  else if (healthScore >= 50)
  {
    machineStatus = "WARNING";
  }
  else if (healthScore >= 25)
  {
    machineStatus = "POOR";
  }
  else
  {
    machineStatus = "CRITICAL";
  }
}

// =====================================================
// BUZZER CONTROL
// =====================================================
void controlBuzzer()
{
  if (machineStatus == "EXCELLENT" ||
      machineStatus == "GOOD")
  {
    // Machine healthy
    digitalWrite(BUZZER_PIN, LOW);
  }

  else if (machineStatus == "WARNING")
  {
    // Slow beep
    digitalWrite(BUZZER_PIN, HIGH);
    delay(150);

    digitalWrite(BUZZER_PIN, LOW);
    delay(850);
  }

  else if (machineStatus == "POOR")
  {
    // Fast beep
    digitalWrite(BUZZER_PIN, HIGH);
    delay(300);

    digitalWrite(BUZZER_PIN, LOW);
    delay(300);
  }

  else if (machineStatus == "CRITICAL")
  {
    // Continuous alarm
    digitalWrite(BUZZER_PIN, HIGH);
  }
}

// =====================================================
// SEND DATA TO SERIAL + BLUETOOTH
// =====================================================
void sendData()
{
  String data = "";

  data += "\n";
  data += "========================================\n";
  data += "       MACHINE HEALTH MONITOR\n";
  data += "========================================\n";

  data += "Temperature : ";
  data += String(temperature, 1);
  data += " C\n";

  data += "Temp Status : ";
  data += tempStatus;
  data += "\n";

  data += "Vibration   : ";
  data += String(vibrationRMS, 3);
  data += " g\n";

  data += "Vib Status  : ";
  data += vibrationStatus;
  data += "\n";

  data += "Health      : ";
  data += String(healthScore, 0);
  data += " %\n";

  data += "Machine     : ";
  data += machineStatus;
  data += "\n";

  data += "========================================\n";

  // Serial Monitor
  Serial.print(data);

  // Bluetooth App
  SerialBT.print(data);

  // =====================================================
  // JSON OUTPUT FOR BACKEND DASHBOARD
  // =====================================================
  // The backend looks for lines starting with "DATA:"
  String jsonData = "DATA:{\"temperature\":";
  jsonData += String(temperature, 2);
  jsonData += ",\"tempStatus\":\"";
  jsonData += tempStatus;
  jsonData += "\",\"vibration\":";
  jsonData += String(vibrationRMS, 4);
  jsonData += ",\"vibStatus\":\"";
  jsonData += vibrationStatus;
  jsonData += "\",\"health\":";
  jsonData += String(healthScore, 1);
  jsonData += ",\"machineStatus\":\"";
  jsonData += machineStatus;
  jsonData += "\"}";
  
  Serial.println(jsonData);
}

// =====================================================
// SETUP
// =====================================================
void setup()
{
  // Serial Monitor
  Serial.begin(115200);

  // Bluetooth
  SerialBT.begin("Machine_Health");

  // Buzzer
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);

  // I2C
  Wire.begin(SDA_PIN, SCL_PIN);

  // DS18B20
  sensors.begin();

  // Wake MPU6050
  writeMPU(PWR_MGMT_1, 0x00);

  // MPU6050 ±2g
  writeMPU(ACCEL_CONFIG, 0x00);

  delay(1000);

  Serial.println();
  Serial.println("========================================");
  Serial.println("       MACHINE HEALTH MONITOR");
  Serial.println("========================================");
  Serial.println("ESP32 + MPU6050 + DS18B20");
  Serial.println("Bluetooth: Machine_Health");
  Serial.println("Buzzer: GPIO 25");
  Serial.println("System Ready!");
  Serial.println("========================================");
}

// =====================================================
// MAIN LOOP
// =====================================================
void loop()
{
  // -------------------------------------------------
  // READ TEMPERATURE
  // -------------------------------------------------
  sensors.requestTemperatures();

  temperature =
    sensors.getTempCByIndex(0);

  // -------------------------------------------------
  // CHECK DS18B20
  // -------------------------------------------------
  if (temperature == DEVICE_DISCONNECTED_C)
  {
    Serial.println("ERROR: DS18B20 NOT CONNECTED!");

    SerialBT.println(
      "ERROR: DS18B20 NOT CONNECTED!"
    );

    digitalWrite(BUZZER_PIN, HIGH);

    delay(1000);

    digitalWrite(BUZZER_PIN, LOW);

    delay(1000);

    return;
  }

  // -------------------------------------------------
  // CALCULATE VIBRATION
  // -------------------------------------------------
  vibrationRMS =
    calculateVibration();

  // -------------------------------------------------
  // GET SENSOR STATUS
  // -------------------------------------------------
  getTemperatureStatus();

  getVibrationStatus();

  // -------------------------------------------------
  // CALCULATE HEALTH
  // -------------------------------------------------
  calculateHealth();

  // -------------------------------------------------
  // SEND DATA
  // -------------------------------------------------
  sendData();

  // -------------------------------------------------
  // BUZZER
  // -------------------------------------------------
  controlBuzzer();

  // Small delay
  delay(1000);
}
