from django.core.management.base import BaseCommand
from shop.models import Booking  # <-- replace with your app name


class Command(BaseCommand):
    help = "Populate unique booking_reference for existing bookings without one"

    def handle(self, *args, **kwargs):
        prefix = "TRG-"

        # Get the last booking reference number
        last_booking = Booking.objects.exclude(
            booking_reference__isnull=True
        ).exclude(
            booking_reference__exact=""
        ).order_by("-id").first()

        if last_booking and last_booking.booking_reference:
            try:
                last_number = int(last_booking.booking_reference.split("-")[1])
            except (IndexError, ValueError):
                last_number = 200
        else:
            last_number = 200

        # Find bookings with missing booking_reference
        bookings_to_update = Booking.objects.filter(
            booking_reference__isnull=True
        ) | Booking.objects.filter(booking_reference__exact="")

        count = 0
        for booking in bookings_to_update.order_by("id"):
            last_number += 1
            booking.booking_reference = f"{prefix}{last_number:06d}"
            booking.save()
            count += 1
            self.stdout.write(f"Updated Booking ID {booking.id} -> {booking.booking_reference}")

        self.stdout.write(self.style.SUCCESS(f"\nTotal updated bookings: {count}"))
