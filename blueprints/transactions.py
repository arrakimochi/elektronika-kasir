"""
blueprints/transactions.py
- Riwayat transaksi
- Detail invoice
- Export CSV/Excel/PDF
- Chatbot sederhana
- Manajemen promo
"""
import csv
import uuid
from functools import wraps
from datetime import datetime
from io import BytesIO, TextIOWrapper

from flask import (Blueprint, render_template, redirect, url_for, session,
                   jsonify, send_file, request)

from utils.storage import read_json, write_json

transactions_bp = Blueprint('transactions', __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def _rupiah(v):
    try:
        return "Rp " + f"{int(float(v)):,}".replace(',', '.')
    except Exception:
        return str(v)


# ---------- Riwayat ----------
@transactions_bp.route('/transactions')
@login_required
def history():
    transactions = read_json('transactions.json')
    transactions.reverse()
    return render_template('transactions.html', transactions=transactions)


# ---------- Detail Invoice ----------
@transactions_bp.route('/transactions/<tid>')
@login_required
def detail(tid):
    transactions = read_json('transactions.json')
    trx = next((t for t in transactions if t['id'] == tid), None)
    if not trx:
        return redirect(url_for('transactions.history'))
    return render_template('invoice.html', trx=trx)


# ---------- Export PDF ----------
@transactions_bp.route('/transactions/<tid>/export/pdf')
@login_required
def export_pdf(tid):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    transactions = read_json('transactions.json')
    trx = next((t for t in transactions if t['id'] == tid), None)
    if not trx:
        return redirect(url_for('transactions.history'))

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph(f"INVOICE {trx['invoice_no']}", styles['Title']))
    elements.append(Paragraph(f"Tanggal: {trx['date'][:19]}", styles['Normal']))
    elements.append(Paragraph(f"Metode Pembayaran: {trx['payment_method'].upper()}", styles['Normal']))
    elements.append(Spacer(1, 12))

    data = [['Produk', 'Qty', 'Harga', 'Total']]
    for item in trx['items']:
        data.append([
            item['name'],
            str(item['qty']),
            _rupiah(item['price']),
            _rupiah(item['line_total']),
        ])

    data.append(['', '', 'Subtotal', _rupiah(trx['subtotal'])])
    data.append(['', '', 'Diskon', '-' + _rupiah(trx['discount'])])
    if trx.get('promo_discount', 0) > 0:
        data.append(['', '', f"Promo {trx.get('promo_code', '')}", '-' + _rupiah(trx['promo_discount'])])
    data.append(['', '', 'Pajak', _rupiah(trx['tax'])])
    data.append(['', '', 'Grand Total', _rupiah(trx['grand_total'])])

    table = Table(data, colWidths=[200, 50, 120, 120])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return send_file(
        buffer,
        mimetype='application/pdf',
        download_name=f"invoice_{trx['invoice_no']}.pdf",
        as_attachment=True,
    )


# ---------- Export CSV ----------
@transactions_bp.route('/transactions/export/csv')
@login_required
def export_csv():
    transactions = read_json('transactions.json')
    buffer = BytesIO()
    wrapper = TextIOWrapper(buffer, encoding='utf-8', write_through=True)
    writer = csv.writer(wrapper)
    writer.writerow(['Invoice', 'Tanggal', 'Total', 'Metode', 'Status'])
    for t in transactions:
        writer.writerow([t['invoice_no'], t['date'][:19], t['grand_total'], t['payment_method'], 'Lunas'])
    wrapper.detach()
    buffer.seek(0)
    return send_file(
        buffer,
        mimetype='text/csv',
        download_name=f"transactions_{datetime.now().strftime('%Y%m%d')}.csv",
        as_attachment=True,
    )


# ---------- Export Excel ----------
@transactions_bp.route('/transactions/export/excel')
@login_required
def export_excel():
    from openpyxl import Workbook

    transactions = read_json('transactions.json')
    wb = Workbook()
    ws = wb.active
    ws.title = "Transaksi"
    ws.append(['Invoice', 'Tanggal', 'Total', 'Metode', 'Status'])
    for t in transactions:
        ws.append([t['invoice_no'], t['date'][:19], t['grand_total'], t['payment_method'], 'Lunas'])

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return send_file(
        buffer,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        download_name=f"transactions_{datetime.now().strftime('%Y%m%d')}.xlsx",
        as_attachment=True,
    )


# ---------- Chatbot Sederhana ----------
@transactions_bp.route('/api/chatbot', methods=['POST'])
def chatbot():
    data = request.get_json(silent=True) or {}
    message = str(data.get('message', '')).lower()

    response = ("Maaf, saya belum paham. Coba tanya tentang **produk**, **harga**, "
                "**promo**, **flash sale**, atau **metode pembayaran**.")

    if any(w in message for w in ['halo', 'hai', 'hi', 'assalam']):
        response = "Halo! 👋 Ada yang bisa saya bantu? Tanya produk, promo, atau cara bayar."
    elif 'promo' in message:
        promos = read_json('promo.json')
        if promos:
            plist = ', '.join([f"{p['code']} ({p.get('description', '')})" for p in promos])
            response = f"Promo aktif: {plist}"
        else:
            response = "Belum ada promo saat ini."
    elif 'produk' in message or 'barang' in message:
        products = read_json('products.json')
        response = f"Kami punya {len(products)} produk. Buka halaman Produk untuk detail & beli."
    elif 'flash sale' in message or 'flash' in message:
        products = [p for p in read_json('products.json') if p.get('flash_sale')]
        if products:
            names = ', '.join(p['name'] for p in products[:5])
            response = f"🔥 Flash Sale: {names}"
        else:
            response = "Belum ada flash sale."
    elif 'bayar' in message or 'pembayaran' in message:
        response = ("Kami menerima: Tunai, QRIS, Transfer, Debit, Kredit, OVO, DANA, "
                    "GoPay, ShopeePay. Cicilan 3/6/12/24 bulan tersedia.")
    elif 'cicilan' in message:
        response = "Cicilan tersedia 3, 6, 12, dan 24 bulan (khusus pembayaran Kredit)."
    elif 'pajak' in message or 'ppn' in message:
        response = "Pajak (PPN) sebesar 11% dari total setelah diskon."
    elif 'terima kasih' in message or 'makasih' in message:
        response = "Sama-sama! 😊 Senang bisa membantu."

    return jsonify({'response': response})


# ---------- Promo CRUD ----------
@transactions_bp.route('/promo')
@login_required
def promo_list():
    promos = read_json('promo.json')
    return render_template('promo.html', promos=promos)


@transactions_bp.route('/promo/add', methods=['POST'])
@login_required
def promo_add():
    promos = read_json('promo.json')
    promos.append({
        'id': str(uuid.uuid4()),
        'code': request.form.get('code', '').upper().strip(),
        'description': request.form.get('description', '').strip(),
        'type': request.form.get('type', 'percent'),
        'value': float(request.form.get('value', 0) or 0),
    })
    write_json('promo.json', promos)
    return redirect(url_for('transactions.promo_list'))


@transactions_bp.route('/promo/delete/<pid>', methods=['POST'])
@login_required
def promo_delete(pid):
    promos = read_json('promo.json')
    promos = [p for p in promos if p['id'] != pid]
    write_json('promo.json', promos)
    return redirect(url_for('transactions.promo_list'))