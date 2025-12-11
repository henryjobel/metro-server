from django.urls import path

from .views import ContactMessageCreateView

app_name = "base"

# URL patterns
urlpatterns = [
    path("contact/", ContactMessageCreateView.as_view(), name="contact"),
]
