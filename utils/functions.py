from zoneinfo import ZoneInfo
import jdatetime
from flask_mail import Message
from flask import current_app
from extentions import mail, db
from models.email_varification import EmailVarification
import time


def send_message(subject, recipients, html_content):
    msg = Message(
        subject,
        sender=current_app.config['MAIL_DEFAULT_SENDER'],
        recipients=[recipients]
    )

    msg.html = html_content

    mail.send(msg)


def cleanup_expired_verifications(app):
    with app.app_context():

        expired_items = EmailVarification.query.filter(
            EmailVarification.expires_at < time.time()
        ).all()

        for item in expired_items:
            db.session.delete(item)

        db.session.commit()

def get_date_in_persian(date):
    datetime = jdatetime.datetime.fromgregorian(datetime=date).replace(tzinfo=ZoneInfo("UTC")).astimezone(
    ZoneInfo("Asia/Tehran")
)

    return {
        'year_month_day': datetime.strftime('%Y/%m/%d').translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')),
        'hour_minute_second': datetime.strftime('%H:%M:%S').translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')),
    }

def get_brief_date(date):
    months = {
        1: "فروردین",
        2: "اردیبهشت",
        3: "خرداد",
        4: "تیر",
        5: "مرداد",
        6: "شهریور",
        7: "مهر",
        8: "آبان",
        9: "آذر",
        10: "دی",
        11: "بهمن",
        12: "اسفند"
    }

    date = jdatetime.datetime.fromgregorian(datetime=date)

    month_name = months[date.month]

    return f'{date.strftime('%d').translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))} {month_name} {date.strftime('%Y').translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))}'

def get_carts_quantity(element, status=None):
    elements = element.query
    if status:
        elements = elements.filter(element.status == status)

    return elements.count()
