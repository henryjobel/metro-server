from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from django.template.loader import render_to_string
import logging
from .models import ContactMessage
from .serializers import ContactMessageSerializer

logger = logging.getLogger(__name__)


class ContactMessageCreateView(generics.CreateAPIView):
    queryset = ContactMessage.objects.all()
    serializer_class = ContactMessageSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        contact_message = serializer.save()

        email_sent = False
        try:
            email_sent = self.send_notification_email(contact_message)
        except Exception as e:
            logger.error(f"Failed to send contact email: {e}")

        headers = self.get_success_headers(serializer.data)

        response_data = {
            "message": "Thank you for your message. We'll get back to you soon.",
            "email_sent": email_sent,
        }

        return Response(
            response_data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )

    def send_notification_email(self, contact_message):
        try:
            # --- Base data ---
            subject_admin = f"New Contact Form Submission: {contact_message.subject or 'No Subject'}"
            subject_user = "We’ve received your message – TourGeeky Support"

            recipient_list = getattr(
                settings, "CONTACT_EMAIL_RECIPIENTS", [settings.DEFAULT_FROM_EMAIL]
            )

            context = {
                "name": contact_message.name or "Not provided",
                "email": contact_message.email,
                "subject": contact_message.subject or "No Subject",
                "message": contact_message.message,
                "created_at": contact_message.created_at,
                "company_name": "TourGeeky",
                "support_email": settings.DEFAULT_FROM_EMAIL,
            }

            # --- Plain text version for fallback ---
            text_content_admin = f"""
                New contact form submission:

                Name: {context["name"]}
                Email: {context["email"]}
                Subject: {context["subject"]}
                Message: 
                {context["message"]}

                Submitted on: {context["created_at"]}
                """
            text_content_user = f"""
                Hi {context["name"]},

                Thank you for contacting TourGeeky! 
                We have received your message and our team will get back to you shortly.

                Your submitted details:
                Subject: {context["subject"]}
                Message: {context["message"]}

                Best regards,
                TourGeeky Support Team
                """

            # --- Render HTML templates ---
            html_admin = render_to_string("emails/contact_notification.html", context)
            html_user = render_to_string("emails/contact_confirmation.html", context)

            # --- Send to admin(s) ---
            email_admin = EmailMultiAlternatives(
                subject=subject_admin,
                body=text_content_admin,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=recipient_list,
                reply_to=[contact_message.email],
            )
            email_admin.attach_alternative(html_admin, "text/html")
            email_admin.send(fail_silently=False)

            # --- Send confirmation to user ---
            email_user = EmailMultiAlternatives(
                subject=subject_user,
                body=text_content_user,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[contact_message.email],
            )
            email_user.attach_alternative(html_user, "text/html")
            email_user.send(fail_silently=False)

            logger.info(f"Emails sent for contact message {contact_message.id}")
            return True

        except Exception as e:
            logger.error(
                f"Failed to send contact emails for message {contact_message.id}: {str(e)}"
            )
            raise e
