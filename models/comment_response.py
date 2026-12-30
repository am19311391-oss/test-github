from extentions import db

class CommentResponse(db.Model):
    __tablename__ = 'comment_responses'
    id = db.Column(db.Integer, primary_key=True, index=True)
    status = db.Column(db.String, index=True)
    comment_id = db.Column(db.Integer, db.ForeignKey('comments.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))

    comment = db.relationship('Comment', backref='comment_responses')
    user = db.relationship('User', backref=db.backref('comment_responses', lazy='dynamic'))