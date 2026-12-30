from re import fullmatch

from flask import Blueprint, request, render_template, flash, redirect, url_for, jsonify, session, \
    render_template_string, current_app
import time
import requests
from flask_login import login_user, current_user, login_required, logout_user
from extentions import login_manager
from models.cart import Cart
from models.comment import Comment
from models.comment_response import CommentResponse
from models.favorite import Favorite
from models.cart_item import CartItem
from models.email_varification import EmailVarification
from models.product import Product
from models.product_color import ProductColor
from models.user import User
from models.payment import Payment
from werkzeug.security import generate_password_hash, check_password_hash
from extentions import db
import random
import config
from urllib.parse import urljoin, urlparse, urlsplit
from utils.functions import send_message

app = Blueprint('user', __name__)


def _safe_local_redirect(target, fallback):
    if not target:
        return fallback
    host_url = urlparse(request.host_url)
    destination = urlparse(urljoin(request.host_url, target))
    if destination.scheme in ('http', 'https') and destination.netloc == host_url.netloc:
        return target
    return fallback


@login_manager.user_loader
def user_loader(user_id):
    return User.query.get(int(user_id))


@login_manager.unauthorized_handler
def unauthorized_handler():
    flash('info|اول باید وارد حساب کاربیت بشی')
    next_page = request.full_path
    return redirect(url_for('user.login', next_page=next_page))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if not current_user.is_authenticated:
        if request.method == 'GET':
            return render_template('user/login.html')
        else:
            next_page = request.form.get('next_page')
            next_page = _safe_local_redirect(next_page, url_for('user.panel'))
            email = request.form.get('email')
            password = request.form.get('password')

            if email and password:
                user = User.query.filter(User.email == email).first()
                if user and check_password_hash(user.password, password):
                    login_user(user)
                    flash(f'info|{user.email} عزیز خوش اومدی !')
                    return redirect(next_page)
                else:
                    flash('error|ایمیل یا رمز عبور اشتباه است')
                    return redirect(url_for('user.login'))

            else:
                flash('warning|لطفا تمام اطلاعات رو تکمیل کنید')
                return redirect(url_for('user.login'))
    else:
        return redirect(url_for('user.panel'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('user.panel'))

    if request.method == 'GET':
        return render_template('user/register.html')

    email = request.form.get('email')
    password = request.form.get('password')
    confirm_password = request.form.get('confirm_password')

    if not email or not password or not confirm_password:
        flash('warning|لطفا تمام اطلاعات را تکمیل کنید')
        return redirect(url_for('user.register'))

    if not email.endswith('@gmail.com') or len(email) <= 10:
        flash('error|لطفا یک ایمیل معتبر وارد کنید')
        return redirect(url_for('user.register'))

    user = User.query.filter_by(email=email).first()

    if user:
        flash('error|این ایمیل قبلاً ثبت شده است')
        return redirect(url_for('user.register'))

    if password != confirm_password:
        flash('error|رمز های عبور یکسان نیستند')
        return redirect(url_for('user.register'))

    now = time.time()

    email_verification = EmailVarification.query.filter_by(
        email=email,
        purpose='register'
    ).first()

    verification_code = str(random.randint(100000, 999999))

    if email_verification is None:

        email_verification = EmailVarification(
            email=email,
            password=generate_password_hash(password),
            code=generate_password_hash(verification_code),
            purpose='register',
            expires_at=now + 300,
            resend_at=now,
            attempts=0
        )

        db.session.add(email_verification)

    else:

        email_verification.password = generate_password_hash(password)
        email_verification.code = generate_password_hash(verification_code)
        email_verification.expires_at = now + 300
        email_verification.resend_at = now + 60
        email_verification.attempts = 0

    db.session.commit()

    session['email_verification_id'] = email_verification.id

    try:
        send_message(
            'تایید ثبت نام',
            email,
            f'''{render_template('send_email/send_code_for_forget_password.html', verification_code=verification_code)}'''
        )
    except:
        flash('error|ارسال کد تایید ناموفق بود. اتصال اینترنت خودرا برسی کنید')
        return redirect(url_for('user.register'))

    return redirect(url_for('user.verify_register'))


@app.route('/register/verify', methods=['GET', 'POST'])
def verify_register():
    verification_id = session.get('email_verification_id')

    if not verification_id:
        flash('error|درخواست ثبت نامی وجود ندارد')
        return redirect(url_for('user.register'))

    email_verification = db.session.get(
        EmailVarification,
        verification_id
    )

    if email_verification is None:
        session.pop('email_verification_id', None)

        flash('error|درخواست ثبت نام پیدا نشد')
        return redirect(url_for('user.register'))

    if email_verification.purpose != 'register':
        session.pop('email_verification_id', None)

        flash('error|درخواست نامعتبر است')
        return redirect(url_for('user.register'))

    if request.method == 'GET':
        return render_template(
            'user/check_code.html',
            email=email_verification.email
        )

    code = request.form.get('code')

    if not code:
        flash('لطفا کد را وارد کنید')
        return redirect(url_for('user.verify_register'))

    if time.time() > email_verification.expires_at:
        db.session.delete(email_verification)
        db.session.commit()

        session.pop('email_verification_id', None)

        flash('error|این کد منقضی شده است')
        return redirect(url_for('user.register'))

    if email_verification.attempts >= 5:
        db.session.delete(email_verification)
        db.session.commit()

        session.pop('email_verification_id', None)

        flash('error|تعداد تلاش‌های شما بیش از حد مجاز است')
        return redirect(url_for('user.register'))

    if not check_password_hash(
            email_verification.code,
            code
    ):
        email_verification.attempts += 1
        db.session.commit()

        flash('error|کد وارد شده اشتباه است')
        return redirect(url_for('user.verify_register'))

    user = User.query.filter_by(
        email=email_verification.email
    ).first()

    if user:
        db.session.delete(email_verification)
        db.session.commit()

        session.pop('email_verification_id', None)

        flash('error|این ایمیل قبلاً ثبت شده است')
        return redirect(url_for('user.login'))

    new_user = User(
        email=email_verification.email,
        password=email_verification.password,
    )

    db.session.add(new_user)

    db.session.delete(email_verification)

    db.session.commit()

    session.pop('email_verification_id', None)

    login_user(new_user)

    return redirect(url_for('user.panel'))


@app.route('/login/forget-password', methods=['GET', 'POST'])
def forget_password():
    if current_user.is_authenticated:
        return redirect(url_for('user.panel'))

    if request.method == 'GET':
        return render_template('user/forget_password.html')

    email = request.form.get('email')

    if not email:
        flash('warning|لطفا ایمیل خود را وارد کنید')
        return redirect(url_for('user.forget_password'))

    user = User.query.filter_by(email=email).first()

    if user is None:
        flash('error|حسابی با این ایمیل وجود ندارد')
        return redirect(url_for('user.forget_password'))

    return redirect(
        url_for('user.send_code')
        + f'?email={email}'
    )


@app.route('/login/forget-password/send-code', methods=['POST'])
def send_code():
    if current_user.is_authenticated:
        return jsonify({
            'success': False
        })

    data = request.get_json(silent=True) or {}

    email = data.get('email')

    if not email:
        return jsonify({
            'success': False,
            'message': 'ایمیل وارد نشده است'
        })

    user = User.query.filter_by(email=email).first()

    if user is None:
        return jsonify({
            'success': False,
            'message': 'حسابی با این ایمیل وجود ندارد'
        })

    now = time.time()

    email_verification = EmailVarification.query.filter_by(
        email=email,
        purpose='reset_password'
    ).first()

    if (
            email_verification
            and now < email_verification.resend_at
    ):
        return jsonify({
            'success': False,
            'message': 'لطفا کمی صبر کنید! '
        })

    verification_code = str(
        random.randint(100000, 999999)
    )

    if email_verification is None:

        email_verification = EmailVarification(
            email=email,
            code=generate_password_hash(
                verification_code
            ),
            purpose='reset_password',
            expires_at=now + 300,
            resend_at=now + 60,
            attempts=0
        )

        db.session.add(email_verification)

    else:

        email_verification.code = generate_password_hash(
            verification_code
        )

        email_verification.expires_at = now + 300
        email_verification.resend_at = now + 60
        email_verification.attempts = 0

    db.session.commit()

    session['email_verification_id'] = email_verification.id

    try:
        send_message(
            'بازیابی رمز عبور',
            email,
            render_template('send_email/send_code_for_forget_password.html', verification_code=verification_code)
        )
    except:
        return jsonify({
            'success': False,
            'message': 'ارسال کد با خطا مواجه شد! اتصال خودرا برسی کنید'
        })

    return jsonify({
        'success': True
    })


@app.route('/login/forget-password/verify', methods=['GET', 'POST'])
def verify_reset_password():
    verification_id = session.get(
        'email_verification_id'
    )

    if not verification_id:
        return jsonify({
            'success': False,
            'message': 'اطلاعات بازیابی رمز عبور پیدا نشد'
        })

    email_verification = db.session.get(
        EmailVarification,
        verification_id
    )

    if email_verification is None:
        session.pop(
            'email_verification_id',
            None
        )

        return jsonify({
            'success': False,
            'message': 'اطلاعات بازیابی رمز عبور پیدا نشد'
        })

    if email_verification.purpose != 'reset_password':
        session.pop(
            'email_verification_id',
            None
        )

        return jsonify({
            'success': False,
            'message': 'اطلاعات بازیابی رمز عبور پیدا نشد'
        })

    code = request.form.get('code')

    if not code:
        return jsonify({
            'success': False,
            'message': 'لطفا کد را وارد کنید'
        })

    if time.time() > email_verification.expires_at:
        db.session.delete(email_verification)
        db.session.commit()

        session.pop(
            'email_verification_id',
            None
        )

        return jsonify({
            'success': False,
            'message': 'این کد منقضی شده است'
        })

    if email_verification.attempts >= 5:
        db.session.delete(email_verification)
        db.session.commit()

        session.pop(
            'email_verification_id',
            None
        )

        return jsonify({
            'success': False,
            'message': 'تعداد تلاش های شما بیش از حد مجاز است! دوباره تلاش کنید'
        })

    if not check_password_hash(
            email_verification.code,
            code
    ):
        email_verification.attempts += 1
        db.session.commit()

        return jsonify({
            'success': False,
            'message': 'کد اشتباه است'
        })

    session['reset_password_verified'] = True

    return jsonify({
        'success': True,
        'message': 'کد با موفقیت تایید شد'
    })


@app.route('/login/reset-password', methods=['GET', 'POST'])
def reset_password():
    if current_user.is_authenticated:
        return redirect(url_for('user.panel'))

    verification_id = session.get(
        'email_verification_id'
    )

    verified = session.get(
        'reset_password_verified'
    )

    if not verification_id or not verified:
        return redirect(
            url_for('user.forget_password')
        )

    email_verification = EmailVarification.query.get(verification_id)

    if email_verification is None:
        session.pop(
            'email_verification_id',
            None
        )

        session.pop(
            'reset_password_verified',
            None
        )

        return redirect(
            url_for('user.forget_password')
        )

    if email_verification.purpose != 'reset_password':
        return redirect(
            url_for('user.forget_password')
        )

    if request.method == 'GET':
        return render_template(
            'user/reset_password.html'
        )

    password = request.form.get('password')
    confirm_password = request.form.get(
        'confirm_password'
    )

    if not password or not confirm_password:
        flash('warining|لطفا تمام اطلاعات را تکمیل کنید')

        return redirect(
            url_for('user.reset_password')
        )

    if password != confirm_password:
        flash('error|رمزهای عبور یکسان نیستند')

        return redirect(
            url_for('user.reset_password')
        )

    user = User.query.filter_by(
        email=email_verification.email
    ).first()

    if user is None:
        return redirect(
            url_for('user.forget_password')
        )

    user.password = generate_password_hash(password)

    db.session.delete(email_verification)

    db.session.commit()

    session.pop(
        'email_verification_id',
        None
    )

    session.pop(
        'reset_password_verified',
        None
    )

    login_user(user)

    return redirect(
        url_for('user.panel')
    )


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('general.index'))


@app.route('/panel')
@login_required
def panel():
    return render_template('user/panel.html', title_for_phone='حساب کاربری')


@app.route('/orders')
@login_required
def orders():
    status = request.args.get('status', 'all')
    carts = current_user.carts.filter(Cart.status != 'pending')
    if status != 'all':
        carts = carts.filter(Cart.status == status)

    carts = carts.all()

    return render_template('user/orders.html', title_for_phone='سفارشات', carts=carts, status=status)


@app.route('/account-information')
@login_required
def account_information():
    return render_template('user/account_information.html')


@app.route('/account-information/chang', methods=['POST'])
@login_required
def chang_account_information():
    full_name = request.form.get('full_name', None)
    phone = request.form.get('phone', None)
    address = request.form.get('address', None)
    password = request.form.get('password', None)
    new_password = request.form.get('new_password', None)
    confirm_password = request.form.get('confirm_new_password', None)
    next_page = _safe_local_redirect(
        request.form.get('next_page'), url_for('user.account_information')
    )

    current_user.full_name = full_name if full_name else None
    current_user.address = address if address else None
    current_user.phone = phone if phone else None
    flash('success|اطلاعات اولیه با موفقیت ذخیره شدند')
    if password and new_password and confirm_password:
        if check_password_hash(current_user.password, password):
            if confirm_password == new_password:
                current_user.password = generate_password_hash(new_password)
                flash('success|گذروازه با موفقیت تغییر کرد')
            else:
                flash('error|رمز جدید با تایید رمز جدید یکسان نیستند')
        else:
            flash('error|رمز عبور فعلی اشتباه است')

    db.session.commit()
    return redirect(next_page)


@app.route('/favorites')
@login_required
def favorites():
    favorites = current_user.favorites.join(Product).filter(Product.is_active.is_(True)).all()
    return render_template(
        'user/favorites.html',
        favorites=favorites,
        title_for_phone='علاقه مندی ها'
    )


@app.route('/orders/<int:cart_id>/details')
@login_required
def order_details(cart_id: int):
    cart = current_user.carts.filter(Cart.id == cart_id, Cart.status != 'pending').first_or_404()
    return render_template('user/order_details.html', cart=cart,
                           title_for_phone=f' جزییات سفارش | {cart.get_status_persian()}')


@app.route('/add-product-to-cart')
@login_required
def add_product_top_cart():
    id = request.args.get('id')
    color_id = request.args.get('color')

    product = Product.query.filter(
        Product.id == id,
        Product.is_active.is_(True)
    ).first_or_404()
    cart = current_user.carts.filter(Cart.status == 'pending').first()
    color = product.colors.filter(ProductColor.id == color_id, ProductColor.quantity > 0, ProductColor.is_active).first_or_404()

    if cart is None:
        cart = Cart()
        cart.user = current_user
        db.session.add(cart)

    cart_item = cart.cart_items.filter(CartItem.product_id == id, CartItem.color_id == color.id).first()
    if cart_item is None:
        cart_item = CartItem(price=product.price)
        cart_item.product = product
        cart_item.cart = cart
        cart_item.color = color
        flash('success|محصول به سبد خرید اضافه شد')
    else:
        if color.quantity > cart_item.quantity:
            cart_item.quantity += 1
        else:
            flash('error|به حداکثر اضافه کردن محصول رسیده اید')

    db.session.add(cart_item)
    db.session.commit()

    return redirect(url_for('user.cart'))

@app.route('/product/<int:product_id>/new-comment', methods=['POST'])
@login_required
def new_comment(product_id: int):
    product = Product.query.filter(
        Product.id == product_id,
        Product.is_active.is_(True)
    ).first_or_404()

    text = (request.form.get('text_comment') or '').strip()
    if not text:
        flash('warning|متن دیدگاه را وارد کنید')
        return redirect(url_for('general.product', product_id=product.id))

    new_comment = Comment(text=text)
    new_comment.product = product
    new_comment.user = current_user

    db.session.add(new_comment)
    db.session.commit()
    flash('success|دیدگاه شما ثبت شد')
    return redirect(url_for('general.product', product_id=product.id) + '#comments')


@app.route('/product/<int:product_id>/comment/<int:comment_id>/reply', methods=['POST'])
@login_required
def reply_to_comment(product_id: int, comment_id: int):
    product = Product.query.filter(
        Product.id == product_id,
        Product.is_active.is_(True)
    ).first_or_404()
    parent = Comment.query.filter_by(
        id=comment_id,
        product_id=product.id
    ).first_or_404()
    text = (request.form.get('reply_text') or '').strip()
    if not text:
        flash('warning|متن پاسخ را وارد کنید')
        return redirect(url_for('general.product', product_id=product.id) + '#comments')

    reply = Comment(text=text, product=product, user=current_user, parent=parent)
    db.session.add(reply)
    db.session.commit()
    flash('success|پاسخ شما ثبت شد')
    return redirect(url_for('general.product', product_id=product.id) + '#comments')


@app.route('/comment/<int:comment_id>/reaction', methods=['POST'])
@login_required
def toggle_comment_reaction(comment_id: int):
    status = request.form.get('status')
    if status not in ('like', 'dislike'):
        return jsonify({'success': False, 'message': 'واکنش نامعتبر است'}), 400

    comment = Comment.query.filter_by(id=comment_id).first_or_404()
    responses = current_user.comment_responses.filter(
        CommentResponse.comment_id == comment.id
    ).all()

    if responses and responses[0].status == status:
        for response in responses:
            db.session.delete(response)
        current_status = None
    elif responses:
        responses[0].status = status
        for duplicate_response in responses[1:]:
            db.session.delete(duplicate_response)
        current_status = status
    else:
        response = CommentResponse(status=status)
        response.user = current_user
        response.comment = comment
        db.session.add(response)
        current_status = status

    db.session.commit()

    return jsonify({
        'success': True,
        'status': current_status,
        'likes': CommentResponse.query.filter_by(
            comment_id=comment.id, status='like'
        ).count(),
        'dislikes': CommentResponse.query.filter_by(
            comment_id=comment.id, status='dislike'
        ).count(),
    })


@app.route('/comment/<int:comment_id>/edit', methods=['POST'])
@login_required
def edit_comment(comment_id: int):
    comment = Comment.query.filter_by(
        id=comment_id,
        user_id=current_user.id
    ).first_or_404()
    text = (request.form.get('text') or '').strip()
    if not text:
        return jsonify({'success': False, 'message': 'متن دیدگاه نمی‌تواند خالی باشد'}), 400

    comment.text = text
    db.session.commit()
    return jsonify({'success': True, 'text': comment.text})


@app.route('/comment/<int:comment_id>/delete', methods=['POST'])
@login_required
def delete_comment(comment_id: int):
    comment = Comment.query.filter_by(
        id=comment_id,
        user_id=current_user.id
    ).first_or_404()
    CommentResponse.query.filter_by(comment_id=comment.id).delete(
        synchronize_session=False
    )
    for reply in comment.replies:
        reply.parent = comment.parent
    db.session.delete(comment)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/remove-product-from-cart', methods=['POST'])
@login_required
def remove_product_from_cart():
    cart_item_id = request.form.get('id')
    cart = current_user.carts.filter(Cart.status == 'pending').first_or_404()
    cart_item = cart.cart_items.filter(CartItem.id == cart_item_id).first_or_404()

    if (
        cart_item.quantity == 1
        or not cart_item.product.is_active
        or not cart_item.color.is_active
    ):
        db.session.delete(cart_item)
        flash('success|محصول با موفقیت از سبد حذف شد')
    else:
        cart_item.quantity -= 1

    db.session.commit()

    return redirect(url_for('user.cart'))


@app.route('/toggle-favorite', methods=['POST'])
def toggle_favorite():
    if current_user.is_authenticated:
        data = request.get_json(silent=True) or {}
        product_id = data.get('product_id')
        color_id = data.get('color_id')

        product = Product.query.filter(
            Product.id == product_id,
            Product.is_active.is_(True)
        ).first_or_404()
        color = product.colors.filter(
            ProductColor.id == color_id,
            ProductColor.is_active.is_(True)
        ).first_or_404()
        favorite = current_user.favorites.filter(Favorite.color_id == color.id).first()

        if product and color:
            if not favorite:
                new_favorite = Favorite()
                new_favorite.product = product
                new_favorite.user = current_user
                new_favorite.color = color
                db.session.add(new_favorite)
                favorite = True
                message = 'محصول با موفقیت به علاقه مندی اضافه شد'
            else:
                db.session.delete(favorite)
                favorite = False
                message = 'محصول از علاقه مندی حذف شد'

            db.session.commit()

            success = True
        else:
            message = 'مشکلی پیش آمد'
            success = False
            favorite = None
    else:
        message = 'ابتدا وارد حساب کاربریتان شوید'
        success = False
        favorite = None

    return jsonify({
        'success': success,
        'favorite': favorite,
        'message': message
    })


@app.route('/cart')
@login_required
def cart():
    cart = current_user.carts.filter(Cart.status == 'pending').first()
    return render_template('user/cart.html', cart=cart, title_for_phone='سبد خرید')

@app.route('/payment')
@login_required
def payment():
    cart = current_user.carts.filter(Cart.status == 'pending').first_or_404()
    if cart.cart_items.count() == 0:
        flash('error|سبد خرید شما خالی است')
        return redirect(url_for('user.cart'))

    for item in cart.cart_items:
        if not item.product.is_active or not item.color.is_active:
            flash('error|یکی از کالاهای سبد دیگر قابل خرید نیست')
            return redirect(url_for('user.cart'))
        if item.quantity > item.color.quantity:
            flash('error|موجودی یکی از کالاها کافی نیست')
            return redirect(url_for('user.cart'))
    if not current_user.address or not current_user.phone or not current_user.full_name:
        flash('error|لطفاً اطلاعات حساب، نشانی و شمارهٔ تماس را کامل کنید')
        return redirect(url_for('user.account_information'))
    if not config.PAYMENT_MERCHANT_ID:
        flash('error|تنظیمات درگاه پرداخت کامل نیست')
        return redirect(url_for('user.cart'))

    try:
        response = requests.post(
            f"{config.PAYMENT_BASE_URL.rstrip('/')}/payment/request.json",
            json={
                'merchant_id': config.PAYMENT_MERCHANT_ID,
                'amount': cart.total_price() * 10,
                'description': f'Order {cart.id}',
                'callback_url': config.PAYMENT_CALLBACK_URL,
            },
            timeout=15,
        )
        response.raise_for_status()
        authority = response.json()['data']['authority']
    except (requests.RequestException, ValueError, KeyError, TypeError):
        flash('error|ارتباط با درگاه پرداخت ناموفق بود، دوباره تلاش کنید')
        return redirect(url_for('user.cart'))

    pay = Payment(price=cart.total_price(), authority=authority, cart=cart)
    db.session.add(pay)
    db.session.commit()
    return redirect(f'{config.PAYMENT_START_URL.rstrip("/")}/{authority}')
@app.route('/verify')
@login_required
def verify():
    authority = request.args.get('Authority')
    if not authority:
        return redirect(url_for('user.cart'))
    pay = Payment.query.filter(Payment.authority == authority).first_or_404()
    if pay.cart.user_id != current_user.id:
        return '', 403
    if pay.status == 'success':
        return redirect(url_for('user.cart'))
    if pay.status != 'pending' or not config.PAYMENT_MERCHANT_ID:
        return redirect(url_for('user.cart'))

    try:
        response = requests.post(
            f"{config.PAYMENT_BASE_URL.rstrip('/')}/payment/verify.json",
            json={
                'merchant_id': config.PAYMENT_MERCHANT_ID,
                'authority': authority,
                'amount': pay.price * 10,
            },
            timeout=15,
        )
        response.raise_for_status()
        code = response.json().get('data', {}).get('code')
    except (requests.RequestException, ValueError, AttributeError):
        flash('error|تأیید پرداخت از درگاه ناموفق بود')
        return redirect(url_for('user.cart'))

    if code == 100:
        order_cart = pay.cart
        pay.status = 'success'
        if order_cart.status == 'paid':
            db.session.commit()
            return redirect(url_for('user.orders'))
        if order_cart.status != 'pending' or pay.price != order_cart.total_price():
            order_cart.status = 'rejected'
            db.session.commit()
            flash('error|پرداخت ثبت شد اما سفارش برای بررسی مدیر علامت‌گذاری شد')
            return redirect(url_for('user.orders'))

        order_colors = []
        for order_item in order_cart.cart_items:
            color_product = ProductColor.query.filter_by(id=order_item.color_id).with_for_update().first()
            if color_product is None or color_product.quantity < order_item.quantity:
                order_cart.status = 'rejected'
                db.session.commit()
                flash('error|پرداخت ثبت شد اما موجودی سفارش کافی نبود و سفارش برای بررسی مدیر علامت‌گذاری شد')
                return redirect(url_for('user.orders'))
            order_colors.append((order_item, color_product))

        remaining_by_color = {}
        for order_item, color_product in order_colors:
            color_product.quantity -= order_item.quantity
            remaining_by_color[color_product.id] = color_product.quantity
        order_cart.status = 'paid'
        order_cart.address = current_user.address
        pending_cart = current_user.carts.filter(Cart.status == 'pending').first()
        if pending_cart is not None:
            for item in pending_cart.cart_items:
                available = remaining_by_color.get(item.color_id)
                if available is not None and item.quantity > available:
                    if available == 0:
                        db.session.delete(item)
                    else:
                        item.quantity = available
    else:
        pay.status = 'failed'
    db.session.commit()
    return redirect(url_for('user.cart'))
