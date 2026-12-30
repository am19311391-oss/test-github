from extentions import db

class Color(db.Model):
    __tablename__ = 'colors'
    id = db.Column(db.Integer, primary_key=True, index=True)
    name = db.Column(db.String(80), index=True, unique=True)
    hex = db.Column(db.String(80), index=True, unique=True)