from extentions import db


class Favorite(db.Model):
    __tablename__ = 'favorites'
    id = db.Column(db.Integer, primary_key=True, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    color_id = db.Column(db.Integer, db.ForeignKey('product_colors.id'), index=True)

    product = db.relationship('Product')
    user = db.relationship('User', backref=db.backref('favorites', lazy='dynamic'))
    color = db.relationship('ProductColor')

    __table_args__ = (
        db.UniqueConstraint(
            'user_id',
            'color_id',
            name='unique_user_color_favorite'
        ),
    )
