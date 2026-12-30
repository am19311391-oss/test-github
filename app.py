from flask import Flask
import os
import secrets
from sqlalchemy import inspect, text, true
from blueprint.general import app as general
from blueprint.admin import app as admin
from blueprint.user import app as user
import config
import extentions
from utils.functions import cleanup_expired_verifications


app = Flask(__name__)

# register
app.register_blueprint(general)
app.register_blueprint(admin)
app.register_blueprint(user)

# config
app.config['SECRET_KEY'] = config.SECRET_KEY or secrets.token_hex(32)
app.config['SQLALCHEMY_DATABASE_URI'] = config.SQLALCHEMY_DATABASE_URI
app.config['DEBUG'] = os.environ.get('FLASK_DEBUG', '').lower() == 'true'
app.config['MAIL_SERVER'] = config.MAIL_SERVER
app.config['MAIL_PORT'] = config.MAIL_PORT
app.config['MAIL_USE_TLS'] = config.MAIL_USE_TLS
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = config.MAIL_USERNAME
app.config['MAIL_PASSWORD'] = config.MAIL_PASSWORD
app.config['MAIL_DEFAULT_SENDER'] = config.MAIL_DEFAULT_SENDER or config.MAIL_USERNAME
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# init
extentions.db.init_app(app)
extentions.login_manager.init_app(app)
extentions.mail.init_app(app)

# creating DataBase
with app.app_context():
    extentions.db.create_all()
    product_columns = {
        column['name'] for column in inspect(extentions.db.engine).get_columns('products')
    }
    if 'is_active' not in product_columns:
        extentions.db.session.execute(
            text('ALTER TABLE products ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1')
        )
        extentions.db.session.commit()
    comment_columns = {
        column['name'] for column in inspect(extentions.db.engine).get_columns('comments')
    }
    if 'parent_id' not in comment_columns:
        extentions.db.session.execute(
            text('ALTER TABLE comments ADD COLUMN parent_id INTEGER REFERENCES comments(id)')
        )
        extentions.db.session.commit()

# operations
extentions.scheduler.add_job(
    cleanup_expired_verifications,
    'interval',
    minutes=10,
    args=[app]
)

if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
    extentions.scheduler.start()

if __name__ == '__main__':
    app.run(debug=True, host=os.environ.get('FLASK_HOST', '127.0.0.1'))
