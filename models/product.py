from extentions import db
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy import select, func
from models.product_color import ProductColor

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True, index=True)
    name = db.Column(db.String, nullable=False, index=True)
    description = db.Column(db.String, index=True)
    old_price = db.Column(db.Integer, index=True)
    price = db.Column(db.Integer, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true(), index=True)

    @hybrid_property
    def get_quantity(self):
        return sum(color.quantity or 0 for color in self.colors)

    @get_quantity.expression
    def get_quantity(cls):
        return (
            select(func.coalesce(func.sum(ProductColor.quantity), 0))
            .where(ProductColor.product_id == cls.id)
            .scalar_subquery()
        )

    def get_is_primary_color(self):
        return self.colors.filter_by(is_primary=True).first()

    def get_first_image(self):
        return self.images.first()

    def get_images_quantity(self):
        return self.images.count()

    def get_discount_percentage(self):
        if not self.old_price or not self.price or self.old_price <= self.price:
            return 0
        discount = (100 * self.price) // self.old_price
        return 100 -  discount
