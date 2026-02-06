
#include <WiFi.h>
#include <PubSubClient.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// إعدادات WiFi
const char* ssid = "Wokwi-GUEST";
const char* password = "";

// إعدادات MQTT
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;
const char* mqtt_topic_count = "bank/currency/count";      // إرسال العدد
const char* mqtt_topic_control = "bank/currency/control";  // استقبال الأوامر

// تعريف المتغيرات
WiFiClient espClient;
PubSubClient client(espClient);
LiquidCrystal_I2C lcd(0x27, 16, 2);

// GPIO Pins
const int LED_PIN = 2;        // LED للإشارة
const int RESET_BUTTON = 12;  // زر إعادة التعيين

// متغيرات العد
int paperCount = 0;
bool systemActive = false;    // حالة النظام (تفعيل/إيقاف)

// إعدادات التايمر
unsigned long lastCountTime = 0;
const unsigned long COUNT_INTERVAL = 1500; // عد ورقة كل 1.5 ثانية (قابل للتعديل)

// إعدادات متقدمة
int countingSpeed = 1500;     // السرعة الحالية (ميلي ثانية)
int totalPapersToCount = 0;   // إجمالي الأوراق المطلوب عدها (0 = لا نهائي)
bool autoStopEnabled = false; // إيقاف تلقائي بعد عدد معين

void setup() {
  Serial.begin(115200);
  
  // إعداد LCD
  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("Auto Counter");
  lcd.setCursor(0, 1);
  lcd.print("Starting...");
  
  // إعداد GPIO
  pinMode(RESET_BUTTON, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  
  // الاتصال بالواي فاي
  setupWiFi();
  
  // إعداد MQTT
  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(mqttCallback);
  
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("Ready!");
  lcd.setCursor(0, 1);
  lcd.print("Waiting Python");
  
  Serial.println("========================================");
  Serial.println("✅ Auto Counter System Ready!");
  Serial.println("📌 Start counting from Python");
  Serial.println("⏱️  Papers will be counted automatically");
  Serial.println("🔧 Speed: " + String(COUNT_INTERVAL) + "ms per paper");
  Serial.println("========================================");
}

void setupWiFi() {
  WiFi.begin(ssid, password);
  lcd.setCursor(0, 1);
  lcd.print("WiFi...         ");
  
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  
  Serial.println("\n✅ WiFi Connected!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());
}

void reconnectMQTT() {
  while (!client.connected()) {
    Serial.print("Connecting to MQTT...");
    
    String clientId = "ESP32AutoCounter-";
    clientId += String(random(0xffff), HEX);
    
    if (client.connect(clientId.c_str())) {
      Serial.println("✅ Connected!");
      // الاشتراك في موضوع التحكم
      client.subscribe(mqtt_topic_control);
      Serial.println("📡 Subscribed to: " + String(mqtt_topic_control));
      
      // وميض LED للتأكيد
      blinkLED(3, 100);
    } else {
      Serial.print("❌ Failed, rc=");
      Serial.print(client.state());
      Serial.println(" - Retrying in 2s...");
      delay(2000);
    }
  }
}

// دالة استقبال الأوامر من Python
void mqttCallback(char* topic, byte* payload, unsigned int length) {
  String message = "";
  for (int i = 0; i < length; i++) {
    message += (char)payload[i];
  }
  
  Serial.println("\n📨 Command received: " + message);
  
  // معالجة الأوامر
  if (message == "START") {
    systemActive = true;
    paperCount = 0;
    lastCountTime = millis();
    
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("AUTO COUNTING..");
    lcd.setCursor(0, 1);
    lcd.print("Count: 0");
    
    Serial.println("✅ Auto Counting STARTED!");
    Serial.println("⏱️  Counting every " + String(COUNT_INTERVAL) + "ms");
    
    blinkLED(5, 50);
  }
  else if (message == "STOP") {
    systemActive = false;
    
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("STOPPED");
    lcd.setCursor(0, 1);
    lcd.print("Total: ");
    lcd.print(paperCount);
    
    Serial.println("⏸️ Auto Counting STOPPED");
    Serial.println("📊 Final count: " + String(paperCount));
  }
  else if (message == "RESET") {
    paperCount = 0;
    systemActive = false;
    
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("RESET");
    lcd.setCursor(0, 1);
    lcd.print("Count: 0");
    
    Serial.println("🔄 System RESET");
    sendCount();
  }
  // أوامر إضافية لتغيير السرعة
  else if (message.startsWith("SPEED:")) {
    int newSpeed = message.substring(6).toInt();
    if (newSpeed >= 100 && newSpeed <= 10000) {
      countingSpeed = newSpeed;
      Serial.println("🔧 Speed changed to: " + String(countingSpeed) + "ms");
    }
  }
  // أمر لتحديد عدد معين من الأوراق
  else if (message.startsWith("COUNT:")) {
    totalPapersToCount = message.substring(6).toInt();
    autoStopEnabled = (totalPapersToCount > 0);
    Serial.println("🎯 Will count " + String(totalPapersToCount) + " papers then stop");
  }
}

void loop() {
  if (!client.connected()) {
    reconnectMQTT();
  }
  client.loop();
  
  // التحقق من زر إعادة التعيين المحلي
  if (digitalRead(RESET_BUTTON) == LOW) {
    delay(200);
    paperCount = 0;
    systemActive = false;
    updateDisplay();
    sendCount();
    Serial.println("🔄 Manual RESET from button");
  }
  
  // العد التلقائي بالتايمر
  if (systemActive) {
    unsigned long currentTime = millis();
    
    // تحقق إذا حان وقت عد ورقة جديدة
    if (currentTime - lastCountTime >= countingSpeed) {
      // عد ورقة جديدة
      paperCount++;
      
      updateDisplay();
      sendCount();
      
      // وميض LED
      digitalWrite(LED_PIN, HIGH);
      delay(100);
      digitalWrite(LED_PIN, LOW);
      
      Serial.println("📄 Paper #" + String(paperCount) + " counted automatically");
      
      // تحديث وقت آخر عد
      lastCountTime = currentTime;
      
      // إيقاف تلقائي إذا كان محدد
      if (autoStopEnabled && paperCount >= totalPapersToCount) {
        systemActive = false;
        Serial.println("🎯 Target reached! Auto-stopping...");
        
        lcd.clear();
        lcd.setCursor(0, 0);
        lcd.print("COMPLETED!");
        lcd.setCursor(0, 1);
        lcd.print("Total: ");
        lcd.print(paperCount);
        
        blinkLED(10, 100);
      }
    }
  }
  
  delay(10);
}

void updateDisplay() {
  lcd.clear();
  lcd.setCursor(0, 0);
  if (systemActive) {
    lcd.print("COUNTING...");
  } else {
    lcd.print("STOPPED");
  }
  
  lcd.setCursor(0, 1);
  lcd.print("Count: ");
  lcd.print(paperCount);
}

void sendCount() {
  // إرسال العدد الحالي عبر MQTT
  String payload = "{";
  payload += "\"count\":" + String(paperCount) + ",";
  payload += "\"timestamp\":" + String(millis());
  payload += "}";
  
  if (client.publish(mqtt_topic_count, payload.c_str())) {
    Serial.println("📤 Sent to Python: count=" + String(paperCount));
  } else {
    Serial.println("❌ Failed to send data!");
  }
}

void blinkLED(int times, int delayMs) {
  for(int i = 0; i < times; i++) {
    digitalWrite(LED_PIN, HIGH);
    delay(delayMs);
    digitalWrite(LED_PIN, LOW);
    delay(delayMs);
  }
}
