"""Membuka file Excel (.xlsx) yang diberi kata sandi (enkripsi Office "Agile", ECMA-376).

Urutan upaya:
  1. file sudah .xlsx biasa (ZIP)            -> dipakai apa adanya;
  2. paket `msoffcrypto-tool` (bila terpasang) -> dipakai;
  3. dekriptor bawaan modul ini                -> butuh paket `cryptography`
     (pip install cryptography   atau   pip install msoffcrypto-tool).

Modul murni (tanpa Django) sehingga bisa diuji terpisah.
"""
import base64
import hashlib
import io
import struct
import xml.etree.ElementTree as ET

MAGIC_ZIP = b'PK\x03\x04'
MAGIC_CFB = bytes.fromhex('D0CF11E0A1B11AE1')


class KataSandiSalah(Exception):
    pass


class DekripsiGagal(Exception):
    pass


def _aliran_cfb(data):
    """Parser minimal Compound File Binary; mengembalikan fungsi get(nama_stream) -> bytes."""
    sh = struct.unpack_from('<H', data, 0x1E)[0]
    ss = 1 << sh
    mss = 1 << struct.unpack_from('<H', data, 0x20)[0]
    first_dir, = struct.unpack_from('<I', data, 0x30)
    cutoff, = struct.unpack_from('<I', data, 0x38)
    first_mini, nmini = struct.unpack_from('<II', data, 0x3C)
    first_difat, ndifat = struct.unpack_from('<II', data, 0x44)
    difat = list(struct.unpack_from('<109I', data, 0x4C))

    def sec(n):
        return data[(n + 1) * ss:(n + 2) * ss]

    while first_difat < 0xFFFFFFFA and ndifat:
        vals = struct.unpack('<%dI' % (ss // 4), sec(first_difat))
        difat += vals[:-1]
        first_difat = vals[-1]
        ndifat -= 1
    fat = []
    for d in difat:
        if d < 0xFFFFFFFA:
            fat += struct.unpack('<%dI' % (ss // 4), sec(d))

    def rantai(start):
        out, n = [], start
        while n < 0xFFFFFFFA and len(out) < len(fat) + 1:
            out.append(n)
            n = fat[n]
        return out

    def baca(start, size=None):
        b = b''.join(sec(n) for n in rantai(start))
        return b if size is None else b[:size]

    dirb = baca(first_dir)
    ents = {}
    for i in range(0, len(dirb), 128):
        e = dirb[i:i + 128]
        nl = struct.unpack_from('<H', e, 0x40)[0]
        if nl < 2:
            continue
        nama = e[:nl - 2].decode('utf-16le')
        start, = struct.unpack_from('<I', e, 0x74)
        size, = struct.unpack_from('<Q', e, 0x78)
        ents[nama] = (start, size)
    root = ents['Root Entry']
    ministream = baca(root[0], root[1])
    minifat = []
    if nmini:
        mb = baca(first_mini)
        minifat = list(struct.unpack('<%dI' % (len(mb) // 4), mb))

    def get(nama):
        start, size = ents[nama]
        if size < cutoff:
            out, n = [], start
            while n < 0xFFFFFFFA:
                out.append(ministream[n * mss:(n + 1) * mss])
                n = minifat[n]
            return b''.join(out)[:size]
        return baca(start, size)

    return get


def _hash(nama):
    return {'SHA512': hashlib.sha512, 'SHA256': hashlib.sha256, 'SHA384': hashlib.sha384, 'SHA1': hashlib.sha1}[nama]


def _aes_cbc_dec(key, iv, data):
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    except ImportError as e:   # pragma: no cover
        raise DekripsiGagal(
            "Butuh paket 'cryptography' atau 'msoffcrypto-tool'. Jalankan:  pip install msoffcrypto-tool"
        ) from e
    d = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
    return d.update(data) + d.finalize()


def _pas(b, n):
    return b[:n] if len(b) >= n else b + b'\x36' * (n - len(b))


def dekripsi_agile(data, password):
    """Dekripsi paket Office Agile; mengembalikan bytes .xlsx."""
    get = _aliran_cfb(data)
    info = get('EncryptionInfo')
    vmaj, vmin = struct.unpack_from('<HH', info, 0)
    if (vmaj, vmin) != (4, 4):
        raise DekripsiGagal(f"Jenis enkripsi {vmaj}.{vmin} belum didukung (butuh Agile 4.4). Pasang msoffcrypto-tool.")
    root = ET.fromstring(info[8:].decode('utf-8-sig'))
    ns = {'e': 'http://schemas.microsoft.com/office/2006/encryption',
          'p': 'http://schemas.microsoft.com/office/2006/keyEncryptor/password'}
    kd = root.find('e:keyData', ns)
    ek = root.find('.//p:encryptedKey', ns)
    h = _hash(ek.get('hashAlgorithm'))
    spin = int(ek.get('spinCount'))
    salt = base64.b64decode(ek.get('saltValue'))
    keybits = int(ek.get('keyBits'))
    bs = int(ek.get('blockSize'))
    x = h(salt + password.encode('utf-16le')).digest()
    for i in range(spin):
        x = h(struct.pack('<I', i) + x).digest()

    def kunci(blok):
        return _pas(h(x + blok).digest(), keybits // 8)

    ver_in = _aes_cbc_dec(kunci(bytes.fromhex('fea7d2763b4b9e79')), _pas(salt, bs),
                          base64.b64decode(ek.get('encryptedVerifierHashInput')))
    ver_val = _aes_cbc_dec(kunci(bytes.fromhex('d7aa0f6d3061344e')), _pas(salt, bs),
                           base64.b64decode(ek.get('encryptedVerifierHashValue')))
    if h(ver_in[:int(ek.get('saltSize'))]).digest() != ver_val[:h().digest_size]:
        raise KataSandiSalah("Kata sandi file Excel salah.")
    ikey = _aes_cbc_dec(kunci(bytes.fromhex('146e0be7abacd0d6')), _pas(salt, bs),
                        base64.b64decode(ek.get('encryptedKeyValue')))[:keybits // 8]
    hk = _hash(kd.get('hashAlgorithm'))
    dsalt = base64.b64decode(kd.get('saltValue'))
    dbs = int(kd.get('blockSize'))
    pkg = get('EncryptedPackage')
    size = struct.unpack_from('<Q', pkg, 0)[0]
    body = pkg[8:]
    hasil = bytearray()
    for i in range(0, len(body), 4096):
        seg = body[i:i + 4096]
        iv = hk(dsalt + struct.pack('<I', i // 4096)).digest()[:dbs]
        seg += b'\0' * (-len(seg) % 16)
        hasil += _aes_cbc_dec(ikey, iv, seg)
    return bytes(hasil[:size])


def buka_bytes(path, password=None):
    """Kembalikan isi .xlsx (bytes), dekripsi bila perlu."""
    with open(path, 'rb') as fh:
        data = fh.read()
    if data[:4] == MAGIC_ZIP:
        return data
    if data[:8] != MAGIC_CFB:
        raise DekripsiGagal("Bukan file .xlsx maupun file Office terenkripsi.")
    if not password:
        raise KataSandiSalah("File ini dikunci kata sandi; berikan --password.")
    try:
        import msoffcrypto   # type: ignore
        out = io.BytesIO()
        f = msoffcrypto.OfficeFile(io.BytesIO(data))
        f.load_key(password=password)
        f.decrypt(out)
        return out.getvalue()
    except ImportError:
        return dekripsi_agile(data, password)
    except Exception as e:   # msoffcrypto melempar berbagai jenis galat untuk sandi salah
        if 'password' in str(e).lower() or 'key' in str(e).lower():
            raise KataSandiSalah("Kata sandi file Excel salah.") from e
        raise


def buka_buffer(path, password=None):
    return io.BytesIO(buka_bytes(path, password))
