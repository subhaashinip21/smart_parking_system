#include <Wire.h>
#include <LiquidCrystal_I2C.h>

// Change 0x27 to 0x3F if that is the address of your LCD backpack.
LiquidCrystal_I2C lcd(0x27, 16, 2);

void printPaddedLine(byte row, String text) {
  if (text.length() > 16) {
    text = text.substring(0, 16);
  }
  while (text.length() < 16) {
    text += ' ';
  }
  lcd.setCursor(0, row);
  lcd.print(text);
}

void setup() {
  Serial.begin(9600);
  Serial.setTimeout(500);
  lcd.init();
  lcd.backlight();
  printPaddedLine(0, "SlotSense ready");
  printPaddedLine(1, "Waiting for PC");
}

void loop() {
  if (!Serial.available()) {
    return;
  }

  String line = Serial.readStringUntil('\n');
  line.trim();

  int total;
  int occupied;
  int available;
  char extra;
  if (sscanf(line.c_str(), "%d,%d,%d%c", &total, &occupied, &available, &extra) != 3 ||
      total < 0 || occupied < 0 || available < 0 ||
      occupied + available != total) {
    return;
  }

  printPaddedLine(0, "Total slots: " + String(total));
  printPaddedLine(1, "Occ: " + String(occupied) + " Free: " + String(available));
}
