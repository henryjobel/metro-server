from django.urls import include, path

from .views import (
    OptionViewSet,
    ProductViewSet,
    BookingViewSet,
    ReviewViewSet,
    TagsViewSet,
    WishListViewSet,
    availability_summary,
    create_or_update_blockslot,
    download_booking,
    download_receipt,
    participantsEditView,
    processRefund,
    toursPaymentPaypalReturnView,
    toursView,
    dashboard_data,
    toursDetailView,
    toursfilterView,
    toursPaymentView,
    createBookingDetailView,
    checkAvailabilityDetailView,
    check_booking_qr_code_validation,
)
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register("products", ProductViewSet, basename="product")
router.register("tags", TagsViewSet, basename="tag")
router.register("options", OptionViewSet, basename="option")
router.register("wishlists", WishListViewSet, basename="wishlist")
router.register("reviews", ReviewViewSet, basename="review")
router.register("bookings", BookingViewSet, basename="booking")


app_name = "shop"

urlpatterns = [
    path("tours/", toursView, name="tour"),
    path("tours-filter/", toursfilterView, name="tour"),
    path("tours/<str:api_type>/<str:id>/", toursDetailView, name="tour-detail"),
    path(
        "tours/<str:api_type>/<str:id>/available/",
        checkAvailabilityDetailView,
        name="tour-check-with-date",
    ),
    path(
        "tours/<str:api_type>/create/bookings/",
        createBookingDetailView,
        name="tour-with-reservation-id",
    ),
    path("tours/payment/", toursPaymentView, name="tour-payment"),
    path(
        "tours/paypal-return/",
        toursPaymentPaypalReturnView,
        name="tour-payment-paypal-return",
    ),
    # path(
    #     "tours/payment/paypal-cencel/",
    #     toursPaymentPaypalCancelView,
    #     name="tour-payment-paypal-cancel",
    # ),
    path("refund/<str:id>/", processRefund, name="process-refund"),
    path(
        "validate-qr-code/",
        check_booking_qr_code_validation,
        name="check_booking_qr_code_validation",
    ),
    path("dashboard-data/", dashboard_data, name="dashboard-data"),
    path("availability-summary/", availability_summary, name="availability-summary"),
    path("blockslots/", create_or_update_blockslot, name="blockslot-create-or-update"),
    path("invoices-download/", download_booking, name="booking-download"),
    path("download-receipt/", download_receipt, name="download-recept"),
    path("participants/", participantsEditView, name="participant"),
    path("", include(router.urls)),
]
