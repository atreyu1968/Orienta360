"""Política de red privada de Orienta360 DEMO. No modifica Windows ni abre puertos."""
import ipaddress
import json
from cryptography import x509
from dataclasses import dataclass

PRIVATE=tuple(ipaddress.IPv4Network(x) for x in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))

@dataclass(frozen=True)
class NetworkPolicy:
    bind: str
    subnet: str
    @property
    def url(self):
        return "https://"+self.bind+":8443"
    def allows(self,address):
        try:
            ip=ipaddress.IPv4Address(address)
            return ip in ipaddress.IPv4Network(self.subnet)
        except (ValueError,TypeError):
            return False

def parse_policy(data):
    if not isinstance(data,dict) or set(data)!={"version","mode","bind","subnet"} or type(data["version"]) is not int or data["version"]!=1:
        raise ValueError("Configuración de red incompatible")
    if data["mode"]=="local":
        if data["bind"]!="127.0.0.1" or data["subnet"]!="127.0.0.1/32":
            raise ValueError("Configuración local incorrecta")
        return NetworkPolicy("127.0.0.1","127.0.0.1/32")
    if data["mode"]!="lan" or not isinstance(data["bind"],str) or not isinstance(data["subnet"],str):
        raise ValueError("Configuración LAN incorrecta")
    ip=ipaddress.IPv4Address(data["bind"])
    network=ipaddress.IPv4Network(data["subnet"],strict=True)
    if not any(network.subnet_of(p) for p in PRIVATE):
        raise ValueError("Solo redes privadas RFC1918")
    if not 16<=network.prefixlen<=30 or ip not in network or ip in (network.network_address,network.broadcast_address):
        raise ValueError("Dirección o alcance no permitido")
    return NetworkPolicy(str(ip),str(network))

def load_policy(path):
    if path.is_symlink():
        raise ValueError("Ruta de política redirigida")
    if not path.exists():
        return parse_policy({"version":1,"mode":"local","bind":"127.0.0.1","subnet":"127.0.0.1/32"})
    if getattr(path.lstat(),"st_file_attributes",0)&0x400 or not path.is_file() or path.stat().st_size>4096:
        raise ValueError("Archivo de política no válido")
    return parse_policy(json.loads(path.read_text(encoding="utf-8")))

def validate_certificate(policy, certificate):
    """Exigir SAN IP exacto, nunca recurrir al CN ni aceptar comodines."""
    cert=x509.load_pem_x509_certificate(certificate)
    san=cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    if ipaddress.IPv4Address(policy.bind) not in san.get_values_for_type(x509.IPAddress):
        raise ValueError("Certificado no válido para la dirección de escucha")
