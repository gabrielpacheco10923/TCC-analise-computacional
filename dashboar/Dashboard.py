from pymodbus.client import ModbusTcpClient


ip_clp = "127.0.0.1"
port_clp = 502

clp = ModbusTcpClient(ip_clp, port = port_clp)

conexao = clp.connect()

if (conexao == True):
    print("CLP CONECTADO")
else:
    print("CLP NAO CONECTADO")

clp.write_coil(9, True,)

valor = clp.read_coils(0)
print(valor)
