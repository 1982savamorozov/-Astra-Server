"""Conservative AVF address candidate discovery; never authenticates a guest."""
import argparse
import fcntl
import ipaddress
import socket
import struct


def candidate(address, mask, suffix):
    host = ipaddress.IPv4Address(address)
    net = ipaddress.IPv4Network((address, mask), strict=False)
    if net.prefixlen != 24 or not net.subnet_of(ipaddress.IPv4Network("10.0.0.0/8")):
        raise ValueError("UNEXPECTED_AVF_NETWORK")
    if type(suffix) is not int or not 1 <= suffix <= 254:
        raise ValueError("INVALID_GUEST_SUFFIX")
    if host in (net.network_address, net.broadcast_address):
        raise ValueError("INVALID_HOST_ADDRESS")
    guest = net.network_address + suffix
    if guest == host:
        raise ValueError("ADDRESS_CONFLICT")
    return str(guest)


def discover(interface, suffix):
    name = interface.encode("ascii")
    if not 1 <= len(name) <= 15 or b"\x00" in name:
        raise ValueError("INVALID_INTERFACE")
    request = struct.pack("256s", name)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        address = socket.inet_ntoa(fcntl.ioctl(sock.fileno(), 0x8915, request)[20:24])
        mask = socket.inet_ntoa(fcntl.ioctl(sock.fileno(), 0x891b, request)[20:24])
    return candidate(address, mask, suffix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interface", required=True)
    parser.add_argument("--guest-suffix", required=True, type=int)
    args = parser.parse_args()
    try:
        print(discover(args.interface, args.guest_suffix))
    except (OSError, ValueError) as exc:
        parser.exit(2, "DISCOVERY_FAILED: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
