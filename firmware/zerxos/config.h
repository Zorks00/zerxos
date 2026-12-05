// ZerxOS pin ve sabitleri
#pragma once

const uint8_t LCD_ADDR = 0x27;  // i2c_scan ile ölçüldü

const uint8_t PIN_RGB_R = 3, PIN_RGB_G = 5, PIN_RGB_B = 11;  // ortak anot: LOW = yanar
const uint8_t PIN_SOUND = 4;
const uint8_t PIN_MOTOR = 6;
const uint8_t PIN_JOY_SW = 8;
const uint8_t PIN_SERVO = 9;
const uint8_t PIN_BUZZER = 10;
const uint8_t PIN_JOY_Y = A2, PIN_JOY_X = A3;
const uint8_t PIN_TRIG = 12, PIN_ECHO = 13;   // HC-SR04
const uint8_t PIN_NTC = A0, PIN_LDR = A1;      // 5V-parça-pin-10K-GND bölücüler

// Sensörler (henüz ölçülmedi)
const float NTC_BETA = 3950.0;                 // doğrulanacak
const uint8_t SOUND_ACTIVE = HIGH;             // ses sensörü DO'nun sesle aldığı değer, doğrulanacak
const uint16_t ECHO_TIMEOUT_US = 25000;        // ~4 m; sensör yoksa en çok bu kadar bekler

// Uygulamalar
const uint8_t THERMO_FAN_PCT = 70;             // termostat açınca motor hızı

// Joystick (tutuş: iğneler kullanıcıya bakar). İleri itme JY'yi azaltır, sola itme JX'i artırır.
const int JOY_LOW = 200, JOY_HIGH = 800;

const uint16_t DEBOUNCE_MS = 30;
const uint16_t BACK_HOLD_MS = 1000;   // 1 sn basılı tutup bırakma = geri
const uint16_t ESTOP_HOLD_MS = 3000;  // 3 sn basılı = acil durdurma + ana menü
const uint16_t REPEAT_FIRST_MS = 400, REPEAT_MS = 200;  // basılı tutunca menüde kayma

const uint16_t RGB_CYCLE_MS = 500;
const uint8_t SERVO_STEP = 10;        // açı ayarı adımı (derece)
const uint8_t SWEEP_STEP = 2;         // otomatik taramada her adım (derece)
const uint8_t SWEEP_MS = 20;

const uint8_t MOTOR_MAX_PWM = 180;        // diyot yok: kalkışta reset olursa düşür
const uint16_t BEEP_MS = 150;
const uint16_t LAPTOP_TIMEOUT_MS = 10000; // laptop 10 sn sessizse "bağlantı yok"
const uint8_t RX_MAX = 64;                // seri satır sınırı (bayt)
