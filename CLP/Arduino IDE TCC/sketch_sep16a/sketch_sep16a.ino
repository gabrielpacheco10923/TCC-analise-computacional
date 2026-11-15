
#include <Ethernet.h>
#include <ArduinoRS485.h>
#include <ArduinoModbus.h>

// Rede padronizada na faixa 192.168.1.x
IPAddress ip(192, 168, 1, 150);      // IP do Opta
IPAddress gateway(192, 168, 1, 10);  // IP do PC
IPAddress subnet(255, 255, 255, 0);

EthernetServer ethServer(502);
ModbusTCPServer modbusServer;

// Pinos das saídas
// Coil 1 = Esteira, Coil 2 = Atuador 1, Coil 3 = Atuador 2
const int saida[3] = {D0, D1, D2};

// Pinos das entradas físicas
// I1 = Sensor Capacitivo
// I2 = Sensor Indutivo
// I3 = Sensor Rampa 1
// I4 = Sensor Rampa 2
const int entrada[4] = {A0, A1, A2, A3};

void setup() {
  Serial.begin(9600);

  // Configura os pinos de saída
  for (int i = 0; i < 3; i++) {
    pinMode(saida[i], OUTPUT);
    digitalWrite(saida[i], LOW);
  }

  // Configura os pinos de entrada dos sensores
  for (int i = 0; i < 4; i++) {
    pinMode(entrada[i], INPUT);
  }

  Ethernet.begin(ip, gateway, gateway, subnet);
  ethServer.begin();

  if (!modbusServer.begin()) {
    Serial.println("Erro ao iniciar Modbus!");
    while (1);
  }

  // Configura Coils (Endereços 0, 1, 2, 3)
  modbusServer.configureCoils(0x00, 4);

  // Configura Discrete Inputs (Endereços 0, 1, 2 e 3)
  modbusServer.configureDiscreteInputs(0x00, 4);

  Serial.println("Opta Modbus TCP Rodando com Sucesso!");
}

void loop() {
  EthernetClient client = ethServer.available();

  if (client) {
    modbusServer.accept(client);

    while (client.connected()) {
      modbusServer.poll();

      // 1. Lê os sensores físicos e atualiza as Discrete Inputs
      for (int i = 0; i < 4; i++) {
        int estadoSensor = digitalRead(entrada[i]);
        modbusServer.discreteInputWrite(0x00 + i, estadoSensor);
      }

      // 2. Lê os Coils modificados pelo Python e aciona as saídas
      for (int i = 0; i < 3; i++) {
        int comando = modbusServer.coilRead(0x01 + i);
        digitalWrite(saida[i], comando);
      }
    }
  }
}
