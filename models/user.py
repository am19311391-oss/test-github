from extentions import db
from flask_login import UserMixin
from models.cart import Cart

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True, index=True)
    email = db.Column(db.String, unique=True, index=True, nullable=False)
    password = db.Column(db.String, index=True)
    full_name = db.Column(db.String, index=True)
    phone = db.Column(db.String(11), index=True)
    address = db.Column(db.String, index=True)

    def get_carts_quantity(self, cart_status, pending=False):
        carts = self.carts
        if pending == False :
            carts = carts.filter(Cart.status != 'pending')
        else:
            carts = carts.filter(Cart.status == 'pending')
        if cart_status != 'all':
            carts = carts.filter(Cart.status == cart_status)

        return carts.count()