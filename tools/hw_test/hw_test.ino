// Aşama 1 donanım testi. Seri monitör 115200.
// Girişler ve sensörler her 500 ms'de bir yazılır. Çıkışları seri monitörden tek harfle dene:
//   r g b w c m y = RGB renkleri, o = RGB kapalı
//   0 / 5 / 9      = servo 0 / 90 / 180
//   + / -          = motor hızı +/-20%, x = motor dur
//   z              = buzzer kısa bip
//   p              = girdi/sensör yazdırmayı durdur/başlat
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <Servo.h>

const uint8_t LCD_ADDR = 0x27;  // i2c_scan sonucuna göre değiştir (0x3F olabilir)
const uint8_t PIN_RGB_R = 3, PIN_RGB_G = 5, PIN_RGB_B = 11;
const uint8_t PIN_JOY_SW = 8;  // buton yok: seç/geri/acil durdurma joystick düğmesinde
const uint8_t PIN_MOTOR = 6, PIN_SERVO = 9, PIN_BUZZER = 10;
const uint8_t PIN_TRIG = 12, PIN_ECHO = 13;
const uint8_t PIN_NTC = A0, PIN_LDR = A1, PIN_JOY_Y = A2, PIN_JOY_X = A3;
const uint8_t PIN_SOUND = 4;  // ses sensörü DO: yalnız var/yok
const uint8_t MOTOR_MAX_PWM = 180;  // diyot yok: kalkışta reset olursa düşür
const float NTC_BETA = 3950.0;      // doğrulanmadı, kalibre edilecek

LiquidCrystal_I2C lcd(LCD_ADDR, 16, 2);
Servo servo;
uint8_t motorPct = 0;
bool printing = true;
unsigned long lastPrint = 0, beepUntil = 0, swDownAt = 0;

// Ortak anot: LOW = yanar. bit0=R, bit1=G, bit2=B
void setRgb(uint8_t bits) {
  digitalWrite(PIN_RGB_R, bits & 1 ? LOW : HIGH);
  digitalWrite(PIN_RGB_G, bits & 2 ? LOW : HIGH);
  digitalWrite(PIN_RGB_B, bits & 4 ? LOW : HIGH);
}

void setMotor(uint8_t pct) {
  motorPct = min(pct, (uint8_t)100);
  analogWrite(PIN_MOTOR, (uint16_t)motorPct * MOTOR_MAX_PWM / 100);
  Serial.print(F("Motor %")); Serial.println(motorPct);
}

float readDistanceCm() {
  digitalWrite(PIN_TRIG, LOW);  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  unsigned long us = pulseIn(PIN_ECHO, HIGH, 30000);
  return us ? us / 58.0 : -1;  // -1 = menzil dışı / bağlı değil
}

float readTempC() {
  int adc = analogRead(PIN_NTC);
  if (adc <= 0 || adc >= 1023) return NAN;  // açık/kısa devre
  float r = 10000.0 * (1023.0 / adc - 1.0);  // 5V-NTC-A0-10K-GND
  return 1.0 / (1.0 / 298.15 + log(r / 10000.0) / NTC_BETA) - 273.15;
}

void handleCommand(char c) {
  switch (c) {
    case 'r': setRgb(1); break;  case 'g': setRgb(2); break;  case 'b': setRgb(4); break;
    case 'y': setRgb(3); break;  case 'm': setRgb(5); break;  case 'c': setRgb(6); break;
    case 'w': setRgb(7); break;  case 'o': setRgb(0); break;
    case '0': servo.write(0); break;  case '5': servo.write(90); break;  case '9': servo.write(180); break;
    case '+': setMotor(motorPct + 20); break;
    case '-': setMotor(motorPct >= 20 ? motorPct - 20 : 0); break;
    case 'x': setMotor(0); break;
    case 'z': digitalWrite(PIN_BUZZER, HIGH); beepUntil = millis() + 150; break;
    case 'p': printing = !printing; break;
    default: return;
  }
  Serial.print(F("OK ")); Serial.println(c);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RGB_R, OUTPUT); pinMode(PIN_RGB_G, OUTPUT); pinMode(PIN_RGB_B, OUTPUT);
  setRgb(0);
  pinMode(PIN_JOY_SW, INPUT_PULLUP); pinMode(PIN_SOUND, INPUT);
  pinMode(PIN_MOTOR, OUTPUT); analogWrite(PIN_MOTOR, 0);
  pinMode(PIN_BUZZER, OUTPUT); digitalWrite(PIN_BUZZER, LOW);
  pinMode(PIN_TRIG, OUTPUT); pinMode(PIN_ECHO, INPUT);
  servo.attach(PIN_SERVO); servo.write(90);
  lcd.init(); lcd.backlight();
  lcd.print(F("Merhaba!")); lcd.setCursor(0, 1); lcd.print(F("ZerxOS test"));
  Serial.println(F("hw_test hazir. Komutlar: rgbwcmyo 059 +-x z p"));
}

void loop() {
  if (Serial.available()) handleCommand(Serial.read());
  if (beepUntil && millis() > beepUntil) { digitalWrite(PIN_BUZZER, LOW); beepUntil = 0; }
  // Joystick düğmesi: bırakınca basma süresini ve hangi olay sayılacağını yaz
  bool sw = digitalRead(PIN_JOY_SW) == LOW;
  if (sw && !swDownAt) swDownAt = millis();
  if (!sw && swDownAt) {
    unsigned long ms = millis() - swDownAt;
    swDownAt = 0;
    if (ms >= 30) {  // 30 ms altı titreşim
      Serial.print(F("JSW basma ")); Serial.print(ms); Serial.print(F(" ms -> "));
      Serial.println(ms >= 3000 ? F("ACIL DURDURMA") : ms >= 1000 ? F("GERI") : F("SEC"));
    }
  }
  if (!printing || millis() - lastPrint < 500) return;
  lastPrint = millis();
  // Buton: basılı = 0 (INPUT_PULLUP)
  Serial.print(F("JSW=")); Serial.print(digitalRead(PIN_JOY_SW));
  Serial.print(F(" JX=")); Serial.print(analogRead(PIN_JOY_X));
  Serial.print(F(" JY=")); Serial.print(analogRead(PIN_JOY_Y));
  Serial.print(F(" DIST=")); Serial.print(readDistanceCm(), 1);
  Serial.print(F(" TEMP=")); Serial.print(readTempC(), 1);
  Serial.print(F(" LIGHT=")); Serial.print(analogRead(PIN_LDR));
  Serial.print(F(" SOUND=")); Serial.println(digitalRead(PIN_SOUND));
}
