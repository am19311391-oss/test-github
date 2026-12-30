from extentions import db

class ProductColor(db.Model):
    __tablename__ = 'product_colors'
    id = db.Column(db.Integer, primary_key=True, index=True)
    quantity = db.Column(db.Integer, index=True)
    is_active = db.Column(db.Boolean, default=True, index=True)
    is_primary = db.Column(db.Boolean, default=False, index=True)
    color_id = db.Column(db.Integer, db.ForeignKey('colors.id'), index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), index=True, nullable=False)

    color = db.relationship('Color')
    product = db.relationship('Product', backref=db.backref('colors', lazy='dynamic'))

