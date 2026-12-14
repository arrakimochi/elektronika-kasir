"""
blueprints/products.py
- Dashboard
- CRUD Produk (dengan upload foto)
- Testimoni
- Serving gambar produk
"""
import os
import uuid
from functools import wraps
from datetime import datetime, timedelta
from collections import Counter

from flask import (Blueprint, render_template, request, redirect, url_for,
                   session, jsonify, flash, send_from_directory)
from werkzeug.utils import secure_filename

from utils.storage import read_json, write_json, IMAGES_DIR, ORIGINAL_IMAGES_DIR

products_bp = Blueprint('products', __name__)


# ---------- Decorator login ----------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


# ---------- Helper simpan gambar ----------
def save_image(file):
    """Simpan file gambar ke IMAGES_DIR, return nama file unik."""
    filename = secure_filename(file.filename)
    unique = f"{uuid.uuid4().hex[:8]}_{filename}"
    path = os.path.join(IMAGES_DIR, unique)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    file.save(path)
    return unique


# ---------- Route serving gambar (work di local & Vercel) ----------
@products_bp.route('/img/<filename>')
def product_image(filename):
    """Sajikan gambar dari IMAGES_DIR atau ORIGINAL_IMAGES_DIR."""
    for folder in [IMAGES_DIR, ORIGINAL_IMAGES_DIR]:
        if os.path.exists(os.path.join(folder, filename)):
            return send_from_directory(folder, filename)
    return '', 404


# ---------- Dashboard ----------
@products_bp.route('/dashboard')
@login_required
def dashboard():
    products = read_json('products.json')
    transactions = read_json('transactions.json')

    total_products = len(products)
    total_transactions = len(transactions)
    total_revenue = sum(float(t.get('grand_total', 0)) for t in transactions)
    flash_count = sum(1 for p in products if p.get('flash_sale'))

    # Chart 7 hari terakhir
    chart_labels, chart_data = [], []
    for i in range(6, -1, -1):
        day = datetime.now() - timedelta(days=i)
        chart_labels.append(day.strftime('%d/%m'))
        day_str = day.strftime('%Y-%m-%d')
        total = sum(float(t.get('grand_total', 0))
                    for t in transactions
                    if str(t.get('date', ''))[:10] == day_str)
        chart_data.append(total)

    # Distribusi kategori
    cats = Counter(p.get('category', 'Lainnya') for p in products)
    cat_labels = list(cats.keys()) or ['Kosong']
    cat_data = list(cats.values()) or [1]

    return render_template(
        'dashboard.html',
        total_products=total_products,
        total_transactions=total_transactions,
        total_revenue=total_revenue,
        flash_count=flash_count,
        chart_labels=chart_labels,
        chart_data=chart_data,
        cat_labels=cat_labels,
        cat_data=cat_data,
    )


# ---------- List Produk + Search + Sort ----------
@products_bp.route('/products')
@login_required
def products_list():
    products = read_json('products.json')
    search = request.args.get('search', '').lower()
    sort = request.args.get('sort', 'name')
    category = request.args.get('category', '')

    if search:
        products = [p for p in products
                    if search in p.get('name', '').lower()
                    or search in p.get('brand', '').lower()]

    if category:
        products = [p for p in products if p.get('category') == category]

    if sort == 'price_asc':
        products.sort(key=lambda p: float(p.get('price', 0)))
    elif sort == 'price_desc':
        products.sort(key=lambda p: float(p.get('price', 0)), reverse=True)
    elif sort == 'brand':
        products.sort(key=lambda p: p.get('brand', ''))
    elif sort == 'category':
        products.sort(key=lambda p: p.get('category', ''))
    elif sort == 'flash':
        products.sort(key=lambda p: (not p.get('flash_sale', False), p.get('name', '')))
    else:  # name
        products.sort(key=lambda p: p.get('name', ''))

    all_products = read_json('products.json')
    categories = sorted(set(p.get('category', '') for p in all_products if p.get('category')))

    return render_template(
        'products.html',
        products=products,
        search=search,
        sort=sort,
        categories=categories,
        selected_category=category,
    )


# ---------- Tambah Produk ----------
@products_bp.route('/products/add', methods=['POST'])
@login_required
def add_product():
    products = read_json('products.json')

    image_name = ''
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename:
            image_name = save_image(file)

    product = {
        'id': str(uuid.uuid4()),
        'name': request.form.get('name', '').strip(),
        'brand': request.form.get('brand', '').strip(),
        'category': request.form.get('category', '').strip(),
        'price': float(request.form.get('price', 0) or 0),
        'discount': float(request.form.get('discount', 0) or 0),
        'stock': int(request.form.get('stock', 0) or 0),
        'flash_sale': request.form.get('flash_sale') == 'on',
        'image': image_name,
    }
    products.append(product)
    write_json('products.json', products)
    flash('Produk berhasil ditambahkan!', 'success')
    return redirect(url_for('products.products_list'))


# ---------- Edit Produk ----------
@products_bp.route('/products/edit/<product_id>', methods=['POST'])
@login_required
def edit_product(product_id):
    products = read_json('products.json')
    for p in products:
        if p['id'] == product_id:
            p['name'] = request.form.get('name', p['name']).strip()
            p['brand'] = request.form.get('brand', p.get('brand', '')).strip()
            p['category'] = request.form.get('category', p.get('category', '')).strip()
            p['price'] = float(request.form.get('price', p.get('price', 0)) or 0)
            p['discount'] = float(request.form.get('discount', p.get('discount', 0)) or 0)
            p['stock'] = int(request.form.get('stock', p.get('stock', 0)) or 0)
            p['flash_sale'] = request.form.get('flash_sale') == 'on'
            if 'image' in request.files:
                file = request.files['image']
                if file and file.filename:
                    p['image'] = save_image(file)
            break
    write_json('products.json', products)
    flash('Produk berhasil diperbarui!', 'success')
    return redirect(url_for('products.products_list'))


# ---------- Hapus Produk ----------
@products_bp.route('/products/delete/<product_id>', methods=['POST'])
@login_required
def delete_product(product_id):
    products = read_json('products.json')
    products = [p for p in products if p['id'] != product_id]
    write_json('products.json', products)
    flash('Produk berhasil dihapus!', 'success')
    return redirect(url_for('products.products_list'))


# ---------- Testimoni ----------
@products_bp.route('/testimonials')
@login_required
def testimonials():
    data = read_json('testimonials.json')
    return render_template('testimonials.html', testimonials=data)


@products_bp.route('/testimonials/add', methods=['POST'])
def add_testimonial():
    data = read_json('testimonials.json')
    data.append({
        'id': str(uuid.uuid4()),
        'name': request.form.get('name', 'Anonim').strip() or 'Anonim',
        'rating': int(request.form.get('rating', 5)),
        'comment': request.form.get('comment', '').strip(),
        'date': datetime.now().isoformat(),
    })
    write_json('testimonials.json', data)
    flash('Terima kasih atas testimoni Anda!', 'success')
    return redirect(url_for('products.testimonials'))


@products_bp.route('/testimonials/delete/<tid>', methods=['POST'])
@login_required
def delete_testimonial(tid):
    data = read_json('testimonials.json')
    data = [t for t in data if t['id'] != tid]
    write_json('testimonials.json', data)
    return redirect(url_for('products.testimonials'))