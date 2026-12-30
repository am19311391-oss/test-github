from extentions import db

class Comment(db.Model):
    __tablename__ = 'comments'
    id = db.Column(db.Integer, primary_key=True, index=True)
    text = db.Column(db.String, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    parent_id = db.Column(db.Integer, db.ForeignKey('comments.id'), index=True)

    user = db.relationship('User')
    product = db.relationship('Product', backref='comments')
    parent = db.relationship(
        'Comment',
        remote_side=[id],
        backref=db.backref('replies', order_by='Comment.id')
    )