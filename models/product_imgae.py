from extentions import db

class ProductImage(db.Model):
    __tablename__ = 'product_images'
    id = db.Column(db.Integer, primary_key=True, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), index=True)

    product = db.relationship(
        'Product',
        backref=db.backref(
            'images',
            lazy='dynamic',
            order_by='ProductImage.id'
        )
    )