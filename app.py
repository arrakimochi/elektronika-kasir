"""
app.py - Entry point aplikasi Kasir Elektronik
Menggunakan Flask + Blueprint + JSON storage
"""
import os
from flask import Flask, redirect, url_for, session


def create_app():
    """Factory untuk membuat instance Flask"""
    app = Flask(__name__)
    app.secret_key = os.environ.get('SECRET_KEY', 'kasir-elektronik-secret-2024')
    app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # Maks 5MB upload

    # --- Register Blueprints ---
    from blueprints.auth import auth_bp
    from blueprints.products import products_bp
    from blueprints.cart import cart_bp
    from blueprints.transactions import transactions_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(transactions_bp)

    # --- Root redirect ---
    @app.route('/')
    def index():
        if session.get('logged_in'):
            return redirect(url_for('products.dashboard'))
        return redirect(url_for('auth.login'))

    # --- Custom Jinja filter: format rupiah ---
    @app.template_filter('rupiah')
    def rupiah_filter(value):
        try:
            return "Rp " + f"{int(float(value)):,}".replace(',', '.')
        except Exception:
            return value

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)