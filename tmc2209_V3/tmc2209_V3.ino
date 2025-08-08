const int dirPin = 25;   // Direction
const int stepPin = 26;  // Step
const int enPin = 12;  // Enable
const int lightPin = 2;

int stepDelay = 700;  // stepDelay：步进脉冲的延迟时间，初始值为 700 微秒。
int cnt = 0;
int speed = 0;  // 统一使用speed参数

bool motorRunning = false;  // motorRunning：布尔变量，用于指示电机是否在运行
bool motorDirection = LOW;  // LOW=顺时针, HIGH=逆时针

// 新增：状态变化检测变量
bool lastMotorRunning = false;
bool lastMotorDirection = LOW;
int lastSpeed = 0;
unsigned long lastStatusSend = 0;
const unsigned long STATUS_SEND_INTERVAL = 100; // 100ms间隔主动发送状态

void setup() {
  Serial.begin(115200);
  // 设置引脚模式
  pinMode(stepPin, OUTPUT);
  pinMode(dirPin, OUTPUT);
  pinMode(enPin, OUTPUT);
  pinMode(lightPin, OUTPUT);
  
  // 初始化引脚状态
  digitalWrite(enPin, LOW);  // 启用电机
  digitalWrite(lightPin, LOW);
  digitalWrite(dirPin, 0);   // 初始方向为顺时针
  
  // 初始化状态
  lastMotorRunning = motorRunning;
  lastMotorDirection = motorDirection;
  lastSpeed = speed;
}

void loop() {
  // 处理串口命令
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim(); // 去除首尾空白字符

    if (command.startsWith("S")) {
      // 启动电机
      startMotors();
      digitalWrite(lightPin, HIGH);
    } else if (command.startsWith("T")) {
      // 停止电机
      stopMotors();
      digitalWrite(lightPin, LOW);
    } else if (command.startsWith("R")) {
      // 设置方向为逆时针
      digitalWrite(dirPin, 1);
      motorDirection = HIGH;
      Serial.println("Direction: Counter-clockwise");
    } else if (command.startsWith("C")) {
      // 设置方向为顺时针
      digitalWrite(dirPin, 0);
      motorDirection = LOW;
      Serial.println("Direction: Clockwise");
    } else if (command.startsWith("V")) {
      // 设置速度
      String speedStr = command.substring(1);
      int newSpeed = speedStr.toInt();
      setMotorSpeed(newSpeed);
    } else if (command.startsWith("A")) {
      // 自动运行模式
      setrun();
    } else if (command.startsWith("Q")) {
      // 查询状态 - 立即响应
      queryStatusFast();
    } else {
      Serial.println("ERROR:Invalid command");
    }
  }

  // 电机运行逻辑
  if (motorRunning) {
    digitalWrite(stepPin, LOW);
    delayMicroseconds(stepDelay);
    digitalWrite(stepPin, HIGH);
    delayMicroseconds(stepDelay);
    cnt = cnt + 1;
  }
  
  // 检测状态变化并主动发送状态更新
  checkAndSendStatusUpdate();
}

// 优化的快速状态查询函数
void queryStatusFast() {
  // 立即返回JSON格式状态，无延迟
  Serial.print("STATUS:{\"running\":");
  Serial.print(motorRunning ? "true" : "false");
  Serial.print(",\"direction\":\"");
  Serial.print(motorDirection == LOW ? "CW" : "CCW");
  Serial.print("\",\"speed\":");
  Serial.print(speed);
  Serial.print(",\"delay\":");
  Serial.print(stepDelay);
  Serial.print(",\"steps\":");
  Serial.print(cnt);
  Serial.println("}");
  Serial.flush(); // 立即发送
}

// 原来的查询函数保持兼容
void queryStatus() {
  queryStatusFast();
}

// 新增：检测状态变化并主动发送更新
void checkAndSendStatusUpdate() {
  unsigned long currentTime = millis();
  
  // 检测重要状态变化
  bool statusChanged = (motorRunning != lastMotorRunning) || 
                      (motorDirection != lastMotorDirection) || 
                      (speed != lastSpeed);
  
  // 如果状态变化或者距离上次发送超过间隔时间
  if (statusChanged || (currentTime - lastStatusSend > STATUS_SEND_INTERVAL)) {
    // 只在状态真正变化时发送，避免无意义的数据传输
    if (statusChanged) {
      Serial.print("STATUS_UPDATE:");
      queryStatusFast();
      
      // 更新缓存的状态
      lastMotorRunning = motorRunning;
      lastMotorDirection = motorDirection;
      lastSpeed = speed;
    }
    
    lastStatusSend = currentTime;
  }
}

void setrun() {
  setMotorSpeed(250);
  digitalWrite(enPin, LOW);
  cnt = 0;
  while (cnt <= 34800) {
    digitalWrite(stepPin, LOW);
    delayMicroseconds(stepDelay);
    digitalWrite(stepPin, HIGH);
    delayMicroseconds(stepDelay);
    cnt = cnt + 1;
  }
  stopMotors();
  reverseMotorDirection();
}

void startMotors() {
  motorRunning = true;
  Serial.print("Motors started. Speed: ");
  Serial.print(speed);
  Serial.print(", Delay: ");
  Serial.println(stepDelay);
}

void stopMotors() {
  motorRunning = false;
  digitalWrite(stepPin, LOW);
  Serial.println("Motors stopped");
}

void setMotorSpeed(int newSpeed) {
  speed = constrain(newSpeed, 0, 1023); // 限制速度范围
  // 速度越高，延迟越小
  stepDelay = map(speed, 0, 1023, 0, 1023); // 映射到合理的延迟范围
  Serial.print("Speed set to: ");
  Serial.print(speed);
  Serial.print(", Delay: ");
  Serial.println(stepDelay);
}

void reverseMotorDirection() {
  motorDirection = !motorDirection;
  digitalWrite(dirPin, motorDirection);
  Serial.print("Direction: ");
  Serial.println(motorDirection == LOW ? "Clockwise" : "Counter-clockwise");
}