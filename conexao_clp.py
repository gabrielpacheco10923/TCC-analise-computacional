from pymodbus.client import ModbusTcpClient

ip_clp = "192.168.0.10"
port_clp = 502

clp = ModbusTcpClient(ip_clp, port = port_clp)

conexao = clp.connect()

if (conexao == True):
    print("CLP CONECTADO")
else:
    print("CLP NAO CONECTADO")
