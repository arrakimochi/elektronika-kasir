"""
api/index.py - Entry point untuk Vercel Serverless Function
Vercel akan memanggil variabel `app` sebagai WSGI callable.
"""
import os
import sys

# Tambahkan root project ke sys.path agar import `app` bisa ditemukan
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Tandai environment Vercel agar storage memakai /tmp (read-only FS)
os.environ['VERCEL'] = '1'

from app import app  # noqa: E402, F401