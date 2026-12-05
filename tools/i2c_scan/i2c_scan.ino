// LCD'nin I2C adresini bulur (genelde 0x27 veya 0x3F). Bulunan adresi config.h'a yaz.
#include <Wire.h>

void setup() {
  Serial.begin(115200);
  Wire.begin();
  Serial.println(F("I2C taramasi:"));
  uint8_t found = 0;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.print(F("  Cihaz bulundu: 0x"));
      Serial.println(a, HEX);
      found++;
    }
  }
  Serial.println(found ? F("Bitti.") : F("Cihaz yok: SDA=A4, SCL=A5, 5V, GND kablolarini kontrol et."));
}

void loop() {}
