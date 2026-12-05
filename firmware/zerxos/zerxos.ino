// ZerxOS v0.9 (İngilizce/Türkçe arayüz, varsayılan İngilizce): tüm ana menü dolu; Laptop'ta çalan şarkı, laptop durumu, Claude Code durumu ve limiti, yeni kısayollar
// Joystick: ileri/geri = gez, tık = seç, sola it veya 1 sn basılı tut = geri, 3 sn basılı = acil durdurma.
// Laptop tarafı: tools/bridge.py (115200 baud ASCII protokolü).
// LCD'de Türkçe harf yok (HD44780), metinler ASCII. Özel karakterler glyphs.h'de; metin içinde \x08–\x0F ile yazılır
// (0 dizgiyi bitireceği için 0–7 yerine LCD'nin aynası olan 8–15 kullanılır).
// AVR'de printf ondalık sayı yazmaz: mesafe mm, sıcaklık 0.1 °C tam sayısı olarak tutulur.
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <Servo.h>
#include <EEPROM.h>
#include "config.h"
#include "glyphs.h"

#define G_CURSOR "\x08"
#define G_SCROLL '\x09'

enum Ev : uint8_t { EV_NONE, EV_UP, EV_DOWN, EV_SELECT, EV_BACK, EV_ESTOP };
enum Scr : uint8_t {
  S_MAIN, S_LIGHTS, S_SERVO, S_LAPTOP, S_MUSIC, S_AUDIO, S_APPS,  // listeler...
  S_MOTOR, S_SENSORS, S_PROGS, S_SETTINGS,                        // ...S_SETTINGS'e kadar
  S_ANGLE, S_SWEEP, S_SPEED, S_SENSE, S_RUN, S_ESTOP, S_MSG, S_INFO };
enum App : uint8_t { APP_PARK, APP_THERMO, APP_NIGHT, APP_ALARM, APP_REFLEX };

// ---------- Menü metinleri ----------
// Her liste iki dilli: önce İngilizce (lang 0, varsayılan), sonra Türkçe (lang 1). listItems() doğru yarıyı verir.
// LCD satırı 16 karakter: liste öğesi en çok 14, değer gösterilen satırda (Motor, Ayarlar) en çok 11 karakter.
#define TX(en, tr) (lang ? PSTR(tr) : PSTR(en))
uint8_t lang = 0;  // 0 = English, 1 = Türkçe (EEPROM'da saklanır)

const char T_MAIN[] PROGMEM = "ZerxOS";
const char M1[] PROGMEM = "Lights";      const char M1T[] PROGMEM = "Isiklar";
const char M2[] PROGMEM = "Motor";
const char M3[] PROGMEM = "Servo";
const char M4[] PROGMEM = "Sensors";     const char M4T[] PROGMEM = "Sensorler";
const char M5[] PROGMEM = "Apps";        const char M5T[] PROGMEM = "Uygulamalar";
const char M6[] PROGMEM = "Settings";    const char M6T[] PROGMEM = "Ayarlar";
const char M7[] PROGMEM = "Laptop";
const char* const MAIN_ITEMS[] PROGMEM = {M1, M2, M3, M4, M5, M6, M7,  M1T, M2, M3, M4T, M5T, M6T, M7};
const Scr MAIN_TARGET[] = {S_LIGHTS, S_MOTOR, S_SERVO, S_SENSORS, S_PROGS, S_SETTINGS, S_LAPTOP};

const char L1[] PROGMEM = "Red";         const char L1T[] PROGMEM = "Kirmizi";
const char L2[] PROGMEM = "Green";       const char L2T[] PROGMEM = "Yesil";
const char L3[] PROGMEM = "Blue";        const char L3T[] PROGMEM = "Mavi";
const char L4[] PROGMEM = "White";       const char L4T[] PROGMEM = "Beyaz";
const char L5[] PROGMEM = "Color cycle"; const char L5T[] PROGMEM = "Renk dongusu";
const char L6[] PROGMEM = "Off";         const char L6T[] PROGMEM = "Kapat";
const char* const LIGHT_ITEMS[] PROGMEM = {L1, L2, L3, L4, L5, L6,  L1T, L2T, L3T, L4T, L5T, L6T};
const uint8_t LIGHT_BITS[] = {1, 2, 4, 7};  // bit0=R, bit1=G, bit2=B

const char V1[] PROGMEM = "Set angle";   const char V1T[] PROGMEM = "Aci ayari";
const char V2[] PROGMEM = "Auto sweep";  const char V2T[] PROGMEM = "Otomatik tara";
const char* const SERVO_ITEMS[] PROGMEM = {V1, V2,  V1T, V2T};

const char O1[] PROGMEM = "On / Off";    const char O1T[] PROGMEM = "Ac / Kapat";
const char O2[] PROGMEM = "Speed (%)";   const char O2T[] PROGMEM = "Hiz (%)";
const char* const MOTOR_ITEMS[] PROGMEM = {O1, O2,  O1T, O2T};

const char N1[] PROGMEM = "Distance";    const char N1T[] PROGMEM = "Mesafe";
const char N2[] PROGMEM = "Temperature"; const char N2T[] PROGMEM = "Sicaklik";
const char N3[] PROGMEM = "Light";       const char N3T[] PROGMEM = "Isik";
const char N4[] PROGMEM = "Sound";       const char N4T[] PROGMEM = "Ses";
const char* const SENSOR_ITEMS[] PROGMEM = {N1, N2, N3, N4,  N1T, N2T, N3T, N4T};

const char A1N[] PROGMEM = "Parking sensor"; const char A1T[] PROGMEM = "Park sensoru";
const char A2N[] PROGMEM = "Thermostat fan"; const char A2T[] PROGMEM = "Termostat fan";
const char A3N[] PROGMEM = "Night light";    const char A3T[] PROGMEM = "Gece lambasi";
const char A4N[] PROGMEM = "Alarm";
const char A5N[] PROGMEM = "Reaction game";  const char A5T[] PROGMEM = "Refleks oyunu";
const char* const PROG_ITEMS[] PROGMEM = {A1N, A2N, A3N, A4N, A5N,  A1T, A2T, A3T, A4N, A5T};  // sırası App ile aynı

const char G1[] PROGMEM = "Backlight";   const char G1T[] PROGMEM = "Ekran isigi";
const char G2[] PROGMEM = "Buzzer";
const char G3[] PROGMEM = "Sleep after"; const char G3T[] PROGMEM = "Zaman asimi";
const char G4[] PROGMEM = "Language";    const char G4T[] PROGMEM = "Dil";
const char* const SETTING_ITEMS[] PROGMEM = {G1, G2, G3, G4,  G1T, G2, G3T, G4T};
const uint8_t TIMEOUTS[] = {30, 60, 120, 0};  // sn; 0 = kapalı

const char T_MUSIC[] PROGMEM = "\x0E Music";   const char T_MUSICT[] PROGMEM = "\x0E Muzik";   // \x0E = nota
const char T_AUDIO[] PROGMEM = "\x0F Audio";   const char T_AUDIOT[] PROGMEM = "\x0F Ses&mik"; // \x0F = hoparlör
const char T_APPS[] PROGMEM = "Shortcuts";     const char T_APPST[] PROGMEM = "Kisayol";
const char LP2[] PROGMEM = "Sound & mic";      const char LP2T[] PROGMEM = "Ses & mikrofon";
const char LP3[] PROGMEM = "Shortcuts";        const char LP3T[] PROGMEM = "Kisayollar";
const char LP4[] PROGMEM = "Laptop status";    const char LP4T[] PROGMEM = "Laptop durumu";
const char LP5[] PROGMEM = "Claude Code";
const char* const LAPTOP_ITEMS[] PROGMEM = {T_MUSIC, LP2, LP3, LP4, LP5,  T_MUSICT, LP2T, LP3T, LP4T, LP5};  // ilk üçü S_MUSIC, S_AUDIO, S_APPS; son ikisi S_INFO

// Her laptop alt bölümünde menü yazısı ve tıklanınca laptopa giden olay aynı sırada
const char P1[] PROGMEM = "Previous song"; const char P1T[] PROGMEM = "Onceki sarki";
const char P2[] PROGMEM = "Play / Pause";  const char P2T[] PROGMEM = "Oynat/Duraklat";
const char P3[] PROGMEM = "Next song";     const char P3T[] PROGMEM = "Sonraki sarki";
const char E1[] PROGMEM = "MEDIA:PREV";
const char E2[] PROGMEM = "MEDIA:PLAY";
const char E3[] PROGMEM = "MEDIA:NEXT";
const char* const MUSIC_ITEMS[] PROGMEM = {P1, P2, P3,  P1T, P2T, P3T};
const char* const MUSIC_EVT[] PROGMEM = {E1, E2, E3};

const char P4[] PROGMEM = "Volume +";      const char P4T[] PROGMEM = "Ses +";
const char P5[] PROGMEM = "Volume -";      const char P5T[] PROGMEM = "Ses -";
const char P7[] PROGMEM = "Mic on/off";    const char P7T[] PROGMEM = "Mik sustur/ac";
const char E4[] PROGMEM = "MEDIA:VOLUP";
const char E5[] PROGMEM = "MEDIA:VOLDOWN";
const char E7[] PROGMEM = "MIC:TOGGLE";
const char* const AUDIO_ITEMS[] PROGMEM = {P4, P5, P7,  P4T, P5T, P7T};
const char* const AUDIO_EVT[] PROGMEM = {E4, E5, E7};

const char P6[] PROGMEM = "Open Firefox";  const char P6T[] PROGMEM = "Firefox ac";
const char P8[] PROGMEM = "Open terminal"; const char P8T[] PROGMEM = "Terminal ac";
const char P9[] PROGMEM = "Lock screen";   const char P9T[] PROGMEM = "Ekrani kilitle";
const char P10[] PROGMEM = "Screenshot";   const char P10T[] PROGMEM = "Ekran goruntu";
const char P11[] PROGMEM = "Brightness +"; const char P11T[] PROGMEM = "Parlaklik +";
const char P12[] PROGMEM = "Brightness -"; const char P12T[] PROGMEM = "Parlaklik -";
const char E6[] PROGMEM = "APP:FIREFOX";
const char E8[] PROGMEM = "APP:TERMINAL";
const char E9[] PROGMEM = "SYS:LOCK";
const char E10[] PROGMEM = "SYS:SHOT";
const char E11[] PROGMEM = "SYS:BRIUP";
const char E12[] PROGMEM = "SYS:BRIDOWN";
const char* const APPS_ITEMS[] PROGMEM = {P6, P8, P9, P10, P11, P12,  P6T, P8T, P9T, P10T, P11T, P12T};
const char* const APPS_EVT[] PROGMEM = {E6, E8, E9, E10, E11, E12};

// Dil tablosundan n'inci öğe (ilk yarı İngilizce, ikinci yarı Türkçe)
const char* item(const char* const* table, uint8_t n, uint8_t i) { return (const char*)pgm_read_ptr(&table[lang * n + i]); }

LiquidCrystal_I2C lcd(LCD_ADDR, 16, 2);
Servo servo;

// ---------- Durum ----------
Scr scr = S_MAIN;
uint8_t cursor = 0, mainCursor = 0, laptopCursor = 0;
bool dirty = true;
bool rgbCycle = false, sweeping = false;
uint8_t cycleIdx = 0, rgbNow = 0;
int16_t servoAngle = 90;
int8_t sweepDir = SWEEP_STEP;
unsigned long cycleAt = 0, sweepAt = 0, senseAt = 0, sensSentAt = 0;
uint8_t beepToggles = 0;
unsigned long beepAt = 0;
unsigned long lastRx = 0;
bool everRx = false;
char msgTop[17], msgBottom[17];  // laptoptan gelen LCD mesajı (S_MSG)
Scr msgReturn = S_MAIN;          // mesaj kapanınca dönülecek ekran
unsigned long msgUntil = 0;      // 0 = tıklayana kadar kalır
char nowPlaying[41] = "";        // laptoptan: Spotify'da çalan "Sanatçı - Şarkı"
uint8_t nowScroll = 0;
unsigned long nowAt = 0;
char infoTop[17], infoBottom[17]; // laptoptan: Laptop durumu / Claude Code ekranı
uint8_t infoKind = 0;            // 0 laptop, 1 Claude
unsigned long infoAskedAt = 0;

bool motorOn = false;
bool motorFromLaptop = false;  // laptop açtıysa bağlantı kopunca durdurulur
bool estopLatched = false;     // acil durdurma: kullanıcı tıklayana kadar laptop çıkış komutlarını reddeder
uint8_t noEcho = 0;            // alarmda art arda yankısız ölçüm sayısı
bool noSensorSent = false;
uint8_t motorPct = 50;
uint8_t sensorSel = 0;

// Uygulamalar: eşikler oturum boyunca kalır
uint8_t appSel = 0, appPhase = 0;
bool appFlag = false;
int16_t appVal = -1;
uint16_t appPeriod = 0, reflexWait = 0;
unsigned long appAt = 0, appNext = 0;
int16_t thermoAt = 280;  // 0.1 °C (28.0)
int16_t nightAt = 300;   // LDR değeri, altı = karanlık
int16_t alarmAt = 200;   // mm (20 cm)

// Ayarlar (EEPROM'da saklanır)
bool backlightOn = true, buzzerOn = true, sleeping = false;
uint8_t timeoutIdx = 1;
unsigned long lastInput = 0;

bool laptopOnline() { return everRx && millis() - lastRx < LAPTOP_TIMEOUT_MS; }
bool appRunning() { return scr == S_RUN || (scr == S_MSG && msgReturn == S_RUN); }  // mesaj üstte olsa da uygulama çalışır
bool isLaptopScreen() { return scr == S_LAPTOP || scr == S_INFO || (scr >= S_MUSIC && scr <= S_APPS); }

// ---------- Çıkışlar ----------
void setRgb(uint8_t bits) {
  rgbNow = bits;
  digitalWrite(PIN_RGB_R, bits & 1 ? LOW : HIGH);
  digitalWrite(PIN_RGB_G, bits & 2 ? LOW : HIGH);
  digitalWrite(PIN_RGB_B, bits & 4 ? LOW : HIGH);
}

void setServo(int16_t a) {
  servoAngle = constrain(a, 0, 180);
  servo.write(servoAngle);
}

void setMotor(uint8_t pct) { analogWrite(PIN_MOTOR, (uint16_t)min(pct, (uint8_t)100) * MOTOR_MAX_PWM / 100); }
void applyMotor() { setMotor(motorOn ? motorPct : 0); }

void buzz(bool on) { digitalWrite(PIN_BUZZER, on && buzzerOn ? HIGH : LOW); }
void beep(uint8_t times) { if (buzzerOn) { beepToggles = times * 2; beepAt = millis() - BEEP_MS; } }

void applyBacklight() { if (backlightOn && !sleeping) lcd.backlight(); else lcd.noBacklight(); }

void wake() {
  lastInput = millis();
  if (sleeping) { sleeping = false; applyBacklight(); }
}

void sendLang() { Serial.println(lang ? F("EVT:LANG:TR") : F("EVT:LANG:EN")); }

void saveSettings() {
  EEPROM.update(0, 0x5A);  // "ayar var" işareti
  EEPROM.update(1, backlightOn);
  EEPROM.update(2, buzzerOn);
  EEPROM.update(3, timeoutIdx);
  EEPROM.update(4, lang);
}

void loadSettings() {
  if (EEPROM.read(0) != 0x5A) return;  // ilk açılış: varsayılanlar
  backlightOn = EEPROM.read(1);
  buzzerOn = EEPROM.read(2);
  timeoutIdx = min(EEPROM.read(3), (uint8_t)(sizeof TIMEOUTS - 1));
  lang = EEPROM.read(4) == 1;  // eski kayıtta bu bayt yok (0xFF): İngilizce
}

void allOutputsSafe() {  // motor, RGB, buzzer kapanır; servo yerinde kalır
  rgbCycle = false;
  sweeping = false;
  motorOn = false;
  motorFromLaptop = false;
  appPeriod = 0;
  setRgb(0);
  setMotor(0);
  beepToggles = 0;
  buzz(false);
}

void emergencyStop() {
  allOutputsSafe();
  estopLatched = true;
  EEPROM.update(5, 1);  // kilit reset/yeniden bağlanmada da kalsın; yalnız kartta tıklama açar
  scr = S_ESTOP;
  Serial.println(F("EVT:ESTOP"));
}

void showMessage(const char* top, const char* bottom, uint16_t ms = 0) {
  strncpy(msgTop, top, 16); msgTop[16] = 0;
  strncpy(msgBottom, bottom, 16); msgBottom[16] = 0;
  if (scr != S_MSG) msgReturn = scr;
  msgUntil = ms ? millis() + ms : 0;
  scr = S_MSG;
  if (sleeping && backlightOn) lcd.backlight();  // laptop mesajı ekranı yakar ama boşta sayacını sıfırlamaz
}

// ---------- Sensörler ----------
int16_t readDistMm() {  // -1 = yankı yok (menzil dışı ya da sensör bağlı değil)
  digitalWrite(PIN_TRIG, LOW);  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  unsigned long us = pulseIn(PIN_ECHO, HIGH, ECHO_TIMEOUT_US);
  return us ? us * 10 / 58 : -1;
}

const int16_t NO_TEMP = -32768;
int16_t lastTemp = NO_TEMP;  // termostat: ardışık okumalar karşılaştırılır
int16_t readTempTenths() {  // 0.1 °C; NO_TEMP = sensör yok / kısa devre
  int adc = analogRead(PIN_NTC);
  if (adc <= 2 || adc >= 1021) return NO_TEMP;
  float r = 10000.0 * (1023.0 / adc - 1.0);
  return (1.0 / (1.0 / 298.15 + log(r / 10000.0) / NTC_BETA) - 273.15) * 10;
}

int readLight() { return analogRead(PIN_LDR); }  // büyük = aydınlık
bool soundNow() { return digitalRead(PIN_SOUND) == SOUND_ACTIVE; }

// 0.1 birimlik tam sayıyı "23.4" gibi yazar
void fmt1(char* b, uint8_t size, int16_t v) {
  snprintf(b, size, "%s%d.%d", v < 0 ? "-" : "", abs(v) / 10, abs(v) % 10);
}

// ---------- Uygulamalar ----------
void appEnd() { allOutputsSafe(); }

void appBegin(uint8_t id) {
  allOutputsSafe();
  appSel = id; appPhase = 0; appFlag = false; appVal = -1;
  appAt = millis(); appNext = appAt;  // 0 olursa millis 2^31'i geçince bip susar
  noEcho = 0; noSensorSent = false; lastTemp = NO_TEMP;
  if (id == APP_ALARM) setRgb(2);  // yeşil = kurulu
  if (id == APP_REFLEX) reflexWait = random(1500, 4000);
  scr = S_RUN;
}

void appUpdate(unsigned long now) {
  switch (appSel) {
    case APP_PARK:  // yaklaştıkça bip sıklaşır; yeşil > 50 cm, sarı 20–50, kırmızı < 20
      if (now - appAt >= 100) {
        appAt = now;
        int16_t d = appVal = readDistMm();
        setRgb(d < 0 || d >= 500 ? 2 : d >= 200 ? 3 : 1);
        appPeriod = (d < 0 || d >= 500) ? 0 : d < 100 ? 1 : d * 2;  // 1 = sürekli öter
        dirty = true;
      }
      if (appPeriod <= 1) buzz(appPeriod == 1);
      else {
        if ((long)(now - appNext) >= 0) appNext = now + appPeriod;
        buzz(now - (appNext - appPeriod) < 60);  // her periyodun ilk 60 ms'i
      }
      break;
    case APP_THERMO:  // eşik üstünde fan açılır, 1 °C altına inince kapanır
      if (now - appAt >= 500) {
        appAt = now;
        int16_t t = readTempTenths();
        // Bağlı olmayan pin rastgele okur: aralık dışı ya da 0,5 sn'de 3 °C'den fazla sıçrayan değer geçersiz
        bool ok = t != NO_TEMP && t > -200 && t < 800 && (lastTemp == NO_TEMP || abs(t - lastTemp) <= 30);
        lastTemp = t;
        t = appVal = ok ? t : NO_TEMP;
        if (t == NO_TEMP) appFlag = false;
        else if (!appFlag && t >= thermoAt) appFlag = true;
        else if (appFlag && t <= thermoAt - 10) appFlag = false;
        setMotor(appFlag ? THERMO_FAN_PCT : 0);
        dirty = true;
      }
      break;
    case APP_NIGHT:  // karanlıkta beyaz ışık
      if (now - appAt >= 200) {
        appAt = now;
        appVal = readLight();
        appFlag = appVal < nightAt;
        setRgb(appFlag ? 7 : 0);
        dirty = true;
      }
      break;
    case APP_ALARM:  // eşikten yakın cisim: kırmızı yanıp söner + buzzer; tıklayınca susar ve yeniden kurulur
      if (!appFlag && now - appAt >= 100) {
        appAt = now;
        int16_t d = appVal = readDistMm();
        noEcho = d < 0 ? min(noEcho + 1, 255) : 0;
        if (d > 0 && d < alarmAt) { appFlag = true; Serial.println(F("EVT:ALARM")); }  // laptop bildirim gösterir
        // 3 sn yankı yoksa sensör sökülmüş ya da önü kapatılmış olabilir: sessizce devre dışı kalma, bildir
        // shortcut: 4 m'den uzak boş alana bakan sensör de bunu tetikler; o kullanımda eşik yükseltilmeli
        if (noEcho >= 30 && !noSensorSent) { noSensorSent = true; Serial.println(F("EVT:ALARM:NOSENSOR")); }
        if (noEcho == 0) noSensorSent = false;
        dirty = true;
      }
      if (appFlag) { setRgb((now / 250) % 2 ? 1 : 0); buzz(true); }
      break;
    case APP_REFLEX:  // 0 bekle, 1 yeşil yandı, 2 sonuç, 3 erken basıldı
      if (appPhase == 0 && now - appAt >= reflexWait) { appPhase = 1; appAt = now; setRgb(2); dirty = true; }
      break;
  }
}

void appEvent(Ev e) {
  unsigned long now = millis();
  int8_t step = e == EV_UP ? 1 : e == EV_DOWN ? -1 : 0;
  if (step) {
    if (appSel == APP_THERMO) thermoAt = constrain(thermoAt + step * 10, 150, 400);
    if (appSel == APP_NIGHT) nightAt = constrain(nightAt + step * 50, 50, 1000);
    if (appSel == APP_ALARM) alarmAt = constrain(alarmAt + step * 50, 50, 1500);
  } else if (e == EV_SELECT) {
    if (appSel == APP_ALARM && appFlag) { appFlag = false; buzz(false); setRgb(2); Serial.println(F("EVT:ALARM:CLEARED")); }
    if (appSel == APP_REFLEX) {
      // shortcut: süre seçim olayından ölçülür, olay bırakınca geldiği için basma süresi (~0,1 sn) de eklenir
      if (appPhase == 0) { appPhase = 3; setRgb(1); }
      else if (appPhase == 1) { appVal = min(now - appAt, 9999UL); appPhase = 2; setRgb(0); beep(1); }
      else { appPhase = 0; appAt = now; reflexWait = random(1500, 4000); setRgb(0); }
    }
  } else if (e == EV_BACK) {
    appEnd();
    scr = S_PROGS;
    cursor = appSel;
  }
}

// ---------- Laptop komutları ----------
// Laptoptan yalnız bu sabit komutlar kabul edilir; her biri ACK:<komut> ya da ERR:<neden> ile yanıtlanır.
bool parseNum(const char* s, long lo, long hi, long& out) {
  char* end;
  out = strtol(s, &end, 10);
  return *s && !*end && out >= lo && out <= hi;
}

void runCommand(char* line) {
  if (!strcmp_P(line, PSTR("PING"))) return;  // yalnız bağlantıyı canlı tutar
  if (strncmp_P(line, PSTR("CMD:"), 4)) { Serial.println(F("ERR:UNKNOWN")); return; }
  char* cmd = line + 4;
  char* arg = strchr(cmd, ':');
  if (arg) *arg++ = 0; else arg = cmd + strlen(cmd);
  long n;
  bool ok = true;
  bool output = !strcmp_P(cmd, PSTR("MOTOR")) || !strcmp_P(cmd, PSTR("RGB")) || !strcmp_P(cmd, PSTR("BEEP")) || !strcmp_P(cmd, PSTR("SERVO"));
  if (estopLatched && output) { Serial.print(F("ERR:ESTOP:")); Serial.println(cmd); return; }  // acil durdurma kilitli
  if (sleeping && !strcmp_P(cmd, PSTR("MOTOR")) && strcmp_P(arg, PSTR("0"))) { Serial.println(F("ERR:SLEEP:MOTOR")); return; }  // gözetimsiz kartta motor başlamaz
  if (!strcmp_P(cmd, PSTR("RGB"))) {
    int8_t b = !strcmp_P(arg, PSTR("RED")) ? 1 : !strcmp_P(arg, PSTR("GREEN")) ? 2 : !strcmp_P(arg, PSTR("BLUE")) ? 4
             : !strcmp_P(arg, PSTR("WHITE")) ? 7 : !strcmp_P(arg, PSTR("OFF")) ? 0 : -1;
    if ((ok = b >= 0)) { rgbCycle = false; setRgb(b); }
  } else if (!strcmp_P(cmd, PSTR("SERVO"))) {
    if ((ok = parseNum(arg, 0, 180, n))) { sweeping = false; setServo(n); }
  } else if (!strcmp_P(cmd, PSTR("MOTOR"))) {
    if ((ok = parseNum(arg, 0, 100, n))) { motorPct = n; motorOn = n > 0; motorFromLaptop = motorOn; applyMotor(); }
  } else if (!strcmp_P(cmd, PSTR("BEEP"))) {
    if ((ok = parseNum(arg, 1, 10, n))) beep(n);
  } else if (!strcmp_P(cmd, PSTR("LCD")) || !strcmp_P(cmd, PSTR("TOAST"))) {  // TOAST: 2 sn sonra kendiliğinden kapanır
    char* bar = strchr(arg, '|');
    if (bar) *bar++ = 0;
    showMessage(arg, bar ? bar : "", cmd[0] == 'T' ? 2000 : 0);
    dirty = true;
  } else if (!strcmp_P(cmd, PSTR("STATUS"))) {  // Claude Code: LED mavi/yeşil/sarı + 3 sn mesaj
    uint8_t color = !strcmp_P(arg, PSTR("WORKING")) ? 4 : !strcmp_P(arg, PSTR("DONE")) ? 2
                  : !strcmp_P(arg, PSTR("WAITING")) ? 3 : 0;
    if ((ok = color)) {
      if (!appRunning() && !estopLatched) { rgbCycle = false; setRgb(color); }  // uygulamanın ve acil durdurmanın ışığına dokunma
      char m[17];
      strcpy_P(m, color == 4 ? TX("working...", "calisiyor...") : color == 2 ? TX("done", "bitirdi") : TX("waiting for you", "seni bekliyor"));
      showMessage("Claude Code", m, 3000);
      dirty = true;
    }
  } else if (!strcmp_P(cmd, PSTR("NOW"))) {  // çalan şarkı ('' = çalmıyor)
    strncpy(nowPlaying, arg, 40); nowPlaying[40] = 0;
    nowScroll = 0;
    if (scr == S_MUSIC) dirty = true;
  } else if (!strcmp_P(cmd, PSTR("INFO"))) {  // S_INFO ekranının iki satırı
    char* bar = strchr(arg, '|');
    if (bar) *bar++ = 0;
    strncpy(infoTop, arg, 16); infoTop[16] = 0;
    strncpy(infoBottom, bar ? bar : "", 16); infoBottom[16] = 0;
    if (scr == S_INFO) dirty = true;
  } else {
    Serial.println(F("ERR:UNKNOWN"));
    return;
  }
  Serial.print(ok ? F("ACK:") : F("ERR:BAD_ARG:"));
  Serial.println(cmd);
}

void pollSerial() {
  static char rx[RX_MAX + 1];
  static uint8_t len = 0;
  static bool overflow = false;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n') {
      if (len < RX_MAX) rx[len++] = c; else overflow = true;
      continue;
    }
    rx[len] = 0;
    lastRx = millis();
    everRx = true;
    if (overflow) Serial.println(F("ERR:TOO_LONG"));
    else if (len) runCommand(rx);
    len = 0;
    overflow = false;
  }
}

void sendSensors() {  // laptopa 1 sn'de bir: SENS:DIST=23.4;TEMP=24.1;LIGHT=512;SOUND=0
  char d[8], t[8];
  int16_t mm = readDistMm(), tt = readTempTenths();
  if (mm < 0) strcpy_P(d, PSTR("-")); else fmt1(d, sizeof d, mm);
  if (tt == NO_TEMP) strcpy_P(t, PSTR("-")); else fmt1(t, sizeof t, tt);
  Serial.print(F("SENS:DIST=")); Serial.print(d);
  Serial.print(F(";TEMP=")); Serial.print(t);
  Serial.print(F(";LIGHT=")); Serial.print(readLight());
  Serial.print(F(";SOUND=")); Serial.println(soundNow());
}

// ---------- Girdi ----------
Ev readEvent() {
  unsigned long now = millis();

  // Joystick düğmesi: kısa bas = seç, 1 sn = geri (bırakınca), 3 sn = acil durdurma (basılıyken)
  static bool swRaw = false, swDown = false, longFired = false;
  static unsigned long swChange = 0, swDownAt = 0;
  bool raw = digitalRead(PIN_JOY_SW) == LOW;
  if (raw != swRaw) { swRaw = raw; swChange = now; }
  if (now - swChange >= DEBOUNCE_MS && raw != swDown) {
    swDown = raw;
    if (swDown) { swDownAt = now; longFired = false; }
    else if (!longFired) return now - swDownAt >= BACK_HOLD_MS ? EV_BACK : EV_SELECT;
  }
  if (swDown && !longFired && now - swDownAt >= ESTOP_HOLD_MS) { longFired = true; return EV_ESTOP; }

  // Sola itme = geri (yalnız itildiği anda bir kez)
  static bool leftHeld = false;
  bool left = analogRead(PIN_JOY_X) > JOY_HIGH;
  if (left != leftHeld) { leftHeld = left; if (left) return EV_BACK; }

  // İleri = yukarı, geri çekme = aşağı; basılı tutunca tekrarlar
  static int8_t dir = 0;
  static unsigned long nextRepeat = 0;
  int y = analogRead(PIN_JOY_Y);
  int8_t d = y < JOY_LOW ? -1 : y > JOY_HIGH ? 1 : 0;
  if (d != dir) {
    dir = d;
    if (!d) return EV_NONE;
    nextRepeat = now + REPEAT_FIRST_MS;
  } else if (!d || (long)(now - nextRepeat) < 0) {
    return EV_NONE;
  } else {
    nextRepeat = now + REPEAT_MS;
  }
  return d < 0 ? EV_UP : EV_DOWN;
}

// ---------- Ekran ----------
char shown[2][17];  // titremesin diye yalnız değişen satır yazılır

bool putLine(uint8_t row, const char* text) {
  char buf[17];
  snprintf(buf, sizeof buf, "%-16s", text);
  if (strcmp(buf, shown[row]) == 0) return false;
  strcpy(shown[row], buf);
  lcd.setCursor(0, row);
  lcd.print(buf);
  return true;
}

const char* const* listItems(uint8_t& n, const char*& title) {
  switch (scr) {
    case S_LIGHTS:   n = 6; title = item(MAIN_ITEMS, 7, 0); return LIGHT_ITEMS + lang * n;
    case S_SERVO:    n = 2; title = M3; return SERVO_ITEMS + lang * n;
    case S_MOTOR:    n = 2; title = M2; return MOTOR_ITEMS + lang * n;
    case S_SENSORS:  n = 4; title = item(MAIN_ITEMS, 7, 3); return SENSOR_ITEMS + lang * n;
    case S_PROGS:    n = 5; title = item(MAIN_ITEMS, 7, 4); return PROG_ITEMS + lang * n;
    case S_SETTINGS: n = 4; title = item(MAIN_ITEMS, 7, 5); return SETTING_ITEMS + lang * n;
    case S_LAPTOP:   n = 5; title = M7; return LAPTOP_ITEMS + lang * n;
    case S_MUSIC:    n = 3; title = lang ? T_MUSICT : T_MUSIC; return MUSIC_ITEMS + lang * n;
    case S_AUDIO:    n = 3; title = lang ? T_AUDIOT : T_AUDIO; return AUDIO_ITEMS + lang * n;
    case S_APPS:     n = 6; title = lang ? T_APPST : T_APPS; return APPS_ITEMS + lang * n;
    default:         n = 7; title = T_MAIN; return MAIN_ITEMS + lang * n;
  }
}

const char* const* listEvents() {  // laptop alt bölümlerinde tıklanınca gönderilecek olaylar
  return scr == S_MUSIC ? MUSIC_EVT : scr == S_AUDIO ? AUDIO_EVT : scr == S_APPS ? APPS_EVT : nullptr;
}

bool listValue(uint8_t i, char* v) {  // Motor ve Ayarlar satırlarının sağındaki değer (en çok 3 karakter)
  if (scr == S_MOTOR) {
    if (i == 0) strcpy_P(v, motorOn ? TX("ON", "AC") : TX("OFF", "KAP"));
    else snprintf(v, 4, "%u", motorPct);
    return true;
  }
  if (scr == S_SETTINGS) {
    uint8_t s = TIMEOUTS[timeoutIdx];
    if (i == 0) strcpy_P(v, backlightOn ? TX("ON", "AC") : TX("OFF", "KAP"));
    else if (i == 1) strcpy_P(v, buzzerOn ? TX("ON", "AC") : TX("OFF", "KAP"));
    else if (i == 3) strcpy_P(v, TX("EN", "TR"));
    else if (!s) strcpy_P(v, TX("off", "yok"));
    else if (s < 60) snprintf(v, 4, "%us", s);
    else snprintf(v, 4, lang ? "%udk" : "%um", s / 60);
    return true;
  }
  return false;
}

void sensorLine(uint8_t which, char* out) {  // Sensörler ekranının alt satırı
  char n[8];
  if (which == 0) {
    int16_t mm = readDistMm();
    if (mm < 0) strcpy_P(out, TX("no echo", "olcum yok"));
    else { fmt1(n, sizeof n, mm); snprintf(out, 17, "%s cm", n); }
  } else if (which == 1) {
    int16_t t = readTempTenths();
    if (t == NO_TEMP) strcpy_P(out, TX("no sensor", "sensor yok"));
    else { fmt1(n, sizeof n, t); snprintf(out, 17, "%s C", n); }
  } else if (which == 2) {
    snprintf(out, 17, "%d / 1023", readLight());
  } else {
    strcpy_P(out, soundNow() ? TX("sound!", "ses VAR") : TX("quiet", "sessiz"));
  }
}

void appLines(char* top, char* bottom) {
  char n[8];
  switch (appSel) {
    case APP_PARK:
      strcpy_P(top, item(PROG_ITEMS, 5, APP_PARK));
      if (appVal < 0) strcpy_P(bottom, TX("Distance: ---", "Mesafe: ---"));
      else { fmt1(n, sizeof n, appVal); snprintf_P(bottom, 17, TX("Distance %s cm", "Mesafe: %s cm"), n); }
      break;
    case APP_THERMO:
      fmt1(n, sizeof n, thermoAt);
      snprintf_P(top, 17, TX("Fan above %sC", "Fan esik %sC"), n);
      if (appVal == NO_TEMP || appVal == -1) strcpy_P(bottom, TX("no sensor", "sensor yok"));
      else { fmt1(n, sizeof n, appVal); snprintf_P(bottom, 17, TX("%sC fan %S", "%sC fan %S"), n, appFlag ? TX("ON", "ACIK") : TX("OFF", "KAPALI")); }
      break;
    case APP_NIGHT:
      snprintf_P(top, 17, TX("Dark below %d", "Gece esik %d"), nightAt);
      snprintf_P(bottom, 17, TX("Light %d %S", "Isik %d %S"), appVal, appFlag ? TX("LED on", "LED ac") : PSTR(""));
      break;
    case APP_ALARM:
      snprintf_P(top, 17, TX("Alarm at %dcm", "Alarm esik %dcm"), alarmAt / 10);
      if (appFlag) strcpy_P(bottom, PSTR("!! ALARM !!"));
      else if (appVal < 0) strcpy_P(bottom, noEcho >= 30 ? TX("No sensor!", "Sensor yok!") : TX("Armed, no echo", "Kurulu-olcum yok"));
      else { fmt1(n, sizeof n, appVal); snprintf_P(bottom, 17, TX("Armed %scm", "Kurulu %scm"), n); }
      break;
    default:  // refleks
      strcpy_P(top, item(PROG_ITEMS, 5, APP_REFLEX));
      if (appPhase == 0) strcpy_P(bottom, TX("Get ready...", "Hazir ol..."));
      else if (appPhase == 1) strcpy_P(bottom, TX("CLICK NOW!", "SIMDI TIKLA!"));
      else if (appPhase == 2) snprintf_P(bottom, 17, TX("%d ms  again?", "%d ms  tekrar?"), appVal);
      else strcpy_P(bottom, TX("Too early!", "Erken! tekrar?"));
  }
}

// Özel karakter kodları (\x08–\x0F) seri satırı bozmasın diye '*' olarak gönderilir (0x0A satır sonudur)
void serialText(const char* s) { for (; *s; s++) Serial.print(*s >= ' ' ? *s : '*'); }

void draw() {
  char top[17], bottom[17], t[17];
  switch (scr) {
    case S_ANGLE:
      strcpy_P(top, TX("Servo angle", "Servo aci"));
      snprintf_P(bottom, sizeof bottom, TX("%3d degrees", "%3d derece"), servoAngle);
      break;
    case S_SWEEP:
      strcpy_P(top, item(SERVO_ITEMS, 2, 1));
      strcpy_P(bottom, TX("Click to stop", "Durdur: tikla"));
      break;
    case S_SPEED:
      strcpy_P(top, TX("Motor speed", "Motor hizi"));
      snprintf_P(bottom, sizeof bottom, PSTR("%%%u  %S"), motorPct, motorOn ? TX("running", "calisiyor") : TX("off", "kapali"));
      break;
    case S_SENSE:
      strcpy_P(t, item(SENSOR_ITEMS, 4, sensorSel));
      snprintf(top, sizeof top, "%-12s%u/4", t, sensorSel + 1);
      sensorLine(sensorSel, bottom);
      break;
    case S_RUN:
      appLines(top, bottom);
      break;
    case S_ESTOP:
      strcpy_P(top, TX("EMERGENCY STOP", "ACIL DURDURMA"));
      strcpy_P(bottom, TX("Click: main menu", "Tikla: ana menu"));
      break;
    case S_MSG:
      strcpy(top, msgTop);
      strcpy(bottom, msgBottom);
      break;
    case S_INFO:
      if (!laptopOnline()) { strcpy_P(top, infoKind ? LP5 : item(LAPTOP_ITEMS, 5, 3)); strcpy_P(bottom, TX("No laptop", "Laptop yok")); }
      else { strcpy(top, infoTop); strcpy(bottom, infoBottom); }
      break;
    default: {
      uint8_t n; const char* title;
      const char* const* items = listItems(n, title);
      char v[4];
      strcpy_P(t, title);
      size_t npLen = strlen(nowPlaying);
      if (scr == S_MUSIC && npLen && laptopOnline()) {  // çalan şarkı: 15 karakterlik pencere kayar
        char win[16];
        uint8_t start = npLen > 15 ? nowScroll % (npLen + 3) : 0;
        for (uint8_t k = 0; k < 15; k++) {
          uint8_t at = start + k;
          win[k] = npLen <= 15 ? (at < npLen ? nowPlaying[at] : ' ')
                 : at % (npLen + 3) < npLen ? nowPlaying[at % (npLen + 3)] : ' ';
        }
        win[15] = 0;
        snprintf(top, sizeof top, "\x0E%s", win);
      } else if (isLaptopScreen()) snprintf_P(top, sizeof top, PSTR("%-9s %6S"), t, laptopOnline() ? TX("online", "bagli") : TX("off", "yok"));
      else snprintf(top, sizeof top, "%-12s%u/%u", t, cursor + 1, n);
      strcpy_P(t, (const char*)pgm_read_ptr(&items[cursor]));
      char scroll = n > 1 ? G_SCROLL : ' ';
      if (listValue(cursor, v)) snprintf(bottom, sizeof bottom, G_CURSOR "%-11.11s%3s%c", t, v, scroll);
      else snprintf(bottom, sizeof bottom, G_CURSOR "%-14.14s%c", t, scroll);
    }
  }
  bool changed = putLine(0, top);
  changed |= putLine(1, bottom);
  if (changed) { Serial.print(F("EVT:MENU:")); serialText(top); Serial.print('|'); serialText(bottom); Serial.println(); }
}

// ---------- Menü mantığı ----------
void go(Scr s) { scr = s; cursor = 0; }

void handle(Ev e) {
  if (e == EV_ESTOP) { emergencyStop(); return; }
  switch (scr) {
    case S_MAIN: case S_LIGHTS: case S_SERVO: case S_LAPTOP: case S_MUSIC: case S_AUDIO: case S_APPS:
    case S_MOTOR: case S_SENSORS: case S_PROGS: case S_SETTINGS: {
      uint8_t n; const char* title;
      listItems(n, title);
      const char* const* events = listEvents();
      if (e == EV_UP) cursor = cursor ? cursor - 1 : n - 1;
      else if (e == EV_DOWN) cursor = (cursor + 1) % n;
      else if (e == EV_BACK && events) { scr = S_LAPTOP; cursor = laptopCursor; }
      else if (e == EV_BACK && scr != S_MAIN) { scr = S_MAIN; cursor = mainCursor; }
      else if (e == EV_SELECT) {
        if (scr == S_MAIN) {
          mainCursor = cursor;
          go(MAIN_TARGET[cursor]);
        } else if (scr == S_LAPTOP) {
          laptopCursor = cursor;
          if (cursor >= 3) {  // Laptop durumu / Claude Code: satırları laptop doldurur
            infoKind = cursor - 3;
            strcpy_P(infoTop, infoKind ? LP5 : item(LAPTOP_ITEMS, 5, 3));
            strcpy_P(infoBottom, TX("loading...", "yukleniyor..."));
            infoAskedAt = millis() - 3000;
            scr = S_INFO;
          } else go((Scr)(S_MUSIC + cursor));
        } else if (events) {  // kısayol: işi laptop (bridge.py) yapar, sonucu TOAST ile döner
          Serial.print(F("EVT:"));
          Serial.println((const __FlashStringHelper*)pgm_read_ptr(&events[cursor]));
          beep(1);
        } else if (scr == S_LIGHTS) {
          rgbCycle = cursor == 4;
          if (cursor < 4) setRgb(LIGHT_BITS[cursor]);
          if (cursor == 5) setRgb(0);
        } else if (scr == S_SERVO) {
          if (cursor == 0) scr = S_ANGLE;
          else { scr = S_SWEEP; sweeping = true; }
        } else if (scr == S_MOTOR) {
          if (cursor == 0) { motorOn = !motorOn; motorFromLaptop = false; applyMotor(); }
          else scr = S_SPEED;
        } else if (scr == S_SENSORS) {
          sensorSel = cursor;
          scr = S_SENSE;
        } else if (scr == S_PROGS) {
          appBegin(cursor);
        } else {  // Ayarlar
          if (cursor == 0) { backlightOn = !backlightOn; applyBacklight(); }
          else if (cursor == 1) { buzzerOn = !buzzerOn; buzz(false); }
          else if (cursor == 2) timeoutIdx = (timeoutIdx + 1) % sizeof TIMEOUTS;
          else { lang = !lang; sendLang(); }  // köprü LCD'ye giden metinleri de bu dilde yollar
          saveSettings();
          beep(1);
        }
      }
      break;
    }
    case S_ANGLE:
      if (e == EV_UP) setServo(servoAngle + SERVO_STEP);
      else if (e == EV_DOWN) setServo(servoAngle - SERVO_STEP);
      else if (e == EV_BACK || e == EV_SELECT) scr = S_SERVO;
      break;
    case S_SWEEP:
      if (e == EV_BACK || e == EV_SELECT) { sweeping = false; scr = S_SERVO; cursor = 1; }
      break;
    case S_SPEED:
      if (e == EV_UP) motorPct = min(motorPct + 10, 100);
      else if (e == EV_DOWN) motorPct = motorPct >= 10 ? motorPct - 10 : 0;
      else if (e == EV_BACK || e == EV_SELECT) { scr = S_MOTOR; cursor = 1; }
      motorFromLaptop = false;
      applyMotor();
      break;
    case S_SENSE:
      if (e == EV_UP) sensorSel = sensorSel ? sensorSel - 1 : 3;
      else if (e == EV_DOWN) sensorSel = (sensorSel + 1) % 4;
      else if (e == EV_BACK || e == EV_SELECT) { scr = S_SENSORS; cursor = sensorSel; }
      break;
    case S_RUN:
      appEvent(e);
      break;
    case S_MSG:
      if (e == EV_BACK || e == EV_SELECT || msgReturn == S_RUN) { scr = msgReturn; msgUntil = 0; }
      if (msgReturn == S_RUN && e != EV_BACK) appEvent(e);  // mesaj çalışan uygulamanın tıklamasını yutmasın (ör. alarmı sustur)
      break;
    case S_INFO:
      if (e == EV_BACK || e == EV_SELECT) { scr = S_LAPTOP; cursor = laptopCursor; }
      break;
    case S_ESTOP:
      if (e == EV_BACK || e == EV_SELECT) { estopLatched = false; EEPROM.update(5, 0); scr = S_MAIN; cursor = mainCursor; }
      break;
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RGB_R, OUTPUT); pinMode(PIN_RGB_G, OUTPUT); pinMode(PIN_RGB_B, OUTPUT);
  setRgb(0);
  pinMode(PIN_MOTOR, OUTPUT); analogWrite(PIN_MOTOR, 0);
  pinMode(PIN_BUZZER, OUTPUT); digitalWrite(PIN_BUZZER, LOW);
  pinMode(PIN_JOY_SW, INPUT_PULLUP);
  pinMode(PIN_TRIG, OUTPUT); pinMode(PIN_ECHO, INPUT);
  pinMode(PIN_SOUND, INPUT);
  servo.attach(PIN_SERVO); setServo(90);
  randomSeed(analogRead(PIN_LDR) ^ micros());
  loadSettings();
  sendLang();
  lcd.init();
  uint8_t g[8];
  for (uint8_t i = 0; i < 8; i++) { memcpy_P(g, GLYPHS[i], 8); lcd.createChar(i, g); }
  applyBacklight();
  if (EEPROM.read(5) == 1) { estopLatched = true; scr = S_ESTOP; }  // reset öncesi acil durdurma hâlâ geçerli
  showMessage("     ZerxOS", "      v0.9", 1800);  // açılış ekranı
}

void loop() {
  pollSerial();
  Ev e = readEvent();
  if (e) {
    if (e == EV_ESTOP) { wake(); handle(e); }  // acil durdurma uykuda da hemen çalışır
    else if (sleeping) wake();               // uyurken diğer ilk hareket yalnız ekranı uyandırır
    else { lastInput = millis(); handle(e); }
    dirty = true;
  }

  unsigned long now = millis();
  uint8_t timeout = TIMEOUTS[timeoutIdx];
  // Boşta kalınca ekran kapanır ve çıkışlar güvenli duruma gelir; çalışan uygulama bundan muaf
  if (!sleeping && timeout && !appRunning() && now - lastInput >= timeout * 1000UL) {
    sleeping = true;
    allOutputsSafe();
    applyBacklight();
  }
  if (scr == S_MSG && msgUntil && (long)(now - msgUntil) >= 0) { scr = msgReturn; msgUntil = 0; dirty = true; applyBacklight(); }
  static bool wasOnline = false;
  if (laptopOnline() != wasOnline) {
    wasOnline = !wasOnline;
    if (isLaptopScreen()) dirty = true;
    if (wasOnline) sendLang();  // köprü yeniden bağlanınca (kart resetlenmese de) dili bildir
    if (!wasOnline && motorFromLaptop) { motorOn = false; motorFromLaptop = false; applyMotor(); }  // bağlantı koptu: laptopun motoru durur
  }
  if (wasOnline && now - sensSentAt >= 1000) { sensSentAt = now; sendSensors(); }
  if (appRunning()) appUpdate(now);
  if (scr == S_SENSE && now - senseAt >= 250) { senseAt = now; dirty = true; }
  if (scr == S_INFO && wasOnline && now - infoAskedAt >= 3000) {  // laptopa 3 sn'de bir sor
    infoAskedAt = now;
    Serial.println(infoKind ? F("EVT:INFO:CLAUDE") : F("EVT:INFO:LAPTOP"));
  }
  if (scr == S_MUSIC && strlen(nowPlaying) > 15 && now - nowAt >= 350) { nowAt = now; nowScroll++; dirty = true; }
  if (beepToggles && now - beepAt >= BEEP_MS) {
    beepAt = now;
    digitalWrite(PIN_BUZZER, beepToggles % 2 == 0 && buzzerOn ? HIGH : LOW);
    beepToggles--;
  }
  if (rgbCycle && now - cycleAt >= RGB_CYCLE_MS) {
    cycleAt = now;
    cycleIdx = (cycleIdx + 1) % 7;
    setRgb(cycleIdx + 1);  // 7 renk: R, G, sarı, B, mor, camgöbeği, beyaz
  }
  if (sweeping && now - sweepAt >= SWEEP_MS) {
    sweepAt = now;
    if (servoAngle + sweepDir > 180 || servoAngle + sweepDir < 0) sweepDir = -sweepDir;
    setServo(servoAngle + sweepDir);
  }
  if (dirty) { draw(); dirty = false; }
}
