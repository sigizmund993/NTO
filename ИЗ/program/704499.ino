#include <Tiny4kOLED.h>

#define LDR A3
#define IN1 7
#define IN2 5
#define IN3 9
#define IN4 10

int state = 0;
bool wasHigh = false;

void motors(int l, int r) {
  digitalWrite(IN1, l > 0);
  digitalWrite(IN2, l < 0);
  digitalWrite(IN3, r > 0);
  digitalWrite(IN4, r < 0);
}

void circle(int cx, bool fill) {
  for (int page = 2; page < 6; page++) {
    oled.setCursor(cx - 14, page);
    oled.startData();
    for (int x = -14; x <= 14; x++) {
      byte b = 0;
      for (int i = 0; i < 8; i++) {
        int y = page * 8 + i - 31;
        int d = x * x + y * y;
        if (d <= 210 && (fill || d >= 156)) b |= 1 << i;
      }
      oled.sendData(b);
    }
    oled.endData();
  }
}

void update() {
  if (state == 1) motors(1, -1);
  else if (state == 2) motors(1, 1);
  else if (state == 3) motors(-1, 1);
  else motors(0, 0);

  oled.setDisplayStartLine(0);
  oled.setDisplayOffset(0);
  circle(21, state == 1);
  circle(64, state == 2);
  circle(106, state == 3);
}

void setup() {
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);

  delay(300);
  oled.begin(128, 64, sizeof(tiny4koled_init_128x64r), tiny4koled_init_128x64r);
  oled.setDisplayStartLine(0);
  oled.setDisplayOffset(0);
  oled.clear();
  oled.on();

  wasHigh = analogRead(LDR) > 500;
  update();
}

void loop() {
  bool high = analogRead(LDR) > 500;
  if (high && !wasHigh) {
    state = (state + 1) % 4;
    update();
  }
  wasHigh = high;
  delay(20);
}
