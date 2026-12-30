import os

# Provide secrets through environment variables in deployed environments.
ADMIN_NAME = os.getenv('ADMIN_NAME', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', '1234')
SECRET_KEY = os.getenv('SECRET_KEY', '')
SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///database.db')
MAIL_SERVER = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
MAIL_PORT = int(os.getenv('MAIL_PORT', '587'))
MAIL_USE_TLS = os.getenv('MAIL_USE_TLS', 'true').lower() == 'true'
MAIL_USERNAME = os.getenv('MAIL_USERNAME', '')
MAIL_PASSWORD = os.getenv('MAIL_PASSWORD', '')
MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER', MAIL_USERNAME)
PAYMENT_MERCHANT_ID = os.getenv('PAYMENT_MERCHANT_ID', '')
PAYMENT_BASE_URL = os.getenv('PAYMENT_BASE_URL', 'https://sandbox.zarinpal.com/pg/v4')
PAYMENT_START_URL = os.getenv('PAYMENT_START_URL', 'https://sandbox.zarinpal.com/pg/StartPay')
PAYMENT_CALLBACK_URL = os.getenv('PAYMENT_CALLBACK_URL', 'http://localhost:5000/verify')
