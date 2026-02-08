from flask import (
    Flask, render_template_string, request,
    jsonify, session, redirect, url_for
)
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import json

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-12345'

# إعداد قاعدة البيانات SQLite
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///store.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# بيانات الأدمن
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


# ==================== Models ====================

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    price = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(100), nullable=False)
    stock = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    total = db.Column(db.Integer, nullable=False)
    date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    items_json = db.Column(db.Text, nullable=False)


# ==================== Templates ====================

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>متجر إلكتروني متكامل</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: "Segoe UI", Tahoma, Arial, sans-serif;
            min-height: 100vh;
            direction: rtl;
            color: #fff;
            overflow-x: hidden;
        }
        body::before {
            content: "";
            position: fixed;
            inset: 0;
            background: radial-gradient(circle at 0% 0%, #ff9ff3 0, transparent 55%),
                        radial-gradient(circle at 100% 0%, #54a0ff 0, transparent 55%),
                        radial-gradient(circle at 0% 100%, #5f27cd 0, transparent 55%),
                        radial-gradient(circle at 100% 100%, #ff6b6b 0, transparent 55%);
            z-index: -2;
            animation: floatBg 20s infinite alternate;
        }
        body::after {
            content: "";
            position: fixed;
            inset: 0;
            background: linear-gradient(135deg, rgba(15,15,40,0.9), rgba(10,10,30,0.9));
            z-index: -1;
        }
        @keyframes floatBg {
            0%   { transform: translate3d(0,0,0) scale(1); }
            100% { transform: translate3d(-40px, 20px,0) scale(1.1); }
        }

        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }

        header { 
            background: rgba(255,255,255,0.12);
            backdrop-filter: blur(16px);
            padding: 20px;
            border-radius: 20px;
            margin-bottom: 20px; 
            box-shadow: 0 15px 40px rgba(0,0,0,0.4); 
            display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 15px;
        }
        .logo { display:flex;flex-direction:column;align-items:flex-end;gap:3px; }
        .logo-main { font-size: 26px; font-weight: 800; color: #ffeaa7; }
        .logo-sub { font-size: 13px; color: #dfe6e9; }
        .cart-btn {
            background: linear-gradient(135deg,#6c5ce7,#00cec9);
            color: white; border: none; padding: 12px 24px; border-radius: 999px;
            cursor: pointer; font-size: 15px; font-weight: 600;
            display: flex; align-items: center; gap: 8px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.4);
        }
        .cart-btn span { background:#2d3436; padding:3px 10px; border-radius:999px; }
        .admin-link { font-size:13px;text-decoration:none;color:#74b9ff;margin-top:5px;text-align:left; }

        .search-section { margin:20px 0 25px;display:flex;gap:10px;flex-wrap:wrap; }
        .search-input {
            flex:2;min-width:220px;padding:10px 16px;border-radius:999px;border:none;outline:none;
            font-size:14px;background:rgba(255,255,255,0.12);color:#fff;
        }
        .search-input::placeholder { color:#b2bec3; }
        .filter-select,.price-input,.sort-select {
            min-width:150px;padding:10px 16px;border-radius:999px;border:none;outline:none;
            font-size:13px;background:rgba(255,255,255,0.12);color:#fff;
        }
        .price-input{width:110px;}
        option{color:#000;}
        .reset-btn{
            padding:10px 18px;border-radius:999px;border:none;
            background:linear-gradient(135deg,#ff7675,#fd79a8);
            color:#fff;font-size:14px;cursor:pointer;
            box-shadow:0 8px 20px rgba(0,0,0,0.4);display:flex;align-items:center;gap:6px;
        }

        .products-grid{
            display:grid;
            grid-template-columns:repeat(auto-fill,minmax(250px,1fr));
            gap:20px;margin-bottom:30px;
        }
        .product-card{
            background:rgba(255,255,255,0.08);
            border-radius:20px;padding:18px;
            box-shadow:0 12px 30px rgba(0,0,0,0.4);
            transition:transform .25s,box-shadow .25s,background .25s;
            position:relative;overflow:hidden;
        }
        .product-card:hover{transform:translateY(-6px);box-shadow:0 18px 40px rgba(0,0,0,.6);background:rgba(255,255,255,.13);}
        .product-emoji{font-size:46px;text-align:center;margin-bottom:8px;}
        .product-name{font-size:18px;font-weight:bold;margin:5px 0;color:#ffeaa7;}
        .product-price{color:#81ecec;font-size:18px;font-weight:bold;margin:8px 0;}
        .product-category{background:rgba(0,0,0,.35);display:inline-block;padding:4px 12px;border-radius:999px;font-size:11px;margin:5px 0;color:#dfe6e9;}
        .stock{color:#55efc4;font-size:13px;margin-top:4px;}
        .add-btn{
            background:linear-gradient(135deg,#00b894,#00cec9);
            color:#fff;border:none;padding:10px 16px;border-radius:12px;
            cursor:pointer;width:100%;margin-top:10px;font-size:14px;font-weight:600;
        }

        .empty-state{text-align:center;padding:40px 0;font-size:17px;color:#dfe6e9;}

        .cart-panel{
            position:fixed;left:-420px;top:0;width:420px;height:100%;
            background:#111320;box-shadow:-5px 0 30px rgba(0,0,0,.8);
            padding:20px;transition:left .3s;overflow-y:auto;z-index:1000;
        }
        .cart-panel.open{left:0;}
        .cart-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;padding-bottom:15px;border-bottom:1px solid rgba(255,255,255,.1);}
        .close-btn{background:#ff4757;color:#fff;border:none;padding:8px 15px;border-radius:999px;cursor:pointer;}
        .cart-item{background:rgba(255,255,255,.06);padding:12px;border-radius:12px;margin-bottom:12px;font-size:14px;}
        .cart-total{background:linear-gradient(135deg,#6c5ce7,#74b9ff);color:#fff;padding:18px;border-radius:14px;margin:18px 0;font-size:18px;font-weight:bold;text-align:center;}
        .checkout-btn{background:linear-gradient(135deg,#00b894,#00cec9);color:#fff;border:none;padding:14px;border-radius:14px;cursor:pointer;width:100%;font-size:15px;font-weight:bold;}
        .overlay{position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,.5);display:none;z-index:999;}
        .overlay.show{display:block;}
        .success-message{background:#00b894;color:#fff;padding:12px;border-radius:999px;margin:10px 0 20px;text-align:center;display:none;font-size:14px;}
        .qty-controls{display:flex;align-items:center;gap:8px;margin:10px 0 4px;}
        .qty-btn{background:#6c5ce7;color:#fff;border:none;width:26px;height:26px;border-radius:6px;cursor:pointer;font-weight:bold;}
        @media (max-width:768px){.cart-panel{width:100%;}}
    </style>
</head>
<body>
    <div class="overlay" id="overlay" onclick="closeCart()"></div>

    <div class="container">
        <header>
            <div class="logo">
                <div class="logo-main">🛒 المتجر الإلكتروني المحترف</div>
                <div class="logo-sub">لوحة تحكم + سلة + فلاتر متقدمة</div>
                <a href="{{ url_for('login') }}" class="admin-link">دخول الأدمن / لوحة التحكم</a>
            </div>
            <button class="cart-btn" onclick="openCart()">
                🛍 السلة <span id="cart-count">0</span>
            </button>
        </header>

        <div class="search-section">
            <input id="search-input" class="search-input" type="text"
                   placeholder="ابحث عن منتج بالاسم..." oninput="applyFilters()">
            <select id="category-filter" class="filter-select" onchange="applyFilters()">
                <option value="">كل الأقسام</option>
                {% for cat in categories %}
                <option value="{{ cat }}">{{ cat }}</option>
                {% endfor %}
            </select>
            <input id="min-price" class="price-input" type="number" placeholder="أقل سعر" oninput="applyFilters()">
            <input id="max-price" class="price-input" type="number" placeholder="أعلى سعر" oninput="applyFilters()">
            <select id="sort-select" class="sort-select" onchange="applyFilters()">
                <option value="">الترتيب</option>
                <option value="price_asc">السعر من الأقل للأعلى</option>
                <option value="price_desc">السعر من الأعلى للأقل</option>
                <option value="newest">الأحدث</option>
            </select>
            <button class="reset-btn" onclick="resetFilters()">🔁 تصفية جديدة</button>
        </div>

        <div class="success-message" id="success-msg">تم إضافة المنتج للسلة ✓</div>

        <div id="products-grid" class="products-grid"></div>
    </div>

    <div class="cart-panel" id="cart-panel">
        <div class="cart-header">
            <h2>🛒 سلة المشتريات</h2>
            <button class="close-btn" onclick="closeCart()">✕</button>
        </div>
        <div id="cart-items"></div>
        <div class="cart-total" id="cart-total">الإجمالي: 0 جنيه</div>
        <button class="checkout-btn" onclick="checkout()">إتمام الطلب 🎉</button>
    </div>

    <script>
        // بيانات المنتجات من الباك إند (أنضف استخدام لـ tojson)
        const products = {{ products|tojson }};
        let filteredProducts = [...products];
        let cart = [];

        function renderProducts(list) {
            const grid = document.getElementById('products-grid');
            const data = list || filteredProducts;

            if (!data.length) {
                grid.innerHTML = '<div class="empty-state">لا توجد منتجات مطابقة لفلتر البحث الحالي 👀</div>';
                return;
            }

            grid.innerHTML = data.map(p => `
                <div class="product-card">
                    <div class="product-emoji">📦</div>
                    <div class="product-name">${p.name}</div>
                    <div class="product-category">${p.category}</div>
                    <div class="product-price">${Number(p.price).toLocaleString()} جنيه</div>
                    <div class="stock">متوفر: ${p.stock} قطعة</div>
                    <button class="add-btn" onclick="addToCart(${p.id})">أضف للسلة</button>
                </div>
            `).join('');
        }

        function applyFilters() {
            const q   = document.getElementById('search-input').value.trim().toLowerCase();
            const cat = document.getElementById('category-filter').value;
            const min = document.getElementById('min-price').value;
            const max = document.getElementById('max-price').value;
            const sort = document.getElementById('sort-select').value;

            filteredProducts = products.filter(p => {
                const price = Number(p.price);
                const nameMatch = p.name.toLowerCase().includes(q);
                const catMatch  = !cat || p.category === cat;
                const minMatch  = !min || price >= Number(min);
                const maxMatch  = !max || price <= Number(max);
                return nameMatch && catMatch && minMatch && maxMatch;
            });

            if (sort === "price_asc") {
                filteredProducts.sort((a,b) => Number(a.price) - Number(b.price));
            } else if (sort === "price_desc") {
                filteredProducts.sort((a,b) => Number(b.price) - Number(a.price));
            } else if (sort === "newest") {
                filteredProducts.sort((a,b) => new Date(b.created_at) - new Date(a.created_at));
            }

            renderProducts(filteredProducts);
        }

        function resetFilters() {
            document.getElementById('search-input').value = "";
            document.getElementById('category-filter').value = "";
            document.getElementById('min-price').value = "";
            document.getElementById('max-price').value = "";
            document.getElementById('sort-select').value = "";
            filteredProducts = [...products];
            renderProducts(filteredProducts);
        }

        function addToCart(productId) {
            const id = Number(productId);
            const product = products.find(p => Number(p.id) === id);
            if (!product) {
                alert("منتج غير موجود!");
                return;
            }

            // ممنوع تضيف لو المخزون صفر
            if (product.stock <= 0) {
                alert("لا يوجد مخزون كافي!");
                return;
            }

            let item = cart.find(i => i.id === id);
            if (item) {
                if (item.qty < product.stock) {
                    item.qty += 1;
                    product.stock -= 1;      // قلل المخزون الظاهر
                } else {
                    alert("لا يوجد مخزون كافي!");
                    return;
                }
            } else {
                item = {
                    id: id,
                    name: product.name,
                    price: Number(product.price),
                    category: product.category,
                    stock: product.stock,
                    qty: 1
                };
                cart.push(item);
                product.stock -= 1;          // أول قطعة
            }

            updateCart();
            applyFilters();  // عشان الكروت تتحدث برقم المخزون الجديد
            showSuccess();
        }

        function updateCart() {
            const count = cart.reduce((sum, item) => sum + item.qty, 0);
            document.getElementById('cart-count').textContent = count;

            const cartItems = document.getElementById('cart-items');
            if (!cart.length) {
                cartItems.innerHTML = '<p style="color:#b2bec3;font-size:14px;">السلة فارغة حاليًا.</p>';
            } else {
                cartItems.innerHTML = cart.map((item, index) => `
                    <div class="cart-item">
                        <div style="font-weight:bold;margin-bottom:4px;">${item.name}</div>
                        <div style="color:#81ecec;font-weight:bold;">${item.price.toLocaleString()} جنيه</div>
                        <div class="qty-controls">
                            <button class="qty-btn" onclick="changeQty(${index}, -1)">-</button>
                            <span style="font-weight:bold;">${item.qty}</span>
                            <button class="qty-btn" onclick="changeQty(${index}, 1)">+</button>
                            <button class="qty-btn" style="background:#ff7675;" onclick="removeItem(${index})">🗑</button>
                        </div>
                        <div style="margin-top:4px;font-weight:bold;">المجموع: ${(item.price * item.qty).toLocaleString()} جنيه</div>
                    </div>
                `).join('');
            }

            const total = cart.reduce((sum, item) => sum + (item.price * item.qty), 0);
            document.getElementById('cart-total').textContent =
                `الإجمالي: ${total.toLocaleString()} جنيه`;
        }

        function changeQty(index, change) {
            const item = cart[index];
            if (!item) return;

            const product = products.find(p => Number(p.id) === Number(item.id));
            if (!product) return;

            if (change > 0) {
                // زيادة الكمية من السلة = لازم يكون فيه مخزون فعلي
                if (product.stock <= 0) {
                    alert("لا يوجد مخزون كافي!");
                    return;
                }
                item.qty += 1;
                product.stock -= 1;
            } else if (change < 0) {
                item.qty -= 1;
                product.stock += 1; // رجّع للمخزون
                if (item.qty <= 0) {
                    cart.splice(index, 1);
                }
            }

            updateCart();
            applyFilters();
        }

        function removeItem(index) {
            const item = cart[index];
            if (item) {
                const product = products.find(p => Number(p.id) === Number(item.id));
                if (product) {
                    product.stock += item.qty; // رجّع كل الكمية للمخزون
                }
            }
            cart.splice(index, 1);
            updateCart();
            applyFilters();
        }

        function openCart() {
            document.getElementById('cart-panel').classList.add('open');
            document.getElementById('overlay').classList.add('show');
        }
        function closeCart() {
            document.getElementById('cart-panel').classList.remove('open');
            document.getElementById('overlay').classList.remove('show');
        }
        function showSuccess() {
            const msg = document.getElementById('success-msg');
            msg.style.display = 'block';
            setTimeout(() => msg.style.display = 'none', 2000);
        }

        async function checkout() {
            if (!cart.length) {
                alert("السلة فارغة!");
                return;
            }

            const response = await fetch("/checkout", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({cart: cart})
            });

            const result = await response.json();
            if (result.success) {

                // قلل المخزون في الواجهة حسب الكمية اللي اتأكدت فعلاً
                cart.forEach(cartItem => {
                    const p = products.find(p => Number(p.id) === Number(cartItem.id));
                    if (p) {
                        // هنا المفروض أصلاً المخزون متظبط من قبل، بس نضمن عدم السالب
                        p.stock = Math.max(0, Number(p.stock));
                    }
                });

                filteredProducts = [...products];
                applyFilters();

                alert(`✅ تم تأكيد الطلب!\\nرقم الطلب: ${result.order_id}\\nالإجمالي: ${result.total.toLocaleString()} جنيه`);
                cart = [];
                updateCart();
                closeCart();
            } else {
                alert(result.error || "حدث خطأ أثناء تنفيذ الطلب");
            }
        }

        // أول تحميل
        renderProducts(filteredProducts);
    </script>
</body>
</html>
'''

LOGIN_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>تسجيل دخول الأدمن</title>
    <style>
        body{font-family:Arial,sans-serif;background:linear-gradient(135deg,#2d3436,#000);min-height:100vh;display:flex;align-items:center;justify-content:center;direction:rtl;}
        .card{background:#111320;padding:30px;border-radius:18px;box-shadow:0 15px 40px rgba(0,0,0,.6);width:360px;color:#fff;}
        h2{margin-bottom:20px;text-align:center;color:#ffeaa7;}
        label{display:block;margin-bottom:5px;font-size:14px;}
        input[type=text],input[type=password]{width:100%;padding:10px 12px;margin-bottom:15px;border-radius:10px;border:1px solid #2d3436;outline:none;background:#1e2336;color:#fff;}
        button{width:100%;padding:10px;border-radius:10px;border:none;cursor:pointer;background:linear-gradient(135deg,#6c5ce7,#00cec9);color:#fff;font-size:15px;font-weight:bold;}
        .error{color:#ff7675;margin-bottom:10px;text-align:center;font-size:14px;}
        .back-link{display:block;margin-top:15px;text-align:center;text-decoration:none;font-size:14px;color:#74b9ff;}
    </style>
</head>
<body>
    <div class="card">
        <h2>تسجيل دخول الأدمن</h2>
        {% if error %}<div class="error">{{ error }}</div>{% endif %}
        <form method="post">
            <label>اسم المستخدم</label>
            <input type="text" name="username" required>
            <label>كلمة المرور</label>
            <input type="password" name="password" required>
            <button type="submit">دخول</button>
        </form>
        <a href="{{ url_for('home') }}" class="back-link">⬅ العودة للمتجر</a>
    </div>
</body>
</html>
'''

ADMIN_ORDERS_TEMPLATE = '''
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>لوحة تحكم الأدمن</title>
    <style>
        body{font-family:Arial,sans-serif;background:#f4f6f9;direction:rtl;}
        .container{max-width:1200px;margin:30px auto;background:#fff;padding:20px 25px;border-radius:15px;box-shadow:0 5px 20px rgba(0,0,0,.1);}
        header{display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;}
        h1{font-size:22px;color:#333;}
        .btn{padding:8px 14px;border-radius:8px;border:none;cursor:pointer;font-size:14px;}
        .btn-logout{background:#ff4757;color:#fff;}
        .btn-back{background:#667eea;color:#fff;margin-left:10px;}
        h2{margin-top:10px;margin-bottom:10px;}
        table{width:100%;border-collapse:collapse;margin-top:10px;margin-bottom:25px;}
        th,td{padding:8px;border-bottom:1px solid #eee;text-align:right;vertical-align:top;font-size:14px;}
        th{background:#f0f2f5;}
        .order-items{font-size:13px;color:#555;}
        .badge{display:inline-block;padding:2px 8px;border-radius:10px;background:#e9f5ff;font-size:12px;margin-left:5px;}
        .total{font-weight:bold;color:#667eea;}
        .empty{text-align:center;padding:15px 0;font-size:14px;color:#777;}
        .product-form{margin-top:5px;display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;}
        .product-form input{padding:6px 8px;border-radius:6px;border:1px solid #ccc;}
        .btn-add{margin-top:8px;background:#27ae60;color:#fff;}
        .tag{display:inline-block;padding:3px 8px;border-radius:999px;background:#f1f2f6;font-size:11px;margin-left:4px;}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>⚙️ لوحة تحكم الأدمن</h1>
            <div>
                <a href="{{ url_for('home') }}"><button class="btn btn-back">⬅ المتجر</button></a>
                <a href="{{ url_for('logout') }}"><button class="btn btn-logout">تسجيل خروج</button></a>
            </div>
        </header>

        <h2>📦 المنتجات</h2>
        {% if products %}
        <table>
            <thead><tr><th>المنتج</th><th>القسم</th><th>السعر</th><th>المخزون</th></tr></thead>
            <tbody>
                {% for p in products %}
                <tr>
                    <td>{{ p.name }}</td>
                    <td>{{ p.category }}</td>
                    <td>{{ "{:,}".format(p.price) }} جنيه</td>
                    <td>{{ p.stock }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        {% else %}<div class="empty">لا توجد منتجات.</div>{% endif %}

        <h3>➕ إضافة منتج جديد</h3>
        {% if msg %}<div style="color:#27ae60;font-size:13px;margin-bottom:6px;">{{ msg }}</div>{% endif %}
        <form method="post" action="{{ url_for('add_product') }}">
            <div class="product-form">
                <input type="text" name="name" placeholder="اسم المنتج" required>
                <input type="text" name="category" placeholder="القسم" required>
                <input type="number" name="price" placeholder="السعر" required>
                <input type="number" name="stock" placeholder="المخزون" required>
            </div>
            <button class="btn btn-add" type="submit">حفظ المنتج</button>
        </form>

        <h2>📋 الطلبات</h2>
        {% if orders %}
        <table>
            <thead><tr><th>رقم الطلب</th><th>التاريخ</th><th>الإجمالي</th><th>المنتجات</th></tr></thead>
            <tbody>
                {% for order in orders %}
                <tr>
                    <td>#{{ order.id }}</td>
                    <td>{{ order.date }}</td>
                    <td class="total">{{ "{:,}".format(order.total) }} جنيه</td>
                    <td class="order-items">
                        {% for item in order.items %}
                        <div>
                            <span class="badge">{{ item.qty }} ×</span>
                            {{ item.name }} - {{ "{:,}".format(item.price) }} جنيه
                            <span class="tag">{{ item.category }}</span>
                        </div>
                        {% endfor %}
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        {% else %}<div class="empty">لا توجد طلبات حتى الآن.</div>{% endif %}
    </div>
</body>
</html>
'''


# ============= Helper + DB init =============

def login_required(view_func):
    def wrapper(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('login'))
        return view_func(*args, **kwargs)

    wrapper.__name__ = view_func.__name__
    return wrapper


db_initialized = False


@app.before_request
def setup_db():
    global db_initialized
    if not db_initialized:
        db.drop_all()
        db.create_all()

        if Product.query.count() == 0:
            initial_products = [
                {'name': 'لابتوب Dell XPS', 'price': 35000, 'category': 'إلكترونيات', 'stock': 7},
                {'name': 'هاتف iPhone 15', 'price': 42000, 'category': 'إلكترونيات', 'stock': 12},
                {'name': 'سماعات AirPods Pro', 'price': 8000, 'category': 'صوتيات', 'stock': 20},
                {'name': 'ساعة ذكية Apple Watch', 'price': 12000, 'category': 'إكسسوارات', 'stock': 15},
                {'name': 'كاميرا Canon DSLR', 'price': 28000, 'category': 'تصوير', 'stock': 6},
                {'name': 'كيبورد ميكانيكال', 'price': 2500, 'category': 'إكسسوارات', 'stock': 30},
                {'name': 'ماوس ألعاب', 'price': 1800, 'category': 'إكسسوارات', 'stock': 25},
                {'name': 'سماعات بلوتوث JBL', 'price': 3500, 'category': 'صوتيات', 'stock': 18},
            ]
            for p in initial_products:
                db.session.add(Product(
                    name=p['name'],
                    price=p['price'],
                    category=p['category'],
                    stock=p['stock'],
                ))
            db.session.commit()
        db_initialized = True


# ============= Routes =============

@app.route('/')
def home():
    products = Product.query.order_by(Product.created_at.desc()).all()
    categories = sorted({p.category for p in products})
    products_data = [
        {
            'id': p.id,
            'name': p.name,
            'price': p.price,
            'category': p.category,
            'stock': p.stock,
            'created_at': p.created_at.isoformat()
        } for p in products
    ]
    return render_template_string(
        HTML_TEMPLATE,
        products=products_data,
        categories=categories
    )


@app.route('/checkout', methods=['POST'])
def checkout():
    data = request.get_json() or {}
    cart = data.get('cart', [])

    if not cart:
        return jsonify({'success': False, 'error': 'السلة فارغة!'}), 400

    total = 0
    for item in cart:
        product = Product.query.get(item['id'])
        if not product:
            return jsonify({'success': False, 'error': 'منتج غير موجود!'}), 400
        if product.stock < item['qty']:
            return jsonify({'success': False, 'error': f'المخزون غير كاف للمنتج: {product.name}'}), 400
        total += product.price * item['qty']

    order = Order(
        total=total,
        items_json=json.dumps(cart, ensure_ascii=False)
    )
    db.session.add(order)

    for item in cart:
        product = Product.query.get(item['id'])
        product.stock -= item['qty']

    db.session.commit()

    return jsonify({'success': True, 'order_id': order.id, 'total': total})


@app.route('/orders')
def orders_json():
    orders = Order.query.order_by(Order.date.desc()).all()
    data = []
    for o in orders:
        data.append({
            'id': o.id,
            'total': o.total,
            'date': o.date.strftime('%Y-%m-%d %H:%M:%S'),
            'items': json.loads(o.items_json)
        })
    return jsonify({'orders': data})


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(url_for('admin_panel'))
        else:
            return render_template_string(LOGIN_TEMPLATE, error="بيانات الدخول غير صحيحة!")

    return render_template_string(LOGIN_TEMPLATE, error=None)


@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('login'))


@app.route('/admin', methods=['GET'])
@login_required
def admin_panel():
    products = Product.query.order_by(Product.created_at.desc()).all()
    orders = Order.query.order_by(Order.date.desc()).all()
    orders_data = []
    for o in orders:
        items = json.loads(o.items_json)
        orders_data.append({
            'id': o.id,
            'total': o.total,
            'date': o.date.strftime('%Y-%m-%d %H:%M:%S'),
            'items': items
        })
    return render_template_string(
        ADMIN_ORDERS_TEMPLATE,
        products=products,
        orders=orders_data,
        msg=None
    )


@app.route('/admin/add-product', methods=['POST'])
@login_required
def add_product():
    name = request.form.get('name', '').strip()
    category = request.form.get('category', '').strip()
    price = request.form.get('price')
    stock = request.form.get('stock')

    if not name or not category or not price or not stock:
        msg = "برجاء ملء كل الحقول."
    else:
        try:
            price = int(price)
            stock = int(stock)
            db.session.add(Product(name=name, category=category, price=price, stock=stock))
            db.session.commit()
            msg = "تم إضافة المنتج بنجاح ✅"
        except ValueError:
            msg = "السعر والمخزون يجب أن يكونا أرقام."

    products = Product.query.order_by(Product.created_at.desc()).all()
    orders = Order.query.order_by(Order.date.desc()).all()
    orders_data = []
    for o in orders:
        items = json.loads(o.items_json)
        orders_data.append({
            'id': o.id,
            'total': o.total,
            'date': o.date.strftime('%Y-%m-%d %H:%M:%S'),
            'items': items
        })
    return render_template_string(
        ADMIN_ORDERS_TEMPLATE,
        products=products,
        orders=orders_data,
        msg=msg
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)


