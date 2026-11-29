"""Read only the teaching network's RADIUS messages on Linux loopback."""
import socket
import struct

NAMES = {1: "Access-Request", 2: "Access-Accept", 3: "Access-Reject",
         4: "Accounting-Request", 5: "Accounting-Response", 11: "Access-Challenge"}
HOSTS = {"127.0.0.1": "R1", "127.0.0.10": "AAA"}
TEXT_ATTRS = {1: "User-Name", 11: "Filter-Id", 44: "Acct-Session-Id"}


def attributes(data):
    result = []
    while len(data) >= 2:
        kind, length = data[:2]
        if not 2 <= length <= len(data):
            break
        value, data = data[2:length], data[length:]
        if kind in TEXT_ATTRS:
            result.append(f"{TEXT_ATTRS[kind]} = {value.decode('ascii', 'replace')}")
        elif kind == 4 and len(value) == 4:
            result.append(f"NAS-IP-Address = {socket.inet_ntoa(value)}")
        elif kind == 40:
            status = int.from_bytes(value, "big")
            result.append("Acct-Status-Type = " + {1: "Start", 2: "Stop"}.get(status, str(status)))
        elif kind in (2, 80):
            result.append({2: "User-Password (valeur masquée)", 80: "Message-Authenticator (présent)"}[kind])
    return result


def capture():
    listener = socket.socket(socket.AF_PACKET, socket.SOCK_DGRAM, socket.htons(0x0800))
    listener.bind(("lo", 0))
    listener.setblocking(False)
    return listener


def messages(listener):
    rows = []
    while True:
        try:
            frame, address = listener.recvfrom(65535)
        except BlockingIOError:
            return rows
        if address[2] == socket.PACKET_OUTGOING or len(frame) < 28 or frame[9] != 17:
            continue
        src, dst = socket.inet_ntoa(frame[12:16]), socket.inet_ntoa(frame[16:20])
        if {src, dst} != HOSTS.keys():
            continue
        offset = (frame[0] & 15) * 4
        udp = frame[offset:]
        if len(udp) < 28:
            continue
        sport, dport, length = struct.unpack_from("!HHH", udp)
        if not {sport, dport}.intersection({1812, 1813}):
            continue
        packet = udp[8:length]
        code, identifier, size = struct.unpack_from("!BBH", packet)
        if code in NAMES and 20 <= size <= len(packet):
            rows.append({"from": f"{HOSTS[src]}:{sport}", "to": f"{HOSTS[dst]}:{dport}",
                         "message": NAMES[code], "id": identifier,
                         "attributes": attributes(packet[20:size])})
