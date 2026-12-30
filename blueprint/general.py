from flask import Blueprint, render_template, jsonify, request
from flask_login import current_user
from sqlalchemy import and_, func
from models.cart import Cart
from models.cart_item import CartItem
from models.favorite import Favorite
from models.product import Product
from models.product_color import ProductColor
from models.color import Color

app = Blueprint('general', __name__)

@app.route('/')
def index():
    products = Product.query.filter(Product.is_active.is_(True)).all()
    cart = current_user.carts.filter(Cart.status == 'pending').first() if current_user.is_authenticated else None
    return render_template('index.html', products=products, cart=cart)

@app.route('/search')
def search():
    query = request.args.get('q', '')
    min_price = request.args.get('min_price', '').strip()
    max_price = request.args.get('max_price', '').strip()
    selected_colors = request.args.getlist('color', type=int)
    in_stock = request.args.get('in_stock') == '1'
    discounted = request.args.get('discounted') == '1'
    products = Product.query.filter(Product.is_active.is_(True))

    for q in query.split():
        products = products.filter(Product.name.ilike(f'%{q}%'))

    price_bounds = products.with_entities(
        func.min(Product.price), func.max(Product.price)
    ).first()
    lowest_price = price_bounds[0] or 0
    highest_price = price_bounds[1] or lowest_price

    try:
        min_price_value = int(min_price) if min_price else None
    except ValueError:
        min_price_value = None
    try:
        max_price_value = int(max_price) if max_price else None
    except ValueError:
        max_price_value = None

    if min_price_value is not None:
        products = products.filter(Product.price >= min_price_value)
    if max_price_value is not None:
        products = products.filter(Product.price <= max_price_value)
    if selected_colors:
        products = products.filter(Product.colors.any(
            and_(
                ProductColor.color_id.in_(selected_colors),
                ProductColor.is_active.is_(True)
            )
        ))
    if in_stock:
        products = products.filter(Product.get_quantity > 0)
    if discounted:
        products = products.filter(Product.old_price > Product.price)

    available_colors = Color.query.join(ProductColor).join(Product).filter(
        Product.is_active.is_(True), ProductColor.is_active.is_(True)
    ).distinct().order_by(Color.name).all()
    products = products.all()

    return render_template(
        'search.html', query=query, products=products, title_for_phone=query,
        available_colors=available_colors, selected_colors=selected_colors,
        min_price=min_price, max_price=max_price, in_stock=in_stock,
        discounted=discounted, lowest_price=lowest_price,
        highest_price=highest_price
    )

@app.route('/search-products')
def search_products():
    query = request.args.get('q', '')
    products = Product.query.filter(Product.is_active.is_(True))

    for q in query.split():
        products = products.filter(Product.name.ilike(f'%{q}%'))

    products = products.all()
    product_cards = ''.join(
        render_template('part/product.html', product=product)
        for product in products
    )

    return jsonify({
        'count': len(products),
        'html': product_cards,
    })

@app.route('/product/<int:product_id>')
def product(product_id):
    product = Product.query.filter(
        Product.id == product_id,
        Product.is_active.is_(True)
    ).first_or_404()
    similar_prefix = product.name.strip()[:4]
    similar_products = []
    if similar_prefix:
        similar_products = Product.query.filter(
            Product.is_active.is_(True),
            Product.id != product.id,
            Product.name.ilike(f'{similar_prefix}%')
        ).order_by(Product.id.desc()).all()

    similar_price_products = []
    similar_price_min = None
    similar_price_max = None
    if product.price is not None:
        similar_price_min = int(product.price * 0.8)
        similar_price_max = int(product.price * 1.2)
        similar_price_products = Product.query.filter(
            Product.is_active.is_(True),
            Product.id != product.id,
            Product.price >= similar_price_min,
            Product.price <= similar_price_max
        ).order_by(Product.id.desc()).all()

    return render_template(
        'product.html',
        product=product,
        similar_products=similar_products,
        similar_prefix=similar_prefix,
        similar_price_products=similar_price_products,
        similar_price_min=similar_price_min,
        similar_price_max=similar_price_max,
        title_for_phone=f' مشاهده جزییات محصول '
    )

@app.route('/product/<int:product_id>/get_color/<color_id>')
def get_color(product_id, color_id):
    product_color = ProductColor.query.join(Product).filter(
        ProductColor.id == color_id,
        ProductColor.product_id == product_id,
        ProductColor.is_active.is_(True),
        Product.is_active.is_(True)
    ).first_or_404()
    if current_user.is_authenticated:
        cart = current_user.carts.filter(Cart.status == 'pending').first()
        user_cart_item = cart.cart_items.filter(CartItem.color_id == product_color.id).first() if cart else None
        favorite = current_user.favorites.filter(Favorite.color_id == product_color.id).first()
    else:
        user_cart_item = False
        favorite = False

    return jsonify({
        'favorite': True if favorite else False,
        'quantity': product_color.quantity,
        'color_name': product_color.color.name,
        'color_hex': product_color.color.hex,
        'cart_item': {'True': True if user_cart_item else False},
    })


@app.route('/about')
def about():
    return "this is about page"
