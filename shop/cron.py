from datetime import timedelta
from django.utils import timezone
from shop.models import Booking
from shop.sendMail import send_review_request
import logging

# Get logger for cron jobs
logger = logging.getLogger('shop.cron')


def expire_old_reservations():
    expiration_time = timezone.now() - timedelta(hours=1)
    expired_bookings = Booking.objects.filter(
        status="Reserved",
        created_at__lt=expiration_time,
    )
    count = expired_bookings.update(status="Expired")
    logger.info(f"Expired {count} old reservations.")


def delete_old_reservations():
    expiration_time = timezone.now() - timedelta(days=90)
    expired_bookings = Booking.objects.filter(
        status="Expired",
        created_at__lt=expiration_time,
    )
    count, _ = expired_bookings.delete()
    logger.info(f"Deleted {count} expired bookings.")


def mark_completed_bookings():
    completion_threshold = timezone.now() - timedelta(days=2)
    completed_bookings = Booking.objects.filter(
        status="Confirmed", departure_date_time__lt=completion_threshold
    )

    results = {"marked_completed": 0, "emails_sent": 0, "email_failures": 0}

    for booking in completed_bookings:
        booking.status = "Completed"
        booking.save()
        results["marked_completed"] += 1

        if send_review_request(booking):
            results["emails_sent"] += 1
        else:
            results["email_failures"] += 1

    logger.info(f"Booking completion results: {results}")


def test_every_minute():
    logger.info(f"🕒 Test job ran at: {timezone.now()}")
