import os
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from smtplib import SMTPException
from common.utils.booking_pdf import generate_pdf
from django.template.loader import render_to_string
import logging

logger = logging.getLogger(__name__)


def sendVoucherMail(booking):
    try:
        FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL")
        subject = "Tours Geeky Booking Confirmed"
        message = f"Tours Geeky | Your {booking.product_title} Booking has been confirmed,  Your Booking Reference is {booking.booking_reference}"
        email = booking.user.email if not booking.is_guest else booking.email
        recipient_email = [email]

        buffer = generate_pdf(booking)
        email = EmailMultiAlternatives(subject, message, FROM_EMAIL, recipient_email)
        email.attach("voucher.pdf", buffer.getvalue(), "application/pdf")
        email.send()
    except SMTPException as e:
        print(f"An error occurred while sending the email: {e}")
        pass


def send_review_request(booking):
    try:
        user_email = booking.user.email if not booking.is_guest else booking.email
        first_name = (
            booking.user.first_name if not booking.is_guest else booking.first_name
        )

        context = {
            "booking": booking,
            "first_name": first_name,
            "tour_name": booking.product_title,
            "departure_date": booking.departure_date_time.strftime("%B %d, %Y"),
        }

        subject = f"How was your {booking.product_title} tour?"
        text_content = render_to_string("emails/review_request.txt", context)
        html_content = render_to_string("emails/review_request.html", context)

        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=os.environ.get("DEFAULT_FROM_EMAIL"),
            to=[user_email],
            reply_to=["info@tourgeeky.com"],
        )
        email.attach_alternative(html_content, "text/html")
        email.send()

        logger.info(f"Review request sent for booking {booking.id}")
        return True

    except Exception as e:
        logger.error(f"Failed to send review for booking {booking.id}: {str(e)}")
        return False


def send_cancellation_email(booking):
    """
    Send a cancellation notice to both the customer and admin.
    """
    try:
        from_email = os.environ.get("DEFAULT_FROM_EMAIL", "info@tourgeeky.com")

        user_email = booking.user.email if not booking.is_guest else booking.email
        recipients = [user_email]
        admin_recipients =  getattr(
                settings, "CONTACT_EMAIL_RECIPIENTS", [settings.DEFAULT_FROM_EMAIL]
            )

        context = {
            "booking": booking,
            "name": booking.user.first_name if not booking.is_guest else booking.first_name,
            "tour_name": booking.product_title,
            "booking_id": {booking.booking_reference},
            "amount": booking.total_amount,
            "status": booking.status,
            "departure_date": booking.departure_date_time.strftime("%B %d, %Y"),
        }

        subject = f"Booking #{booking.booking_reference} - Cancellation Confirmation"
        text_content = render_to_string("emails/booking_cancellation.txt", context)
        html_content = render_to_string("emails/booking_cancellation.html", context)

        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=from_email,
            to=recipients,
            cc=admin_recipients,
        )
        email.attach_alternative(html_content, "text/html")
        email.send()

        logger.info(f"Cancellation email sent for booking {booking.id}")
        return True
    except Exception as e:
        logger.error(f"Failed to send cancellation email: {str(e)}")
        return False


def send_refund_email(booking):
    """
    Send a refund confirmation email to both customer and admin.
    """
    try:
        from_email = os.environ.get("DEFAULT_FROM_EMAIL", "info@tourgeeky.com")

        user_email = booking.user.email if not booking.is_guest else booking.email
        recipients = [user_email]
        admin_recipients =  getattr(
                settings, "CONTACT_EMAIL_RECIPIENTS", [settings.DEFAULT_FROM_EMAIL]
            )


        context = {
            "booking": booking,
            "name": booking.user.first_name if not booking.is_guest else booking.first_name,
            "tour_name": booking.product_title,
            "booking_id": {booking.booking_reference},
            "amount": booking.total_amount,
            "status": booking.status,
            "refund_id": booking.stripe_refund_id or booking.paypal_refund_id,
        }
        print(context,'context')
        subject = f"Refund Processed - Booking #{booking.booking_reference}"
        text_content = render_to_string("emails/refund_confirmation.txt", context)
        html_content = render_to_string("emails/refund_confirmation.html", context)

        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=from_email,
            to=recipients,
            cc=admin_recipients,
        )
        email.attach_alternative(html_content, "text/html")
        email.send()

        logger.info(f"Refund confirmation email sent for booking {booking.id}")
        return True
    except Exception as e:
        print(e)
        logger.error(f"Failed to send refund email: {str(e)}")
        return False