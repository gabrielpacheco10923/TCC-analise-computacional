from pymodbus.client import ModbusSerialClient

porta_com = "COM4"
baud_rate = 9600

clp_rtu = ModbusSerialClient(port=porta_com, baudrate=baud_rate)

conexao = clp_rtu.connect()

if conexao:
    print("CLP RTU CONECTADO")
else:
    print("CLP RTU NAO CONECTADO")

clp_rtu.write_coil(1, True)