from extentions import db


class EmailVarification(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    email = db.Column(db.String(255), nullable=False)
    password = db.Column(db.String(255), nullable=True)
    code = db.Column(db.String(255), nullable=False)
    purpose = db.Column(db.String(30), nullable=False)
    expires_at = db.Column(db.Float, nullable=False)
    resend_at = db.Column(db.Float, nullable=False)
    attempts = db.Column(db.Integer, default=0, nullable=False)
