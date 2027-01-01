"""SP548E LAN-only client. Used in executor jobs, never on the HA event loop."""
import ipaddress
import re
import socket
import time
from .codec import decode, frame, plan

QUERY=frame(2,[])
DISCOVERY=bytes.fromhex('53704e65740000200000000002e0')
HEADER=bytes.fromhex('53704e6574000021000000000001')


def exact(sock, size):
    result=bytearray()
    while len(result)<size:
        part=sock.recv(size-len(result))
        if not part:
            raise ConnectionError('Trame interrompue')
        result.extend(part)
    return bytes(result)


class Client:
    @staticmethod
    def local_ip(host):
        address=ipaddress.IPv4Address(host)
        if not any(address in ipaddress.ip_network(net) for net in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
            raise ValueError('IPv4 locale requise')
        return str(address)

    def __init__(self,host,mac):
        if not re.fullmatch('(?:[a-fA-F0-9]{2}:){5}[a-fA-F0-9]{2}',mac):
            raise ValueError('MAC incorrecte')
        self.host=self.local_ip(host)
        self.mac=mac.upper()

    @staticmethod
    def response_mac(data):
        if (data.startswith(HEADER) and data[17:18] == b'\x63'
                and data[26:32] == b'SP548E'
                and data[19:25] not in (bytes(6), b'\xff'*6)):
            return data[19:25].hex(':').upper()
        return None

    @classmethod
    def discover(cls, adapters):
        """One bounded SpNet search across enabled private IPv4 networks."""
        networks = set()
        for adapter in adapters:
            if not adapter["enabled"]:
                continue
            for record in adapter["ipv4"]:
                try:
                    host = cls.local_ip(record["address"])
                    net = ipaddress.IPv4Interface(f"{host}/{record['network_prefix']}").network
                    cls.local_ip(str(net.network_address))
                    cls.local_ip(str(net.broadcast_address))
                except ValueError:
                    continue
                if net.prefixlen <= 30:
                    networks.add(net)
        if not networks:
            return {}
        found = {}
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.bind(("", 6454))
            for _ in range(3):
                sent = set()
                for net in networks:
                    try:
                        sock.sendto(DISCOVERY, (str(net.broadcast_address), 6454))
                    except OSError:
                        continue
                    sent.add(net)
                deadline = time.monotonic() + 0.9
                while sent and (remaining := deadline - time.monotonic()) > 0:
                    sock.settimeout(remaining)
                    try:
                        data, (host, port) = sock.recvfrom(512)
                    except TimeoutError:
                        break
                    mac = cls.response_mac(data)
                    if port != 6454 or not mac:
                        continue
                    ip = ipaddress.IPv4Address(host)
                    if any(net.network_address < ip < net.broadcast_address for net in sent):
                        found.setdefault(mac, host)
                if found or not sent:
                    break
        return found

    @classmethod
    def discover_mac(cls,host):
        host=cls.local_ip(host)
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.bind(('',6454))
            sock.connect((host,6454))
            sock.settimeout(2)
            for _ in range(2):
                sock.send(DISCOVERY)
                try:
                    data=sock.recv(512)
                except TimeoutError:
                    continue
                if mac := cls.response_mac(data):
                    return mac
                raise ValueError('Identité SP548E différente')
            raise TimeoutError('SpNet sans réponse')

    def identify(self):
        if self.discover_mac(self.host)!=self.mac:
            raise ValueError('MAC différente du contrôleur enregistré')

    def read(self):
        start=time.monotonic()
        with socket.create_connection((self.host,8587),timeout=3) as sock:
            sock.sendall(QUERY)
            header=exact(sock,13)
            size=int.from_bytes(header[11:],'big')
            if header[:8]!=QUERY[:8] or not 1<=size<=4096:
                raise ValueError('Réponse SPTECH invalide')
            data=decode(exact(sock,size))
        if data.get('light_type')!=6 or data.get('firmware')!='V3.0.19':
            raise ValueError('Profil différent du modèle testé')
        data['ms']=round(1000*(time.monotonic()-start))
        return data

    def checked(self):
        self.identify()
        return self.read()

    def command(self,steps):
        state=self.checked()
        expected={}
        for code,values,changes in plan({'cmd':'scene','steps':steps},state):
            expected.update(changes)
            with socket.create_connection((self.host,8587),timeout=3) as sock:
                sock.sendall(frame(code,values))
                time.sleep(.45)
            for attempt,delay in enumerate((.18,.45)):
                time.sleep(delay)
                try:
                    state=self.read()
                except OSError:
                    if attempt:
                        raise
                    continue
                if all(state[k]==v for k,v in expected.items()):
                    break
            else:
                raise ValueError('Écart de relecture, séquence arrêtée')
        return state
