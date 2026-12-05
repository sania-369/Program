#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
«Дышащий» ключ (ETVP prototype) — демо 4D-шифрования.
Запуск: python breathing_key.py [sender|receiver|hacker]
Требует: Python 3.8+, только стандартная библиотека.
"""

import socket
import threading
import time
import math
import hashlib
import sys
import random

HOST = '127.0.0.1'
PORT = 55555
PHI = (1 + 5**0.5) / 2
FREQ = 0.1  # общая «резонансная» частота (рад/с)

def torus_key(t, seed=0):
    """4D-тор: возвращает байтовый поток, зависящий от времени."""
    # Параметры траектории (меняются во времени)
    theta = (t * FREQ) % (2 * math.pi)
    phi = (t * FREQ * PHI) % (2 * math.pi)
    psi = (t * FREQ / PHI) % (2 * math.pi)
    # Комбинируем в псевдо-случайный поток
    raw = f"{theta:.10f}:{phi:.10f}:{psi:.10f}:{seed}".encode()
    return hashlib.sha256(raw).digest()

def xor_bytes(data, key_stream):
    """XOR данных с потоком ключа."""
    return bytes(b ^ key_stream[i % len(key_stream)] for i, b in enumerate(data))

def sender():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((HOST, PORT))
    print("[Передатчик] Подключён. Вводи сообщения (Enter — отправить, 'exit' — выйти).")
    t0 = time.time()
    while True:
        msg = input("> ")
        if msg.lower() == 'exit':
            break
        t = time.time() - t0
        key = torus_key(t)
        encrypted = xor_bytes(msg.encode(), key)
        s.sendall(len(encrypted).to_bytes(4, 'big') + encrypted)
        print(f"[Передатчик] Отправлено ({len(encrypted)} байт)")
    s.close()

def receiver():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen(1)
    print("[Приёмник] Ожидание передатчика...")
    conn, addr = s.accept()
    print(f"[Приёмник] Подключён: {addr}")
    t0 = time.time()
    while True:
        try:
            length_bytes = conn.recv(4)
            if not length_bytes:
                break
            length = int.from_bytes(length_bytes, 'big')
            encrypted = b''
            while len(encrypted) < length:
                chunk = conn.recv(length - len(encrypted))
                if not chunk:
                    break
                encrypted += chunk
            t = time.time() - t0
            key = torus_key(t)
            decrypted = xor_bytes(encrypted, key)
            print(f"[Приёмник] Расшифровано: {decrypted.decode(errors='replace')}")
        except Exception as e:
            print(f"[Приёмник] Ошибка: {e}")
            break
    conn.close()
    s.close()

def hacker():
    """Слушает без знания частоты — получает белый шум."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    # Хакер не знает FREQ, пробует случайные
    s.bind((HOST, PORT + 1))
    s.listen(1)
    print("[Хакер] Слушаю... (без знания частоты)")
    conn, addr = s.accept()
    print(f"[Хакер] Перехват: {addr}")
    t0 = time.time()
    while True:
        try:
            length_bytes = conn.recv(4)
            if not length_bytes:
                break
            length = int.from_bytes(length_bytes, 'big')
            encrypted = b''
            while len(encrypted) < length:
                chunk = conn.recv(length - len(encrypted))
                if not chunk:
                    break
                encrypted += chunk
            # Пробует случайный ключ (не знает FREQ)
            fake_key = torus_key(time.time() - t0, seed=random.randint(0, 1000))
            decrypted = xor_bytes(encrypted, fake_key)
            print(f"[Хакер] Попытка расшифровки: {decrypted.decode(errors='replace')[:50]}...")
        except Exception as e:
            print(f"[Хакер] Ошибка: {e}")
            break
    conn.close()
    s.close()

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'receiver'
    if mode == 'sender':
        sender()
    elif mode == 'receiver':
        receiver()
    elif mode == 'hacker':
        hacker()
    else:
        print("Использование: python breathing_key.py [sender|receiver|hacker]")
