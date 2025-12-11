from django_filters import rest_framework as filters
from .models import Booking


class BookingFilter(filters.FilterSet):
    year = filters.NumberFilter(field_name="departure_date_time", lookup_expr="year")
    month = filters.NumberFilter(field_name="departure_date_time", lookup_expr="month")
    exact_departure_date = filters.DateFilter(field_name="departure_date_time", lookup_expr="date")
    product_id = filters.CharFilter(field_name="product_id")
    
    class Meta:
        model = Booking
        fields = [
            "year",
            "month",
            "exact_departure_date",
            "product_id",
            "user",
            "api_category",
            "status",
        ]