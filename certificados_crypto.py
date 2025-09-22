import os
import socket
import ipaddress
import datetime
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import rsa
import subprocess

BASE_DIR = "certs"
CA_KEY_PATH = os.path.join(BASE_DIR, "ca_key.pem")
CA_CERT_PATH = os.path.join(BASE_DIR, "ca_cert.pem")
CA_CERT_CRT_PATH = os.path.join(BASE_DIR, "ca_cert.crt")  # DER para Android/iOS
SERVER_KEY_PATH = os.path.join(BASE_DIR, "server_key.pem")
SERVER_CERT_PATH = os.path.join(BASE_DIR, "server_cert.pem")


def get_local_ip():
    """Obtiene la IP local del host en LAN."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    finally:
        s.close()
    return ip


def create_ca():
    """Genera una CA raíz si no existe y exporta DER para Android/iOS."""
    if os.path.exists(CA_KEY_PATH) and os.path.exists(CA_CERT_PATH) and os.path.exists(CA_CERT_CRT_PATH):
        print("CA existente ✔")
        return

    os.makedirs(BASE_DIR, exist_ok=True)

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "CL"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "MiServidorLAN-CA"),
        x509.NameAttribute(NameOID.COMMON_NAME, "Mi CA LAN"),
    ])

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.utcnow())
        .not_valid_after(datetime.datetime.utcnow() + datetime.timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )

    # Guardar clave privada y PEM
    with open(CA_KEY_PATH, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption()
        ))

    with open(CA_CERT_PATH, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))

    # Exportar DER (binario) compatible Android/iOS
    with open(CA_CERT_CRT_PATH, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.DER))

    print(f"CA generada ✔ → {CA_CERT_PATH} y {CA_CERT_CRT_PATH}")


def create_server_cert():
    """Genera un certificado firmado por la CA para la IP local."""
    ip = get_local_ip()

    # Clave servidor
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    with open(CA_KEY_PATH, "rb") as f:
        ca_key = serialization.load_pem_private_key(f.read(), password=None)

    with open(CA_CERT_PATH, "rb") as f:
        ca_cert = x509.load_pem_x509_certificate(f.read())

    subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "CL"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "MiServidorLAN"),
        x509.NameAttribute(NameOID.COMMON_NAME, ip),
    ])

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.utcnow())
        .not_valid_after(datetime.datetime.utcnow() + datetime.timedelta(days=365))
        .add_extension(
            x509.SubjectAlternativeName([
                x509.DNSName("localhost"),
                x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
                x509.IPAddress(ipaddress.IPv4Address(ip)),
            ]),
            critical=False,
        )
        .sign(ca_key, hashes.SHA256())
    )

    # Guardar clave y certificado del servidor en PEM
    with open(SERVER_KEY_PATH, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption()
        ))

    with open(SERVER_CERT_PATH, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))

    print(f"Certificado de servidor generado ✔ para {ip}")




def install_ca_windows():
    # Requiere permisos de administrador
    try:
        subprocess.run([
            "certutil", "-addstore", "Root", CA_CERT_PATH
        ], check=True, shell=True)
        print("✔ CA instalada en el almacén de certificados de Windows (Root)")
    except subprocess.CalledProcessError as e:
        print("❌ Error instalando la CA:", e)


