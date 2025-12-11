# import os
# from celery import Celery
# from celery.schedules import crontab

# os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
# app = Celery("config")
# app.config_from_object("django.conf:settings", namespace="CELERY")
# app.autodiscover_tasks()


# app.conf.beat_schedule = {
#     # Expire reservations after 1 hour (runs every 20 minutes)
#     "expire-old-reservations": {
#         "task": "shop.tasks.expire_old_reservations",
#         "schedule": crontab(minute="*/20"),
#     },
#     # Delete expired reservations after 30 days (runs on 1st of every month at 3 AM)
#     "delete-old-reservations": {
#         "task": "shop.tasks.delete_old_reservations",
#         "schedule": crontab(day_of_month="1", hour=3, minute=0),
#     },
#         # New task - runs daily at 4 AM
#     "mark-completed-bookings": {
#         "task": "shop.tasks.mark_completed_bookings",
#         "schedule": crontab(hour=12, minute=30),
#     },
# }
