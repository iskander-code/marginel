"""AES для pypdf силами Windows (CNG).

Сам pypdf просит для этого библиотеку cryptography, а файлы без пароля, но с запретом
копирования, встречаются часто. Внутренности pypdf могут измениться: тогда файл прочитает
распознавание, см. knowledge._read_pdf.
"""
from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

_bcrypt = ctypes.WinDLL("bcrypt")
_handle = ctypes.c_void_p
_bcrypt.BCryptOpenAlgorithmProvider.argtypes = [
    ctypes.POINTER(_handle), wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.ULONG,
]
_bcrypt.BCryptSetProperty.argtypes = [
    _handle, wintypes.LPCWSTR, ctypes.c_void_p, wintypes.ULONG, wintypes.ULONG,
]
_bcrypt.BCryptGenerateSymmetricKey.argtypes = [
    _handle, ctypes.POINTER(_handle), ctypes.c_void_p, wintypes.ULONG, ctypes.c_char_p,
    wintypes.ULONG, wintypes.ULONG,
]
for _call in (_bcrypt.BCryptEncrypt, _bcrypt.BCryptDecrypt):
    _call.argtypes = [
        _handle, ctypes.c_char_p, wintypes.ULONG, ctypes.c_void_p, ctypes.c_void_p, wintypes.ULONG,
        ctypes.c_void_p, wintypes.ULONG, ctypes.POINTER(wintypes.ULONG), wintypes.ULONG,
    ]
_bcrypt.BCryptDestroyKey.argtypes = [_handle]
_bcrypt.BCryptCloseAlgorithmProvider.argtypes = [_handle, wintypes.ULONG]


def _check(status: int) -> None:
    if status:
        raise OSError(f"bcrypt {status & 0xFFFFFFFF:#x}")


def _aes(call, mode: str, key: bytes, iv: bytes, data: bytes) -> bytes:
    """Без дополнения: длина data кратна 16."""
    if not data:
        return b""
    provider, secret, done = _handle(), _handle(), wintypes.ULONG()
    _check(_bcrypt.BCryptOpenAlgorithmProvider(ctypes.byref(provider), "AES", None, 0))
    try:
        name = ctypes.create_unicode_buffer(mode)
        _check(_bcrypt.BCryptSetProperty(provider, "ChainingMode", name, ctypes.sizeof(name), 0))
        _check(_bcrypt.BCryptGenerateSymmetricKey(
            provider, ctypes.byref(secret), None, 0, bytes(key), len(key), 0))
        start = ctypes.create_string_buffer(bytes(iv), len(iv)) if iv else None
        out = ctypes.create_string_buffer(len(data))
        _check(call(secret, bytes(data), len(data), None, start, len(iv), out, len(data),
                    ctypes.byref(done), 0))
        return out.raw[:done.value]
    finally:
        if secret:
            _bcrypt.BCryptDestroyKey(secret)
        _bcrypt.BCryptCloseAlgorithmProvider(provider, 0)


def ecb_encrypt(key: bytes, data: bytes) -> bytes:
    return _aes(_bcrypt.BCryptEncrypt, "ChainingModeECB", key, b"", data)


def ecb_decrypt(key: bytes, data: bytes) -> bytes:
    return _aes(_bcrypt.BCryptDecrypt, "ChainingModeECB", key, b"", data)


def cbc_encrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    return _aes(_bcrypt.BCryptEncrypt, "ChainingModeCBC", key, iv, data)


def cbc_decrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    return _aes(_bcrypt.BCryptDecrypt, "ChainingModeCBC", key, iv, data)


class CryptAES:
    """Строки и потоки PDF: первые 16 байт — начальный вектор, в конце дополнение."""

    def __init__(self, key: bytes):
        self._key = key

    def encrypt(self, data: bytes) -> bytes:
        iv, pad = os.urandom(16), 16 - len(data) % 16
        return iv + cbc_encrypt(self._key, iv, data + bytes([pad]) * pad)

    def decrypt(self, data: bytes, *, strict: bool = True) -> bytes:
        body = data[16:]
        text = cbc_decrypt(self._key, data[:16], body[:len(body) // 16 * 16])
        return text[:-text[-1]] if text and 1 <= text[-1] <= 16 else text


def install() -> None:
    """Подставляет эти функции, если у pypdf нет своих."""
    from pypdf import _crypt_providers, _encryption

    if _crypt_providers.crypt_provider[0] != "local_crypt_fallback":
        return
    for name, function in (
        ("CryptAES", CryptAES), ("aes_ecb_encrypt", ecb_encrypt), ("aes_ecb_decrypt", ecb_decrypt),
        ("aes_cbc_encrypt", cbc_encrypt), ("aes_cbc_decrypt", cbc_decrypt),
    ):
        for module in (_crypt_providers, _encryption):
            if hasattr(module, name):
                setattr(module, name, function)
