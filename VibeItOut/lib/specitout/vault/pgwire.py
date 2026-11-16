"""A minimal PostgreSQL client on the standard library (R-VAULT-027: no third-party dependency).

Speaks protocol 3.0 over TCP: SCRAM-SHA-256 / md5 / cleartext authentication, the simple query protocol
for scripts and transaction control, and the extended protocol (Parse/Bind/Execute, text format) for
parameterised statements. Results are decoded by type OID; a pgvector `vector` is returned as float32
little-endian bytes, the same shape the SQLite store keeps in its BLOB column.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import socket
import struct


class PgError(Exception):
    def __init__(self, fields: dict):
        self.fields = fields
        super().__init__(f"{fields.get('S', 'ERROR')}: {fields.get('M', '')}"
                         + (f" ({fields['D']})" if fields.get("D") else ""))


INT_OIDS = {20, 21, 23, 26}
FLOAT_OIDS = {700, 701, 1700}


class PgConnection:
    def __init__(self, host="127.0.0.1", port=5432, user="postgres", password="", database="postgres",
                 timeout=30.0):
        self.sock = socket.create_connection((host, int(port)), timeout=timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.buf = b""
        self.vector_oid = None
        params = b"user\0" + user.encode() + b"\0database\0" + database.encode() + b"\0client_encoding\0UTF8\0\0"
        self._send_raw(struct.pack("!ii", 8 + len(params), 196608) + params)
        self._authenticate(user, password)
        self._until_ready()
        rows = self.query("SELECT oid FROM pg_type WHERE typname = 'vector'")
        self.vector_oid = rows[0]["oid"] if rows else None

    # ── framing ──────────────────────────────────────────────────────────────
    def _send_raw(self, data: bytes):
        self.sock.sendall(data)

    def _msg(self, kind: bytes, payload: bytes = b"") -> bytes:
        return kind + struct.pack("!i", len(payload) + 4) + payload

    def _read(self, n: int) -> bytes:
        while len(self.buf) < n:
            chunk = self.sock.recv(max(65536, n - len(self.buf)))
            if not chunk:
                raise ConnectionError("PostgreSQL closed the connection")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _recv(self):
        head = self._read(5)
        kind, length = head[:1], struct.unpack("!i", head[1:])[0]
        return kind, self._read(length - 4)

    @staticmethod
    def _fields(payload: bytes) -> dict:
        out, i = {}, 0
        while i < len(payload) and payload[i] != 0:
            code = chr(payload[i])
            end = payload.index(b"\0", i + 1)
            out[code] = payload[i + 1:end].decode("utf-8", "replace")
            i = end + 1
        return out

    # ── authentication ───────────────────────────────────────────────────────
    def _authenticate(self, user: str, password: str):
        while True:
            kind, data = self._recv()
            if kind == b"E":
                raise PgError(self._fields(data))
            if kind != b"R":
                continue
            code = struct.unpack("!i", data[:4])[0]
            if code == 0:
                return
            if code == 3:
                self._send_raw(self._msg(b"p", password.encode() + b"\0"))
            elif code == 5:
                salt = data[4:8]
                inner = hashlib.md5(password.encode() + user.encode()).hexdigest()
                self._send_raw(self._msg(b"p", b"md5" + hashlib.md5(inner.encode() + salt).hexdigest().encode() + b"\0"))
            elif code == 10:
                self._scram(password)
                return
            else:
                raise PgError({"M": f"unsupported authentication method {code}"})

    def _scram(self, password: str):
        nonce = base64.b64encode(os.urandom(18)).decode()
        first_bare = f"n=,r={nonce}"
        first = ("n,," + first_bare).encode()
        self._send_raw(self._msg(b"p", b"SCRAM-SHA-256\0" + struct.pack("!i", len(first)) + first))
        kind, data = self._recv()
        if kind == b"E":
            raise PgError(self._fields(data))
        server_first = data[4:].decode()
        attrs = dict(p.split("=", 1) for p in server_first.split(","))
        if not attrs["r"].startswith(nonce):
            raise PgError({"M": "SCRAM nonce mismatch"})
        salted = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.b64decode(attrs["s"]), int(attrs["i"]))
        client_key = hmac.new(salted, b"Client Key", hashlib.sha256).digest()
        stored_key = hashlib.sha256(client_key).digest()
        without_proof = f"c=biws,r={attrs['r']}"
        auth_msg = f"{first_bare},{server_first},{without_proof}".encode()
        sig = hmac.new(stored_key, auth_msg, hashlib.sha256).digest()
        proof = base64.b64encode(bytes(a ^ b for a, b in zip(client_key, sig))).decode()
        self._send_raw(self._msg(b"p", f"{without_proof},p={proof}".encode()))
        server_key = hmac.new(salted, b"Server Key", hashlib.sha256).digest()
        expected = base64.b64encode(hmac.new(server_key, auth_msg, hashlib.sha256).digest()).decode()
        while True:
            kind, data = self._recv()
            if kind == b"E":
                raise PgError(self._fields(data))
            if kind == b"R":
                code = struct.unpack("!i", data[:4])[0]
                if code == 12 and data[4:].decode() != f"v={expected}":
                    raise PgError({"M": "SCRAM server signature mismatch"})
                if code == 0:
                    return

    # ── results ──────────────────────────────────────────────────────────────
    def _decode(self, oid: int, raw: bytes):
        if oid in INT_OIDS:
            return int(raw)
        if oid in FLOAT_OIDS:
            return float(raw)
        if oid == 16:
            return raw == b"t"
        if oid == 17:
            return bytes.fromhex(raw[2:].decode()) if raw.startswith(b"\\x") else raw
        if self.vector_oid is not None and oid == self.vector_oid:
            vals = [float(x) for x in raw[1:-1].split(b",")] if len(raw) > 2 else []
            return struct.pack(f"<{len(vals)}f", *vals)
        return raw.decode("utf-8", "replace")

    def _until_ready(self, collect=False):
        cols, rows, err, affected = None, [], None, None
        while True:
            kind, data = self._recv()
            if kind == b"T":
                n = struct.unpack("!h", data[:2])[0]
                i, cols = 2, []
                for _ in range(n):
                    end = data.index(b"\0", i)
                    name = data[i:end].decode()
                    oid = struct.unpack("!i", data[end + 7:end + 11])[0]
                    cols.append((name, oid))
                    i = end + 19
            elif kind == b"D":
                n = struct.unpack("!h", data[:2])[0]
                i, row = 2, {}
                for c in range(n):
                    ln = struct.unpack("!i", data[i:i + 4])[0]
                    i += 4
                    if ln < 0:
                        row[cols[c][0]] = None
                    else:
                        row[cols[c][0]] = self._decode(cols[c][1], data[i:i + ln])
                        i += ln
                rows.append(row)
            elif kind == b"C":
                tag = data[:-1].decode()
                parts = tag.split()
                affected = int(parts[-1]) if parts and parts[-1].isdigit() else None
            elif kind == b"E":
                err = PgError(self._fields(data))
            elif kind == b"Z":
                if err:
                    raise err
                return rows, affected

    # ── API ──────────────────────────────────────────────────────────────────
    @staticmethod
    def _param(v):
        if v is None:
            return None
        if isinstance(v, bool):
            return b"t" if v else b"f"
        if isinstance(v, (bytes, bytearray, memoryview)):
            return b"\\x" + bytes(v).hex().encode()
        return str(v).encode("utf-8", "surrogatepass")

    def execute(self, sql: str, params=()):
        """One parameterised statement ($1, $2, …). Returns (rows, affected)."""
        ps = [self._param(p) for p in params]
        bind = b"\0\0" + struct.pack("!hh", 0, len(ps))
        for p in ps:
            bind += struct.pack("!i", -1) if p is None else struct.pack("!i", len(p)) + p
        bind += struct.pack("!h", 0)
        self._send_raw(self._msg(b"P", b"\0" + sql.encode("utf-8", "surrogatepass") + b"\0" + struct.pack("!h", 0))
                       + self._msg(b"B", bind) + self._msg(b"D", b"P\0") + self._msg(b"E", b"\0" + struct.pack("!i", 0))
                       + self._msg(b"S"))
        return self._until_ready()

    def query(self, sql: str):
        """Simple protocol: one or more statements, no parameters. Returns the last result's rows."""
        self._send_raw(self._msg(b"Q", sql.encode("utf-8", "surrogatepass") + b"\0"))
        return self._until_ready()[0]

    def close(self):
        try:
            self._send_raw(self._msg(b"X"))
        except OSError:
            pass
        self.sock.close()
