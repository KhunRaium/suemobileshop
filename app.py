import os
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'phone_shop_secret_key_2026'

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'shop.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

UPLOAD_FOLDER = os.path.join('static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

db = SQLAlchemy(app)

# --- ADMIN FIXED CREDENTIALS (အဆင်ပြေမယ့် နာမည်နဲ့ လျှို့ဝှက်နံပါတ် ပြောင်းလဲနိုင်သည်) ---
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- DATABASE MODELS ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False, unique=True)
    email = db.Column(db.String(100), nullable=False, unique=True)
    password = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=False)
    orders = db.relationship('Order', backref='user', lazy=True)
    services = db.relationship('ServiceRequest', backref='user', lazy=True)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    products = db.relationship('Product', backref='category', lazy=True)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text, nullable=True)
    image_file = db.Column(db.String(200), nullable=True)
    is_soldout = db.Column(db.Boolean, default=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    payment_method = db.Column(db.String(50))
    customer_phone = db.Column(db.String(20))
    transaction_id = db.Column(db.String(100))
    product = db.relationship('Product')

class ServiceRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    phone_model = db.Column(db.String(100), nullable=False)
    issue_description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(50), default="Pending")
    estimated_cost = db.Column(db.Integer, default=0)
    admin_note = db.Column(db.Text, nullable=True)

# --- USER ROUTES ---
@app.route('/')
def index():
    products = Product.query.all()
    categories = Category.query.all()
    return render_template('index.html', products=products, categories=categories)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            flash('Username သို့မဟုတ် Email ရှိနှင့်ပြီးသားဖြစ်သည်!', 'danger')
            return redirect(url_for('register'))
            
        new_user = User(username=username, email=email, password=password, phone=phone, address=address)
        db.session.add(new_user)
        db.session.commit()
        flash('အကောင့်ဖွင့်ခြင်း အောင်မြင်ပါသည်။ Login ဝင်နိုင်ပါပြီ။', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username, password=password).first()
        if user:
            session['user_id'] = user.id
            session['username'] = user.username
            session['is_admin'] = False # User အဖြစ်သတ်မှတ်ခြင်း
            flash('Login ဝင်ရောက်မှု အောင်မြင်သည်!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('Username သို့မဟုတ် Password မှားယွင်းနေပါသည်။', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('အကောင့်မှ ထွက်ပြီးပါပြီ။', 'info')
    return redirect(url_for('index'))

@app.route('/checkout/<int:product_id>', methods=['GET', 'POST'])
def checkout(product_id):
    if 'user_id' not in session:
        flash('ပစ္စည်းဝယ်ယူရန်အတွက် ဦးစွာ Login ဝင်ပေးပါရန်။', 'warning')
        return redirect(url_for('login', next=request.url))
        
    product = Product.query.get_or_404(product_id)
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        payment_method = request.form.get('payment_method')
        customer_phone = request.form.get('customer_phone')
        transaction_id = request.form.get('transaction_id')
        
        new_order = Order(user_id=user.id, product_id=product.id, payment_method=payment_method, customer_phone=customer_phone, transaction_id=transaction_id)
        product.is_soldout = True
        
        db.session.add(new_order)
        db.session.commit()
        return render_template('payment_success.html', user=user, product=product)
        
    return render_template('checkout.html', product=product)

@app.route('/service-request', methods=['GET', 'POST'])
def service_request():
    if 'user_id' not in session:
        flash('ဖုန်းပြင်ဖောင်တင်ရန်အတွက် ဦးစွာ Login ဝင်ပေးပါရန်။', 'warning')
        return redirect(url_for('login', next=request.url))
        
    if request.method == 'POST':
        phone_model = request.form.get('phone_model')
        issue_description = request.form.get('issue_description')
        
        new_request = ServiceRequest(user_id=session['user_id'], phone_model=phone_model, issue_description=issue_description)
        db.session.add(new_request)
        db.session.commit()
        flash('ဖုန်းပြင်ဆင်ခွင့်ဖောင် တင်သွင်းမှု အောင်မြင်ပါသည်။ ဆိုင်မှ စစ်ဆေးပြီး ကုန်ကျစရိတ် ပြန်လည်ဖြေကြားပေးပါမည်။', 'success')
        return redirect(url_for('my_services'))
        
    return render_template('service_form.html')

@app.route('/my-services')
def my_services():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    requests = ServiceRequest.query.filter_by(user_id=session['user_id']).all()
    return render_template('my_services.html', requests=requests)


# --- ADMIN AUTHENTICATION ROUTES (အသစ်) ---

# Admin Login စာမျက်နှာ
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # ကုဒ်ထိပ်မှာ သတ်မှတ်ခဲ့တဲ့ admin & admin123 ကို စစ်ဆေးခြင်း
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['is_admin'] = True
            session['username'] = "Admin"
            flash('Admin Panel သို့ ဝင်ရောက်မှု အောင်မြင်ပါသည်!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Admin အချက်အလက်များ မှားယွင်းနေပါသည်။', 'danger')
            
    return render_template('admin_login.html')


# --- ADMIN MANAGEMENT ROUTES (ကာကွယ်ထားပြီး) ---

@app.route('/admin')
def admin_dashboard():
    # Admin ဝင်မထားရင် Dashboard ပေးမကြည့်ဘဲ Login ဆီ မောင်းထုတ်မည်
    if not session.get('is_admin'):
        flash('Admin Dashboard သို့ ဝင်ရောက်ရန် ဦးစွာ Admin Login ဝင်ပါ။', 'danger')
        return redirect(url_for('admin_login'))
        
    products = Product.query.all()
    categories = Category.query.all()
    orders = Order.query.all()
    services = ServiceRequest.query.all()
    return render_template('admin_dashboard.html', products=products, categories=categories, orders=orders, services=services)

@app.route('/admin/add-category', methods=['POST'])
def add_category():
    if not session.get('is_admin'): return redirect(url_for('admin_login'))
    name = request.form.get('category_name')
    if name:
        new_cat = Category(name=name.strip())
        db.session.add(new_cat)
        db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/add-product', methods=['GET', 'POST'])
def add_product():
    if not session.get('is_admin'): return redirect(url_for('admin_login'))
    if request.method == 'POST':
        name = request.form.get('name')
        price = request.form.get('price')
        description = request.form.get('description')
        category_id = request.form.get('category_id')
        file = request.files.get('image_file')
        filename = 'default_phone.jpg'
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        new_product = Product(name=name, price=int(price), description=description, image_file=filename, category_id=int(category_id))
        db.session.add(new_product)
        db.session.commit()
        return redirect(url_for('admin_dashboard'))
    categories = Category.query.all()
    return render_template('add_product.html', categories=categories)

@app.route('/admin/toggle-soldout/<int:product_id>')
def toggle_soldout(product_id):
    if not session.get('is_admin'): return redirect(url_for('admin_login'))
    product = Product.query.get_or_404(product_id)
    product.is_soldout = not product.is_soldout
    db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reply-service/<int:service_id>', methods=['POST'])
def reply_service(service_id):
    if not session.get('is_admin'): return redirect(url_for('admin_login'))
    service = ServiceRequest.query.get_or_404(service_id)
    cost = request.form.get('estimated_cost')
    note = request.form.get('admin_note')
    
    service.estimated_cost = int(cost)
    service.admin_note = note
    service.status = "Replied"
    db.session.commit()
    flash('ပြင်ဆင်ခ စရိတ်အား Reply ပြန်ကြားပြီးပါပြီ။', 'success')
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    with app.app_context():
        db.create_all()
    
    # ရင်တာနက်ပေါ်တင်ရင် ဒါမျိုး host နဲ့ port သတ်မှတ်ပေးရပါတယ်
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)