# signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from .models import ContactMessage

@receiver(post_save, sender=ContactMessage)
def send_contact_notification(sender, instance, created, **kwargs):
    if created:
        subject = f"New Contact Message: {instance.subject}"
        
        message = f"""
        New contact message received:
        
        Name: {instance.name}
        Email: {instance.email}
        Subject: {instance.subject}
        Message: {instance.message}
        
        Received at: {instance.created_at}
        """
        
        recipient_list = getattr(settings, 'CONTACT_EMAIL_RECIPIENTS', ["mjsuborno117@gmail.com"])
        
        send_mail(
            subject=subject,
            message=message.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipient_list,
            fail_silently=False,
        )