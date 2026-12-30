from extentions import db
from utils.functions import get_date_in_persian, get_brief_date

class Cart(db.Model):
    __tablename__ = 'carts'
    id = db.Column(db.Integer, primary_key=True, index=True)
    status = db.Column(db.String, default='pending', index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    address = db.Column(db.String, index=True)

    user = db.relationship('User', backref=db.backref('carts', lazy='dynamic'))


    def total_price(self):
        total_price = 0
        for cart_item in self.cart_items:
            total_price += cart_item.price * cart_item.quantity
        return total_price

    def get_main_total_price(self):
        total_price = 0
        for cart_item in self.cart_items:
            product_price = cart_item.product.old_price if cart_item.product.old_price is not None else cart_item.product.price
            total_price += product_price * cart_item.quantity
        return total_price

    def get_purchase_profit(self):
        return self.get_main_total_price() - self.total_price()

    def get_cart_items_quantity(self):
        return sum(item.quantity for item in self.cart_items)

    def get_status_persian(self):
        if self.status == 'pending': return 'منتظره عمل'
        if self.status == "paid": return 'پرداخت شده'
        if self.status == "send": return 'ارسال شده'
        if self.status == "rejected": return 'رد شده'

    def get_success_pay_date(self):
        date = self.payments.filter_by(status='success').first().date
        return get_date_in_persian(date)

    def brief_date(self):
        date = self.payments.filter_by(status='success').first().date
        return get_brief_date(date)