from extentions import db

class CartItem(db.Model):
    __tablename__ = 'cart_items'
    id = db.Column(db.Integer, primary_key=True, index=True)
    quantity = db.Column(db.Integer, nullable=False, default=1, index=True)
    color_id = db.Column(db.Integer, db.ForeignKey('product_colors.id'), index=True)
    price = db.Column(db.Integer, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), index=True)
    cart_id = db.Column(db.Integer, db.ForeignKey('carts.id'), index=True)

    product = db.relationship('Product')
    cart = db.relationship('Cart', backref=db.backref('cart_items', lazy='dynamic'))
    color = db.relationship('ProductColor')