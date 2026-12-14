"""
blueprints/cart.py - Keranjang belanja, promo, checkout
"""
import uuid
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify

from utils.storage import read_json, write_json

cart_bp = Blueprint('cart', __name__)


def get_cart():
    return session.get('cart', [])


def save_cart(cart):
    session['cart'] = cart
    session.modified = True


# ---------- View Keranjang ----------
@cart_bp.route('/cart')
def cart_view():
    cart = get_cart()
    products = read_json('products.json')
    promo_data = read_json('promo.json')

    cart_items = []
    subtotal = 0
    total_discount = 0

    for item in cart:
        product = next((p for p in products if p['id'] == item['product_id']), None)
        if not product:
            continue
        price = float(product['price'])
        disc_pct = float(product.get('discount', 0))
        final_price = price * (1 - disc_pct / 100)
        line_sub = price * item['qty']
        line_disc = (price - final_price) * item['qty']
        subtotal += line_sub
        total_discount += line_disc
        cart_items.append({
            **item,
            'product': product,
            'final_price': final_price,
            'line_subtotal': line_sub,
            'line_discount': line_disc,
        })

    promo_code = session.get('promo_code', '')
    promo_discount = 0
    if promo_code:
        promo = next((p for p in promo_data if p['code'].upper() == promo_code.upper()), None)
        if promo:
            if promo['type'] == 'percent':
                promo_discount = (subtotal - total_discount) * float(promo['value']) / 100
            else:
                promo_discount = float(promo['value'])

    after_disc = subtotal - total_discount - promo_discount
    tax = after_disc * 0.11
    grand_total = after_disc + tax

    return render_template(
        'cart.html',
        cart_items=cart_items,
        subtotal=subtotal,
        total_discount=total_discount,
        promo_discount=promo_discount,
        promo_code=promo_code,
        tax=tax,
        grand_total=grand_total,
        promos=promo_data,
    )


# ---------- Tambah ke keranjang ----------
@cart_bp.route('/cart/add/<product_id>', methods=['POST'])
def add_to_cart(product_id):
    cart = get_cart()
    qty = int(request.form.get('qty', 1) or 1)
    for item in cart:
        if item['product_id'] == product_id:
            item['qty'] += qty
            save_cart(cart)
            return jsonify({'success': True, 'message': 'Jumlah produk ditambah'})
    cart.append({'product_id': product_id, 'qty': qty})
    save_cart(cart)
    return jsonify({'success': True, 'message': 'Produk ditambahkan ke keranjang'})


# ---------- Update qty ----------
@cart_bp.route('/cart/update/<product_id>', methods=['POST'])
def update_cart(product_id):
    cart = get_cart()
    qty = int(request.form.get('qty', 1) or 0)
    if qty <= 0:
        cart = [i for i in cart if i['product_id'] != product_id]
    else:
        for item in cart:
            if item['product_id'] == product_id:
                item['qty'] = qty
                break
    save_cart(cart)
    return jsonify({'success': True})


# ---------- Hapus item ----------
@cart_bp.route('/cart/remove/<product_id>', methods=['POST'])
def remove_from_cart(product_id):
    cart = [i for i in get_cart() if i['product_id'] != product_id]
    save_cart(cart)
    return jsonify({'success': True})


# ---------- Kosongkan keranjang ----------
@cart_bp.route('/cart/clear', methods=['POST'])
def clear_cart():
    session.pop('cart', None)
    session.pop('promo_code', None)
    return jsonify({'success': True})


# ---------- Terapkan promo ----------
@cart_bp.route('/cart/apply-promo', methods=['POST'])
def apply_promo():
    code = request.form.get('code', '').strip().upper()
    promo_data = read_json('promo.json')
    promo = next((p for p in promo_data if p['code'].upper() == code), None)
    if promo:
        session['promo_code'] = code
        session.modified = True
        return jsonify({'success': True, 'message': f'Promo {code} diterapkan!'})
    return jsonify({'success': False, 'message': 'Kode promo tidak valid'}), 400


# ---------- Checkout ----------
@cart_bp.route('/cart/checkout', methods=['POST'])
def checkout():
    cart = get_cart()
    if not cart:
        return jsonify({'success': False, 'message': 'Keranjang kosong'}), 400

    products = read_json('products.json')
    promo_data = read_json('promo.json')
    promo_code = session.get('promo_code', '')

    items = []
    subtotal = 0
    total_discount = 0
    for item in cart:
        product = next((p for p in products if p['id'] == item['product_id']), None)
        if not product:
            continue
        price = float(product['price'])
        disc_pct = float(product.get('discount', 0))
        final_price = price * (1 - disc_pct / 100)
        subtotal += price * item['qty']
        total_discount += (price - final_price) * item['qty']
        items.append({
            'product_id': product['id'],
            'name': product['name'],
            'price': price,
            'discount': disc_pct,
            'final_price': final_price,
            'qty': item['qty'],
            'line_total': final_price * item['qty'],
        })

    promo_discount = 0
    if promo_code:
        promo = next((p for p in promo_data if p['code'].upper() == promo_code.upper()), None)
        if promo:
            if promo['type'] == 'percent':
                promo_discount = (subtotal - total_discount) * float(promo['value']) / 100
            else:
                promo_discount = float(promo['value'])

    after_disc = subtotal - total_discount - promo_discount
    tax = after_disc * 0.11
    grand_total = after_disc + tax

    payment_method = request.form.get('payment_method', 'cash')
    installment = request.form.get('installment', '')
    try:
        cash_given = float(request.form.get('cash_given', grand_total) or grand_total)
    except ValueError:
        cash_given = grand_total

    change = cash_given - grand_total if payment_method == 'cash' else 0

    trx = {
        'id': str(uuid.uuid4()),
        'invoice_no': f"INV-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        'date': datetime.now().isoformat(),
        'items': items,
        'subtotal': subtotal,
        'discount': total_discount,
        'promo_code': promo_code,
        'promo_discount': promo_discount,
        'tax': tax,
        'grand_total': grand_total,
        'payment_method': payment_method,
        'installment': installment,
        'cash_given': cash_given,
        'change': change,
    }

    transactions = read_json('transactions.json')
    transactions.append(trx)
    write_json('transactions.json', transactions)

    session.pop('cart', None)
    session.pop('promo_code', None)

    return jsonify({
        'success': True,
        'transaction_id': trx['id'],
        'invoice_no': trx['invoice_no'],
    })