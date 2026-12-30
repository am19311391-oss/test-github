import os
from email import message
from flask import Blueprint, current_app, render_template, request, session, redirect, url_for, flash, jsonify
from sqlalchemy.dialects.mssql import json
from extentions import db
from models.cart import Cart
from models.product import Product
from models.product_color import ProductColor
import config
from models.product_imgae import ProductImage
from utils.functions import get_carts_quantity
from models.color import Color

app = Blueprint('admin', __name__)


def _product_image_path(image_id):
    return os.path.join(current_app.static_folder, 'cover', f'{image_id}.jpg')


@app.before_request
def before_request():
    if session.get('admin_login', None) == None and request.endpoint != 'admin.login':
        return redirect(url_for('admin.login'))


@app.route('/admin/login', methods=['GET', 'POST'])
def login():
    if not session.get('admin_login', None):
        if request.method == 'GET':
            return render_template('admin/login.html')
        else:
            name = request.form.get('name')
            password = request.form.get('password')

            if name == config.ADMIN_NAME and password == config.ADMIN_PASSWORD:
                session['admin_login'] = True
                return redirect(url_for('admin.admin_panel'))
            else:
                return redirect(url_for('admin.login'))
    else:
        return redirect(url_for('admin.admin_panel'))


@app.route('/admin/logout')
def logout():
    session.pop('admin_login', None)
    return redirect(url_for('general.index'))


@app.route('/admin/panel')
def admin_panel():
    paid_carts = get_carts_quantity(Cart, 'paid')
    send_carts = get_carts_quantity(Cart, 'send')
    rejected_carts = get_carts_quantity(Cart, 'rejected')

    return render_template(
        'admin/panel.html',
        paid_carts=paid_carts,
        send_carts=send_carts,
        rejected_carts=rejected_carts
    )


@app.route('/admin/panel/products', methods=['GET', 'POST'])
def products():
    if request.method == 'GET':
        products = Product.query
        status = request.args.get('status')
        all_products_quantity = products.count()
        out_of_stock_products_quantity = products.filter(Product.get_quantity == 0).count()

        if status == 'out_of_stock':
            products = products.filter(Product.get_quantity == 0)

        products = products.all()
        return render_template(
            'admin/products.html',
            products=products,
            all_products_quantity=all_products_quantity,
            out_of_stock_products_quantity=out_of_stock_products_quantity
        )
    else:

        return redirect(url_for('admin.products'))

@app.route('/admin/panel/add-product', methods=['POST','GET'])
def add_product():
    if request.method == 'GET':
        colors = Color.query.all()
        return render_template('admin/add_product.html', colors=colors)
    
    name = (request.form.get('name') or '').strip()
    description = (request.form.get('description') or '').strip()
    price = request.form.get('price')
    selected_colors = request.form.getlist('selected_color')
    cover_images = [
        image for image in request.files.getlist('cover')
        if image and image.filename
    ]

    if not name or not price or not selected_colors or not cover_images:
        flash('warning|لطفا نام، قیمت، حداقل یک رنگ و تصویر محصول را وارد کنید')
        return redirect(url_for('admin.add_product'))

    try:
        price = int(price)
        if not selected_colors or len(set(selected_colors)) != len(selected_colors):
            raise ValueError
        color_quantities = {
            color_id: int(request.form.get(f'color-quantity-{color_id}', '1'))
            for color_id in selected_colors
        }
    except (TypeError, ValueError):
        flash('warning|قیمت و موجودی رنگ‌ها باید عدد صحیح باشند')
        return redirect(url_for('admin.add_product'))

    if price <= 0 or any(quantity < 0 for quantity in color_quantities.values()):
        flash('warning|قیمت باید بیشتر از صفر و موجودی نمی‌تواند منفی باشد')
        return redirect(url_for('admin.add_product'))

    new_product = Product(name=name, price=price, description=description)
    for index, color_id in enumerate(selected_colors):
        color = Color.query.filter(Color.id == color_id).first_or_404()
        new_product_color = ProductColor(
            quantity=color_quantities[color_id],
            is_primary=len(selected_colors) == 1 and index == 0
        )
        new_product_color.product = new_product
        new_product_color.color = color
        db.session.add(new_product_color)

    for cover in cover_images:
        new_image = ProductImage(product=new_product)
        db.session.add(new_image)
        db.session.flush()

        image_path = _product_image_path(new_image.id)
        os.makedirs(os.path.dirname(image_path), exist_ok=True)
        cover.save(image_path)

    db.session.commit()
    flash('success|محصول با موفقیت ایجاد شد')

    return redirect(url_for('admin.products'))    


@app.route('/admin/panel/colors', methods=['GET', 'POST'])
def colors():
    if request.method == 'GET':
        colors = Color.query.all()
        return render_template('admin/colors.html', colors=colors)
    else:
        name = request.form.get('name')
        hex = request.form.get('hex')

        if name and hex:
            color_name = Color.query.filter(Color.name == name).first()
            color_hax = Color.query.filter(Color.hex == hex).first()
            if color_name or color_hax:
                flash('error|این رنگ قبلا وجود داشته')
                return redirect(url_for('admin.colors'))

            color = Color(name=name, hex=hex)
            db.session.add(color)
            db.session.commit()

            flash('success|رنگ جدید با موفقیت ثبت شد')
        else:
            flash('warning|لطفا تمام اطلاعات را تکمیل نمایید')

        return redirect(url_for('admin.colors'))


@app.route('/admin/panel/products/<int:product_id>/detail', methods=['POST', 'GET'])
def product_detail(product_id):
    product = Product.query.filter(Product.id == product_id).first_or_404()

    if request.method == 'GET':
        colors = Color.query.all()
        colors = [color for color in colors if not product.colors.filter(ProductColor.color_id == color.id).first()]

        return render_template('admin/product-detail.html', product=product, colors=colors)
    else:
        if request.form.get('toggle_product_active'):
            product.is_active = not product.is_active
            db.session.commit()
            if product.is_active:
                flash('success|محصول فعال شد و دوباره در فروشگاه نمایش داده می‌شود')
            else:
                flash('success|محصول غیرفعال شد و از فروشگاه پنهان می‌شود')
            return redirect(url_for('admin.product_detail', product_id=product.id))

        name = request.form.get('name')
        description = request.form.get('description')
        new_images = request.files.getlist('new_images')
        price = request.form.get('price')
        is_primary_product_color = request.form.get('is_primary_product_color')

        if name and price:
            try:
                new_price = int(price)
                if new_price <= 0:
                    raise ValueError
            except (TypeError, ValueError):
                flash('warning|قیمت باید عدد صحیح بزرگ‌تر از صفر باشد')
                return redirect(url_for('admin.product_detail', product_id=product.id))
            product.name = name.strip()
            product.description = (description or '').strip()
            if product.price and new_price < product.price:
                product.old_price = product.price
            else:
                product.old_price = None
            product.price = new_price

        for new_image in new_images:
            if new_image.filename != '':
                product_image = ProductImage()
                product_image.product = product
                db.session.add(product_image)
                db.session.flush()
                new_image.save(_product_image_path(product_image.id))
                db.session.commit()

        for key, value in request.form.items():
            if key.startswith('color-'):
                id = key.split('-')[1]
                try:
                    quantity = int(value)
                except (TypeError, ValueError):
                    flash('warning|موجودی باید عدد صحیح نامنفی باشد')
                    return redirect(url_for('admin.product_detail', product_id=product.id))
                if quantity < 0:
                    flash('warning|موجودی نمی‌تواند منفی باشد')
                    return redirect(url_for('admin.product_detail', product_id=product.id))
                else:
                    product_color = product.colors.filter(ProductColor.id == id).first_or_404()
                    product_color.quantity = quantity

        product_color = product.colors.filter(ProductColor.id == is_primary_product_color).first()
        if product_color:
            if not product_color.is_primary and product_color.is_active:

                product_color_is_not_primary = product.colors.filter(ProductColor.is_primary).first()
                if product_color_is_not_primary:
                    product_color_is_not_primary.is_primary = False

                product_color.is_primary = True
        else:
            flash('error|رنگی را باید به عنوان رنگ اصلی انتخاب کنید')

        db.session.commit()
        flash('success|تغییرات با موفقیت ثبت شدند')

        return redirect(url_for('admin.product_detail', product_id=product.id))


@app.route('/admin/panel/product/delete-image/', methods=['POST'])
def delete_image():
    data = request.get_json(silent=True) or {}
    product = Product.query.get_or_404(data.get('product_id'))
    image = product.images.filter(ProductImage.id == data.get('image_id')).first_or_404()
    image_path = _product_image_path(image.id)
    db.session.delete(image)
    db.session.commit()
    if os.path.isfile(image_path):
        os.remove(image_path)

    return jsonify({
        'success': True
    })


@app.route('/admin/panel/products/add-color', methods=['POST'])
def add_product_color():
    data = request.get_json(silent=True) or {}
    product_id = data.get('product_id')
    color_id = data.get('color_id')

    product = Product.query.filter(Product.id == product_id).first_or_404()
    color = Color.query.filter(Color.id == color_id).first_or_404()

    product_color = product.colors.filter(ProductColor.color_id == color.id).first()
    if product_color is None:
        product_color = ProductColor(quantity=1)
        product_color.product = product
        product_color.color = color

        db.session.add(product_color)
        db.session.commit()

    return render_template('admin/_colors.html', product=product)

@app.route('/admin/panel/toggle-product-color', methods=['POST'])
def toggle():
    data = request.get_json(silent=True) or {}
    product_color_id = data.get('product_color_id')
    product_color = ProductColor.query.filter(ProductColor.id == product_color_id).first_or_404()
    message = None
    if product_color.is_active and not product_color.is_primary:
        product_color.is_active = False
        success = True
        message = f' رنگ {product_color.color.name} با موفقیت غیرفعال شد '
    else:
        product_color.is_active = True
        success = True
        message = f' رنگ {product_color.color.name} با موفقیت فعال شد '

    if product_color.is_primary:
        success = False
        message = 'رنگ اصلی را نمی توان غیر فعال کرد'

    db.session.commit()

    return jsonify({
        'success': success,
        'html': render_template('admin/_colors.html', product=product_color.product),
        'message': message
    })

@app.route('/admin/panel/edit-color-name', methods=['POST'])
def edit_color_name():
    data = request.get_json(silent=True) or {}
    color_id = data.get('color_id')
    new_color_name = (data.get('new_color_name') or '').strip()
    if not new_color_name:
        return jsonify({'success': False, 'message': 'نام رنگ لازم است'}), 400

    color = Color.query.get_or_404(color_id)
    color.name = new_color_name
    db.session.commit()

    return jsonify({
        'success': True
    })


@app.route('/admin/panel/orders')
def orders():
    all_carts = get_carts_quantity(Cart)
    paid_carts = get_carts_quantity(Cart, 'paid')
    send_carts = get_carts_quantity(Cart, 'send')
    rejected_carts = get_carts_quantity(Cart, 'rejected')
    pending_carts = get_carts_quantity(Cart, 'pending')

    carts = Cart.query
    status = request.args.get('status', 'pending')

    if status != 'all':
        carts = carts.filter(Cart.status == status)

    carts = carts.all()
    return render_template(
        'admin/orders.html',
        carts=carts,
        paid_carts=paid_carts,
        send_carts=send_carts,
        rejected_carts=rejected_carts,
        all_carts=all_carts,
        pending_carts=pending_carts
    )


@app.route('/admin/panel/orders/<int:cart_id>/details', methods=['GET', 'POST'])
def order_details(cart_id):
    cart = Cart.query.filter_by(id=cart_id).first_or_404()
    if request.method == 'GET':
        return render_template('admin/order_details.html', cart=cart)
    else:
        status = request.form.get('status')

        if status == 'paid' or status == 'send' or status == 'rejected':
            cart.status = status
            db.session.commit()
        return redirect(url_for('admin.order_details', cart_id=cart.id))
