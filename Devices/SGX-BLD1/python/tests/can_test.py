import can

print("Opening can0...")

bus = can.interface.Bus(
    channel="can0",
    interface="socketcan"
)

print("Listening...")

while True:
    msg = bus.recv(timeout=5)

    if msg is None:
        print("No message received")
    else:
        print(msg)
