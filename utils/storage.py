"""
utils/storage.py - Helper untuk membaca/menulis JSON.
Di Vercel, filesystem read-only kecuali /tmp, jadi kita copy data ke /tmp.
"""
import json
import os
import shutil

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGINAL_DATA_DIR = os.path.join(BASE_DIR, 'data')
ORIGINAL_IMAGES_DIR = os.path.join(BASE_DIR, 'static', 'images')

if os.environ.get('VERCEL') == '1':
    # Di Vercel: gunakan /tmp untuk write
    DATA_DIR = '/tmp/data'
    IMAGES_DIR = '/tmp/images'

    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR, exist_ok=True)
        if os.path.exists(ORIGINAL_DATA_DIR):
            for f in os.listdir(ORIGINAL_DATA_DIR):
                src = os.path.join(ORIGINAL_DATA_DIR, f)
                if os.path.isfile(src):
                    shutil.copy(src, os.path.join(DATA_DIR, f))

    os.makedirs(IMAGES_DIR, exist_ok=True)
else:
    DATA_DIR = ORIGINAL_DATA_DIR
    IMAGES_DIR = ORIGINAL_IMAGES_DIR
    os.makedirs(IMAGES_DIR, exist_ok=True)


def read_json(filename):
    """Baca file JSON, return list/kosong."""
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        return []
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []


def write_json(filename, data):
    """Tulis data ke file JSON."""
    path = os.path.join(DATA_DIR, filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)