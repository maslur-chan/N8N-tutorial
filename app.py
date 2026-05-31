from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3

app = Flask(__name__)

def init_db():
    conn = sqlite3.connect('cashier.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            total_amount REAL NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS transaction_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id INTEGER,
            product_id INTEGER,
            quantity INTEGER,
            price_at_time REAL,
            FOREIGN KEY (transaction_id) REFERENCES transactions (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect('cashier.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/products')
def api_products():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products').fetchall()
    conn.close()
    return jsonify([dict(ix) for ix in products])

@app.route('/checkout', methods=['POST'])
def checkout():
    data = request.get_json()
    items = data['items']
    total = data['total']

    conn = get_db_connection()
    try:
        # Create transaction
        cur = conn.cursor()
        cur.execute('INSERT INTO transactions (total_amount) VALUES (?)', (total,))
        transaction_id = cur.lastrowid

        # Add items and update stock
        for item in items:
            cur.execute('''
                INSERT INTO transaction_items (transaction_id, product_id, quantity, price_at_time)
                VALUES (?, ?, ?, ?)
            ''', (transaction_id, item['id'], item['quantity'], item['price']))

            cur.execute('UPDATE products SET stock = stock - ? WHERE id = ?',
                        (item['quantity'], item['id']))

        conn.commit()
        return jsonify({'success': True})
    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': str(e)})
    finally:
        conn.close()

@app.route('/products')
def products():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products').fetchall()
    conn.close()
    return render_template('products.html', products=products)

@app.route('/add_product', methods=['POST'])
def add_product():
    name = request.form['name']
    price = request.form['price']
    stock = request.form['stock']

    conn = get_db_connection()
    conn.execute('INSERT INTO products (name, price, stock) VALUES (?, ?, ?)',
                 (name, price, stock))
    conn.commit()
    conn.close()
    return redirect(url_for('products'))

@app.route('/delete_product/<int:id>')
def delete_product(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM products WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('products'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
