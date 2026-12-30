from extentions import db
from datetime import datetime

from utils.functions import get_date_in_persian


class Payment(db.Model):
    __tablename__ = 'payments'
    id = db.Column(db.Integer, primary_key=True, index=True)
    status = db.Column(db.String, default='pending' ,index=True)
    date = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    authority = db.Column(db.String(60), index=True)
    price = db.Column(db.Integer, index=True)
    cart_id = db.Column(db.Integer, db.ForeignKey('carts.id'), index=True)

    cart = db.relationship('Cart', backref=db.backref('payments', lazy='dynamic'))

    def get_status_persian(self):
        if self.status == 'pending': return 'منتظره عمل'
        if self.status == "success": return 'پرداخت موفق'
        if self.status == "failed": return 'پرداخت ناموفق'

    def get_pay_date_persian(self):
        return get_date_in_persian(self.date)