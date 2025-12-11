from decimal import Decimal
import json
import os
from django.http import HttpResponse, HttpResponseRedirect
import stripe
from django.shortcuts import get_object_or_404
from rest_framework import status, mixins, viewsets
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.decorators import api_view, permission_classes, action
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.exceptions import APIException
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
    IsAdminUser,
)
import urllib
from common.utils.guest_id_generate import generate_guest_id
from shop.helper import process_paypal_payment
from .sendMail import send_refund_email, sendVoucherMail
from shop.filters import BookingFilter
from blog.views import BlogPagination
from rest_framework import serializers
from django.db import transaction
from django.db.models import Count, Min, Avg, Q

from django.utils.timezone import now
from rest_framework.exceptions import ValidationError
from datetime import datetime, timedelta

# Assuming you have a Booking model
from django.db.models import Sum, Prefetch
from users.models import User
from shop.serializers import (
    BlockSlotSerializer,
    BookingCreateUpdateSerializer,
    BookingDetailSerializer,
    BookingListSerializer,
    GetBookingSerializer,
    OptionCreateUpdateSerializer,
    OptionListSerializer,
    ProductCreateUpdateSerializer,
    ProductDetailSerializer,
    ProductSerializer,
    ReviewCreateSerializer,
    ReviewSerializer,
    TagsSerializer,
    WishlistSerializer,
)
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter, SearchFilter
from shop.models import (
    Availability,
    BlockSlot,
    Booking,
    FixedTimeSlot,
    OperatingHours,
    Option,
    Product,
    Review,
    Tags,
    Wishlist,
    WishlistItem,
)
from .apis.base import BaseAPI
from common.utils.booking_pdf import generate_excel, generate_invoice, generate_pdf
import paypalrestsdk
from urllib.parse import quote

secret = os.environ.get("STRIP_SECRET")
stripe.api_key = secret
SITE_URL = os.environ.get("SITE_URL")


@api_view(["POST"])
@permission_classes([AllowAny])
def toursPaymentView(request):
    try:
        payment_method = request.data.get("payment_method")
        payment_provider = request.data.get("payment_gateway", "stripe")
        api_type = request.data.get("api_type", "g")
        booking_id = request.data.get("id")

        return_url = f"{SITE_URL}/checkout/{booking_id}/success"
        booking = None

        if api_type.upper() == "G":
            booking = get_object_or_404(Booking, id=booking_id)
        else:
            return Response(
                {"error": "Invalid Api Type", "success": False},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if booking and booking.status not in ["Confirmed", "Cancelled"]:
            try:
                email = booking.user.email if not booking.is_guest else booking.email
                amount = float(booking.total_amount)
                currency = (booking.currency_type or "usd").lower()

                if payment_provider.lower() == "paypal":
                    payment = process_paypal_payment(
                        amount=amount,
                        currency=currency,
                        email=email,
                        description=f"Booking #{booking_id}",
                        booking_id=booking_id,
                    )

                    if payment.get("status") == "success":
                        booking.paypal_payment_id = payment.get("payment_id")
                        booking.payment_gateway = "paypal"
                        booking.save()

                        return Response(
                            {
                                "success": True,
                                "approval_url": payment.get("approval_url"),
                                "payment_id": payment.get("payment_id"),
                            },
                            status=status.HTTP_200_OK,
                        )
                    else:
                        return Response(
                            {
                                "error": payment.get("error", "PayPal payment failed"),
                                "success": False,
                            },
                            status=status.HTTP_400_BAD_REQUEST,
                        )

                else:
                    payment_intent = stripe.PaymentIntent.create(
                        amount=int(amount * 100),
                        currency=currency,
                        description="Geeky Tours",
                        payment_method=payment_method,
                        receipt_email=email,
                        confirm=True,
                        return_url=return_url,
                    )

                    if payment_intent.status == "succeeded":
                        booking.stripe_payment_intent_id = payment_intent.id
                        booking.payment_gateway = "stripe"
                        booking.save()
                        tour = BaseAPI.update_detail_booking(
                            api_type=api_type, booking_id=booking_id
                        )
                        return Response(tour, status=status.HTTP_200_OK)
                    else:
                        serializer = GetBookingSerializer(booking).data
                        return Response(
                            {"data": serializer, "success": False},
                            status=status.HTTP_400_BAD_REQUEST,
                        )

            except stripe.error.StripeError as e:
                error_message = str(e)
                return Response(
                    {"error": error_message, "success": False},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            except Exception as e:
                error_message = str(e)
                return Response(
                    {"error": error_message, "success": False},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            return Response(
                {"error": "already paid or confirmed", "success": False},
                status=status.HTTP_400_BAD_REQUEST,
            )
    except APIException as e:
        print("APIException:", e)
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        print("Exception:", e)
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


@api_view(["GET"])
@permission_classes([AllowAny])
def toursPaymentPaypalReturnView(request):
    payment_id = request.GET.get("paymentId")
    payer_id = request.GET.get("PayerID")

    if not payment_id or not payer_id:
        return Response(
            {"error": "Missing payment parameters", "success": False},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        booking = get_object_or_404(Booking, paypal_payment_id=payment_id)
        payment = paypalrestsdk.Payment.find(payment_id)

        if payment.execute({"payer_id": payer_id}):
            booking.status = "Confirmed"
            booking.save()
            sendVoucherMail(booking)

            serializer = BookingDetailSerializer(booking).data
            booking_json = json.dumps(serializer, cls=DecimalEncoder)
            encoded_booking = urllib.parse.quote(booking_json)

            url = f"https://tourgeeky.com/confirm-checkout/success?api-type=G&id={booking.id}&booking={encoded_booking}"

            return HttpResponseRedirect(url)
        else:
            return HttpResponseRedirect(
                f"https://tourgeeky.com/confirm-checkout/failed?api-type=G&id={booking.id}"
                f"&error={quote(str(payment.error))}"
            )

    except Exception as e:
        return HttpResponseRedirect(
            f"https://tourgeeky.com/confirm-checkout/failed?api-type=G&id={booking.id}"
            f"&error={quote(str(e))}"
        )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def processRefund(request, id):
    try:
        booking_id = id
        reason = request.data.get("reason", "requested_by_customer")
        user = request.user
        booking = get_object_or_404(Booking, id=booking_id)
        if booking.is_guest:
            if not user.email or user.email.lower() != booking.email.lower():
                return Response(
                    {"error": "Invalid email for guest booking.", "success": False},
                    status=403,
                )
        else:
            if booking.user != user:
                return Response(
                    {"error": "Unauthorized access.", "success": False}, status=403
                )
        if booking.status == "Refunded":
            return Response(
                {"error": "Already refunded", "success": False},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if booking.stripe_payment_intent_id:
            if not booking.stripe_payment_intent_id:
                return Response(
                    {"error": "No payment intent associated", "success": False},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            amount = int(float(booking.total_amount) * 100)
            refund_params = {
                "payment_intent": booking.stripe_payment_intent_id,
                "reason": reason,
                "amount": amount,
            }

            refund = stripe.Refund.create(**refund_params)
            booking.stripe_refund_id = refund.id

        # Handle PayPal refund
        elif booking.paypal_payment_id:
            if not booking.paypal_payment_id:
                return Response(
                    {"error": "No PayPal payment associated", "success": False},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            paypalrestsdk.configure(
                {
                    "mode": os.environ.get("PAYPAL_MODE", "sandbox"),
                    "client_id": os.environ.get("PAYPAL_CLIENT_ID"),
                    "client_secret": os.environ.get("PAYPAL_CLIENT_SECRET"),
                }
            )

            # Get the sale ID (capture) first
            payment = paypalrestsdk.Payment.find(booking.paypal_payment_id)

            if not payment.transactions:
                return Response(
                    {
                        "error": "No transactions found for this payment",
                        "success": False,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Find the sale/capture ID
            sale_id = None
            for transaction in payment.transactions:
                for resource in transaction.related_resources:
                    if hasattr(resource, "sale"):
                        sale_id = resource.sale.id
                        break
                    if hasattr(resource, "capture"):
                        sale_id = resource.capture.id
                        break
                if sale_id:
                    break

            if not sale_id:
                return Response(
                    {"error": "Could not find sale/capture ID", "success": False},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Create refund
            refund = paypalrestsdk.Sale.find(sale_id).refund(
                {
                    "amount": {
                        "total": str(booking.total_amount),
                        "currency": booking.currency_type,
                    },
                    "description": f"Refund for booking #{booking.id}",
                    "reason": reason,
                }
            )

            if refund.success():
                booking.paypal_refund_id = refund.id
            else:
                return Response(
                    {"error": refund.error, "success": False},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        else:
            return Response(
                {"error": "No payment method associated", "success": False},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Update booking status
        booking.status = "Refunded"
        booking.save()
        send_refund_email(booking)

        return Response(
            {
                "success": True,
                "status": "succeeded",
                "amount": booking.total_amount,
                "refund_id": booking.stripe_refund_id or booking.paypal_refund_id,
            },
            status=status.HTTP_200_OK,
        )

    except stripe.error.StripeError as e:
        return Response(
            {"error": str(e), "success": False},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except paypalrestsdk.exceptions.ResourceNotFound as e:
        return Response(
            {"error": str(e), "success": False},
            status=status.HTTP_400_BAD_REQUEST,
        )
    except Exception as e:
        return Response(
            {"error": str(e), "success": False},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
@permission_classes([AllowAny])
def toursView(request):
    try:
        tours = BaseAPI.get_all_tours(request=request)
        return Response(tours, status=status.HTTP_200_OK)
    except APIException as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def toursDetailView(request, api_type, id):
    try:
        tour = BaseAPI.get_tour_detail(api_type=api_type, id=id, request=request)
        return Response(tour, status=status.HTTP_200_OK)
    except APIException as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["GET", "POST"])
@permission_classes([AllowAny])
def checkAvailabilityDetailView(request, api_type, id):
    try:
        if api_type.upper() == "G":
            data = request.data
            currency_type = request.GET.get("currency_type", "USD")
            requested_date = data.get("date")

            payload = {"requested_date": requested_date}

            if not requested_date:
                return Response(
                    {"error": "Missing date"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            tour = BaseAPI.check_availability(
                api_type=api_type, id=id, data=payload, currency_type=currency_type
            )
            return Response(tour, status=status.HTTP_200_OK)

        return Response(
            {"error": "Invalid Request"}, status=status.HTTP_400_BAD_REQUEST
        )
    except APIException as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["POST", "GET", "PATCH"])
@permission_classes([AllowAny])
def createBookingDetailView(request, api_type):
    if request.method == "POST":
        try:
            if api_type.upper() == "G":
                data = request.data
                print(data)
                if request.user.is_authenticated:
                    data["user_id"] = request.user.id
                else:
                    data["is_guest"] = True

                tour = BaseAPI.create_booking(
                    api_type=api_type, data=data, request=request
                )
                return Response(tour, status=status.HTTP_200_OK)
            else:
                return Response(
                    {"error": "Invalid Request"}, status=status.HTTP_400_BAD_REQUEST
                )
        except APIException as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    if request.method == "GET":
        try:
            booking_id = request.query_params.get("booking_id")
            if booking_id:
                tours = BaseAPI.get_detail_booking(
                    api_type=api_type, booking_id=booking_id
                )
                return Response(tours, status=status.HTTP_200_OK)
            else:
                bookings = Booking.objects.filter(user=request.user).order_by(
                    "-updated_at"
                )
                bookings_serializer = GetBookingSerializer(bookings, many=True).data
                return Response(
                    {"data": bookings_serializer, "success": True},
                    status=status.HTTP_200_OK,
                )

        except APIException as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    if request.method == "PATCH":
        try:
            data = request.data
            user_id = request.user.id
            data["user_id"] = user_id
            tours = BaseAPI.edit_booking(data, request)
            return Response(tours, status=status.HTTP_200_OK)
        except Exception as e:
            print("Exception:", e)
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["PATCH"])
@permission_classes([AllowAny])
def participantsEditView(request):
    if request.method == "PATCH":
        try:
            data = request.data
            if request.user.is_authenticated:
                data["user_id"] = request.user.id
            else:
                data["is_guest"] = True

            tour = BaseAPI.update_participants(data=data)
            return Response(tour, status=status.HTTP_200_OK)
        except APIException as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ReviewViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    permission_classes = [IsAuthenticated]
    pagination_class = BlogPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = [
        "user",
        "rating",
    ]
    search_fields = [
        "product_title",
        "user__email",
    ]
    ordering_fields = [
        "product_title",
        "user__email",
        "created_at",
        "basePrice",
    ]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ReviewCreateSerializer
        return ReviewSerializer

    def get_queryset(self):
        user_id = self.request.user.id
        user = User.objects.get(id=user_id)
        if user.is_staff or user.is_superuser:
            return Review.objects.all()
        return Review.objects.filter(user=user)

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[AllowAny],
        url_path="product/(?P<product_id>[^/.]+)",
    )
    def get_reviews_by_product(self, request, product_id=None):
        queryset = Review.objects.filter(product_id=product_id)
        rating_filter = request.query_params.get("rating", None)
        sort_by = request.query_params.get("sort_by", "most_recent")

        if rating_filter and rating_filter.isdigit():
            rating_value = int(rating_filter)
            if 1 <= rating_value <= 5:
                queryset = queryset.filter(rating=rating_value)

        if sort_by == "recommended":
            queryset = queryset.annotate(
                avg_rating=Avg("rating"), review_count=Count("id")
            ).order_by("-avg_rating", "-review_count", "-created_at")
        elif sort_by == "highest_rated":
            queryset = queryset.order_by("-rating", "-created_at")
        elif sort_by == "lowest_rated":
            queryset = queryset.order_by("rating", "-created_at")
        else:
            queryset = queryset.order_by("-created_at")

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def perform_create(self, serializer):
        user = self.request.user
        api_category = self.request.data.get("api_category", "g").upper()
        product_id = self.request.data.get("product_id")

        if not product_id:
            raise serializers.ValidationError({"error": "Product ID is required."})

        product_title = product_image = product_duration = product_location = (
            product_price
        ) = None

        if api_category == "G":
            product = (
                Product.objects.filter(pk=product_id).prefetch_related("images").first()
            )
            if not product:
                raise serializers.ValidationError({"error": "Product not found."})

            product_title = product.title
            product_duration = product.duration
            product_price = product.basePrice
            product_image = (
                self.request.build_absolute_uri(product.images.first().image.url)
                if product.images.exists()
                else None
            )
        else:
            product_title = self.request.data.get("product_title")
            product_image = self.request.data.get("product_image")
            product_duration = self.request.data.get("product_duration")
            product_location = self.request.data.get("product_location")
            product_price = self.request.data.get("product_price")

            missing_fields = [
                field
                for field in ["product_title", "product_image"]
                if not locals().get(field)
            ]
            if missing_fields:
                raise serializers.ValidationError(
                    {"error": f"Missing required fields: {', '.join(missing_fields)}."}
                )

        serializer.save(
            user=user,
            api_category=api_category,
            product_id=product_id,
            product_title=product_title,
            product_image=product_image,
            product_duration=product_duration,
            product_location=product_location,
            product_price=product_price,
        )


class WishListViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "GET":
            return WishlistSerializer
        return WishlistSerializer

    def get_queryset(self):
        user_id = self.request.user.id
        user = User.objects.get(id=user_id)
        if user.is_staff or user.is_superuser:
            return Wishlist.objects.all()
        return Wishlist.objects.filter(user=user)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)

        if not serializer.data:
            return Response({"data": []}, status=status.HTTP_200_OK)

        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["POST"],
        permission_classes=[IsAuthenticated],
        url_path="toggle-wishlist",
    )
    def toggle_wishlistitem(self, request):
        user = request.user
        product_id = request.data.get("product_id")
        api_type = request.data.get("api_type", "g").upper()

        if not product_id:
            return Response(
                {"error": "Missing required field: product_id."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        product_title = product_image = product_duration = product_location = (
            product_price
        ) = None

        if api_type == "G":
            product = Product.objects.filter(pk=product_id).first()
            if not product:
                return Response(
                    {"error": "Product not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            product_title = product.title
            product_duration = product.duration
            product_price = product.basePrice
            product_image = (
                request.build_absolute_uri(product.images.first().image.url)
                if product.images.exists()
                else None
            )
        else:
            product_title = request.data.get("product_title")
            product_image = request.data.get("product_image")
            product_duration = request.data.get("product_duration")
            product_location = request.data.get("product_location")
            product_price = request.data.get("product_price")

            missing_fields = [
                field
                for field in ["product_title", "product_image"]
                if not locals().get(field)
            ]
            if missing_fields:
                return Response(
                    {"error": f"Missing required fields: {', '.join(missing_fields)}."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        wishlist_item = WishlistItem.objects.filter(
            wishlist__user=user, product_id=product_id, api_category=api_type
        ).first()

        if wishlist_item:
            wishlist_item.delete()
            message, created = "Product removed from wishlist.", False
        else:
            wishlist, _ = Wishlist.objects.get_or_create(user=user)
            WishlistItem.objects.create(
                wishlist=wishlist,
                product_id=product_id,
                product_title=product_title,
                product_image=product_image,
                product_duration=product_duration,
                product_location=product_location,
                product_price=product_price,
                api_category=api_type,
            )
            message, created = "Product added to wishlist.", True

        return Response(
            {"message": message, "created": created}, status=status.HTTP_200_OK
        )

    @action(
        detail=False,
        methods=["POST"],
        permission_classes=[IsAuthenticated],
        url_path="clear-all",
    )
    def clear_all_wishlist(self, request):
        user = request.user
        wishlist = Wishlist.objects.filter(user=user).first()
        if wishlist:
            wishlist.wishitems.all().delete()
            return Response({"success": True, "message": "Wishlist cleared."}, status=status.HTTP_200_OK)
        return Response({"success": False, "message": "No wishlist found."}, status=status.HTTP_404_NOT_FOUND)


@api_view(["POST"])
@permission_classes([AllowAny])
def toursfilterView(request):
    try:
        tours = BaseAPI.get_filter_tours(
            request=request,
        )
        return Response(tours, status=status.HTTP_200_OK)
    except ValueError as e:
        print("ValueError:", e)
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        print("Exception:", e)
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["POST"])
@permission_classes([AllowAny])
def check_booking_qr_code_validation(request):
    if request.method == "POST":
        booking_id = request.data.get("booking_id")
        if booking_id:
            try:
                booking = Booking.objects.get(booking_id=booking_id)
                if booking.departure_date:
                    departure_date = booking.departure_date.date()
                    current_date = timezone.now().date()
                    departure_date_plus_3_days = departure_date + timedelta(days=3)
                    if current_date <= departure_date_plus_3_days and booking.is_valid:
                        return Response({"valid": True})
                    else:
                        return Response({"valid": False})
                else:
                    return Response(
                        {
                            "valid": False,
                            "message": "Departure date not provided for the booking.",
                        }
                    )
            except Booking.DoesNotExist:
                return Response({"valid": False, "message": "Booking does not exist."})
        else:
            return Response({"valid": False, "message": "Booking ID not provided."})
    else:
        return Response({"error": "Only POST requests are allowed."}, status=405)


class OptionViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Option.objects.filter(is_template=True)
    permission_classes = [AllowAny]

    def get_serializer_class(self):
        if self.action in ["list"]:
            return OptionListSerializer
        elif self.action in ["retrieve"]:
            return OptionListSerializer
        return OptionCreateUpdateSerializer

    def get_queryset(self):
        if self.request.method in ["GET"]:
            return Option.objects.filter(is_template=True)
        return Option.objects.filter(is_template=False)

    def create(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().partial_update(request, *args, **kwargs)


class TagsViewSet(viewsets.ModelViewSet):
    queryset = Tags.objects.all()
    serializer_class = TagsSerializer
    pagination_class = BlogPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    permission_classes = [IsAuthenticatedOrReadOnly]
    filterset_fields = []
    search_fields = ["name"]
    ordering_fields = ["name"]
    ordering = ["name"]

    def create(self, request, *args, **kwargs):
        is_many = isinstance(request.data, list)
        serializer = self.get_serializer(data=request.data, many=is_many)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        headers = self.get_success_headers(serializer.data)
        return Response(
            serializer.data, status=status.HTTP_201_CREATED, headers=headers
        )


class ProductViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Product.objects.all()
    permission_classes = [AllowAny]
    pagination_class = BlogPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = [
        "languageType",
        "category",
        "status",
        "isFoodIncluded",
        "isTransportIncluded",
        "departure_from",
    ]
    search_fields = [
        "title",
        "metaTitle",
        "metaDescription",
        "description",
        "basePrice",
        "cancellationPolicy",
        "contactInformation",
        "termsAndConditions",
        "bookingInformation",
    ]
    ordering_fields = [
        "createdAt",
        "updatedAt",
        "title",
        "basePrice",
        "duration",
        "category",
        "status",
    ]
    ordering = ["-createdAt"]
    parser_classes = (MultiPartParser, FormParser)

    def get_serializer_class(self):
        if self.action in ["list"]:
            return ProductSerializer
        elif self.action in ["retrieve"]:
            return ProductDetailSerializer
        return ProductCreateUpdateSerializer

    def create(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().partial_update(request, *args, **kwargs)


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    permission_classes = [IsAuthenticated]
    pagination_class = BlogPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = BookingFilter
    search_fields = [
        "booking_reference",
        "product_title",
        "user__email",
        "user__first_name",
        "duration",
        "departure_from",
        "location",
    ]
    ordering_fields = [
        "product_title",
        "user__email",
        "title",
        "total_amount",
        "created_at",
        "duration",
        "status",
        "departure_date_time",
        "product_id",
    ]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        if self.action == "list":
            return BookingListSerializer
        elif self.action == "retrieve":
            return BookingDetailSerializer
        elif self.action in ["create", "update", "partial_update"]:
            return BookingCreateUpdateSerializer
        return BookingListSerializer

    def get_queryset(self):
        user = self.request.user
        email = user.email if user.is_authenticated else None

        if user.is_staff or user.is_superuser:
            queryset = Booking.objects.all()
        else:
            queryset = Booking.objects.filter(Q(user=user) | Q(email=email))

        self._update_expired_bookings(queryset.filter(status="Reserved"))

        return queryset

    def _update_expired_bookings(self, reserved_bookings):
        now = timezone.now()
        expired_bookings = reserved_bookings.filter(
            created_at__lte=now - timedelta(hours=1)
        )
        expired_bookings.update(status="Expired")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_update(self, serializer):
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        try:
            instance = self.get_object()

            # Only allow deletion of Reserved bookings
            if instance.status != "Reserved":
                return Response(
                    {"error": "Only reserved bookings can be deleted"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # For guest bookings, verify guest_id matches
            if instance.is_guest:
                guest_id = request.query_params.get("guest_id")
                if not guest_id or instance.guest_id != guest_id:
                    return Response(
                        {"error": "Guest ID mismatch"}, status=status.HTTP_403_FORBIDDEN
                    )

            self.perform_destroy(instance)
            return Response(status=status.HTTP_204_NO_CONTENT)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(
        detail=False, methods=["get"], permission_classes=[AllowAny], url_path="guest"
    )
    def get_guest_bookings(self, request):
        guest_id = request.query_params.get("guest_id")
        if guest_id and "verify_guest_id(guest_id)":
            bookings = Booking.objects.filter(
                guest_id=guest_id, status="Reserved", is_guest=True
            ).order_by("-created_at")
            page = self.paginate_queryset(bookings)
            if page is not None:
                serializer = self.get_serializer(page, many=True)
                return self.get_paginated_response(serializer.data)

            serializer = self.get_serializer(bookings, many=True)
            return Response(
                {
                    "guest_id": guest_id,
                    "results": serializer.data,
                    "count": bookings.count(),
                }
            )
        else:
            new_guest_id = generate_guest_id()
            return Response(
                {
                    "guest_id": new_guest_id,
                    "results": [],
                    "count": 0,
                },
                status=status.HTTP_200_OK,
            )

    @action(
        detail=True,
        methods=["get", "patch", "delete"],
        permission_classes=[AllowAny],
        url_path=r"guest/(?P<guest_id>.+)",
    )
    def get_guest_booking_detail(self, request, pk=None, guest_id=None):
        if not pk or not guest_id:
            return Response(
                {"error": "Both booking ID and guest ID are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not "verify_guest_id(guest_id)":
            return Response(
                {"error": "Invalid guest ID format"}, status=status.HTTP_400_BAD_REQUEST
            )
        if request.method == "GET":
            try:
                booking = Booking.objects.get(pk=pk, guest_id=guest_id, is_guest=True)
                return Response(BookingDetailSerializer(booking).data)

            except Booking.DoesNotExist:
                return Response(
                    {"error": "Booking not found or access denied"},
                    status=status.HTTP_404_NOT_FOUND,
                )
        if request.method == "PATCH":
            try:
                booking = Booking.objects.get(pk=pk, guest_id=guest_id, is_guest=True)
                guest_data = {
                    "email": request.data.get("email", None),
                    "date_of_birth": request.data.get("date_of_birth", None),
                    "phone": request.data.get("phone", None),
                    "address": request.data.get("address", None),
                    "city": request.data.get("city", None),
                    "country": request.data.get("country", None),
                    "blood_group": request.data.get("blood_group", None),
                    "first_name": request.data.get("first_name", None),
                    "last_name": request.data.get("last_name", None),
                }
                guest_data = {k: v for k, v in guest_data.items() if v is not None}
                for attr, value in guest_data.items():
                    setattr(booking, attr, value)

                booking.save()

                return Response(
                    BookingDetailSerializer(booking).data, status=status.HTTP_200_OK
                )

            except Booking.DoesNotExist:
                return Response(
                    {"error": "Booking not found or access denied"},
                    status=status.HTTP_404_NOT_FOUND,
                )
            except Exception as e:
                return Response(
                    {"error": str(e)},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if request.method == "DELETE":
            try:
                booking = Booking.objects.get(pk=pk, guest_id=guest_id, is_guest=True)

                if booking.status != "Reserved":
                    return Response(
                        {"error": "Only reserved bookings can be deleted"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                booking.delete()
                return Response(status=status.HTTP_204_NO_CONTENT)

            except Booking.DoesNotExist:
                return Response(
                    {"error": "Booking not found or access denied"},
                    status=status.HTTP_404_NOT_FOUND,
                )
            except Exception as e:
                return Response(
                    {"error": str(e)},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        else:
            return Response(
                {"error": "Page not found"}, status=status.HTTP_404_NOT_FOUND
            )


def calculate_average(total, days):
    return total / days if days > 0 else 0


def calculate_percentage_difference(current_avg, all_time_avg):
    if all_time_avg == 0:
        return 100 if current_avg > 0 else 0
    return ((current_avg - all_time_avg) / all_time_avg) * 100


@api_view(["POST"])
@permission_classes([AllowAny])
def download_booking(request):
    booking_id = request.data.get("booking")
    format_type = request.data.get("format", "excel")
    invoice_or_confirmation_payment = request.data.get("pdf_type", "invoice")

    booking = get_object_or_404(Booking, pk=booking_id)

    if format_type == "excel":
        output = generate_excel(booking)
        response = HttpResponse(
            output.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = (
            f'attachment; filename="booking_{booking.id}.xlsx"'
        )
        return response

    elif format_type == "pdf":
        if invoice_or_confirmation_payment == "invoice":
            buffer = generate_invoice(booking)
            filename = f"invoice_{booking.id}.pdf"
        else:
            buffer = generate_pdf(booking)
            filename = f"booking_confirmation_{booking.id}.pdf"

        response = HttpResponse(buffer, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
    else:
        return Response({"error": "Invalid format specified."}, status=400)


@api_view(["GET"])
@permission_classes([IsAdminUser])
def dashboard_data(request, *args, **kwargs):
    try:
        day_param = int(request.query_params.get("day", "7"))
        today = now()
        start_date = today - timedelta(days=day_param)
        previous_period_start = start_date - timedelta(days=day_param)

        current_period = Booking.objects.filter(
            created_at__gte=start_date, status="Confirmed"
        ).aggregate(
            bookings=Count("id"),
            sales=Sum("original_gross_amount"),
            revenue=Sum("original_total_amount"),
        )

        previous_period = Booking.objects.filter(
            created_at__gte=previous_period_start,
            created_at__lt=start_date,
            status="Confirmed",
        ).aggregate(
            bookings=Count("id"),
            sales=Sum("original_gross_amount"),
            revenue=Sum("original_total_amount"),
        )

        all_time = Booking.objects.filter(status="Confirmed").aggregate(
            bookings=Count("id"),
            sales=Sum("original_gross_amount"),
            revenue=Sum("original_total_amount"),
            first_booking=Min("created_at"),
        )

        # Cancellations data
        cancellations = {
            "all_time": Booking.objects.filter(status="Cancelled").count(),
            "current_period": Booking.objects.filter(
                created_at__gte=start_date, status="Cancelled"
            ).count(),
        }

        # Calculate percentages (current vs previous period)
        def calculate_change(current, previous):
            if previous == 0:
                return 100.0 if current > 0 else 0.0
            return ((current - previous) / previous) * 100

        bookings_change = calculate_change(
            current_period["bookings"] or 0, previous_period["bookings"] or 0
        )
        sales_change = calculate_change(
            float(current_period["sales"] or 0), float(previous_period["sales"] or 0)
        )
        revenue_change = calculate_change(
            float(current_period["revenue"] or 0),
            float(previous_period["revenue"] or 0),
        )
        cancellations_change = calculate_change(
            cancellations["current_period"],
            Booking.objects.filter(
                created_at__gte=previous_period_start,
                created_at__lt=start_date,
                status="Cancelled",
            ).count(),
        )

        # Recent bookings
        recent_bookings = Booking.objects.filter(status="Confirmed").order_by(
            "-created_at"
        )[:10]
        recent_bookings_serializer = BookingListSerializer(recent_bookings, many=True)

        data = {
            "total_bookings": all_time["bookings"],
            "bookings_for_provided_days": current_period["bookings"],
            "bookings_percent_difference": f"{bookings_change:+.2f}%",
            "total_sales": f"${float(all_time['sales'] or 0):,.2f}",
            "sales_for_provided_days": f"${float(current_period['sales'] or 0):,.2f}",
            "sales_percent_difference": f"{sales_change:+.2f}%",
            "total_revenue": f"${float(all_time['revenue'] or 0):,.2f}",
            "revenue_for_provided_days": f"${float(current_period['revenue'] or 0):,.2f}",
            "revenue_percent_difference": f"{revenue_change:+.2f}%",
            "total_cancellations": cancellations["all_time"],
            "cancellations_for_provided_days": cancellations["current_period"],
            "cancellations_percent_difference": f"{cancellations_change:+.2f}%",
            "recent_bookings": recent_bookings_serializer.data,
        }

        return Response(
            {"success": True, "message": "Dashboard data retrieved", "data": data},
            status=status.HTTP_200_OK,
        )

    except Exception as e:
        return Response(
            {"error": "Internal Server Error", "details": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["GET"])
@permission_classes([AllowAny])
def availability_summary(request):
    month = int(request.GET.get("month", datetime.today().month))
    year = int(request.GET.get("year", datetime.today().year))

    start_date = datetime(year, month, 1)
    last_day = (start_date.replace(day=28) + timedelta(days=4)).replace(
        day=1
    ) - timedelta(days=1)

    products = (
        Product.objects.select_related("option")
        .prefetch_related(
            Prefetch(
                "option__availabilities",
                queryset=Availability.objects.prefetch_related(
                    Prefetch("fixed_time_slots", queryset=FixedTimeSlot.objects.all()),
                    Prefetch("operating_hours", queryset=OperatingHours.objects.all()),
                    "pricing_tiers",
                ),
            )
        )
        .filter(option__is_template=False, status=True)
    )

    block_slots = BlockSlot.objects.filter(
        date__year=year,
        date__month=month,
    ).select_related("product", "option")

    # Updated block_slot_dict to explicitly handle None values
    block_slot_dict = {
        (
            bs.product_id,
            bs.option_id,
            bs.date,
            bs.start_time.strftime("%H:%M"),
            bs.end_time.strftime("%H:%M"),
        ): bs.max_participants if bs.max_participants is not None else None
        for bs in block_slots
    }

    # FIX: Remove select_related since product_id is not a foreign key
    bookings = Booking.objects.filter(
        departure_date_time__year=year,
        departure_date_time__month=month,
        status__in=["Confirmed", "Reserved"]
    ).prefetch_related('participants')

    # Create a proper booking dictionary with time slot grouping
    booking_dict = {}
    for booking in bookings:
        if booking.start_time is None or booking.end_time is None:
            continue

        # FIX: Use booking.product_id directly (it's a CharField)
        key = (
            booking.product_id,  # This is already a string
            booking.departure_date_time.date(),
            booking.start_time.strftime("%H:%M"),
            booking.end_time.strftime("%H:%M"),
        )
        
        # Calculate total booked for this time slot
        total_booked = sum(participant.quantity for participant in booking.participants.all())
        
        if key in booking_dict:
            booking_dict[key] += total_booked
        else:
            booking_dict[key] = total_booked

    response_data = []

    for day in range(1, last_day.day + 1):
        date = datetime(year, month, day).date()
        day_of_week = date.strftime("%A").lower()

        day_data = {"date": date.strftime("%Y-%m-%d"), "products": []}

        for product in products:
            option = product.option
            if not option:
                continue

            product_data = {
                "product_id": product.id,
                "title": product.title,
                "options": [],
            }

            for availability in option.availabilities.all():
                if availability.start_date > date or (
                    availability.end_date and availability.end_date < date
                ):
                    continue

                option_data = {
                    "option_id": option.id,
                    "name": option.name,
                    "availability_type": availability.availability_type,
                }

                if availability.availability_type == "fixed":
                    time_slots = []
                    for slot in availability.fixed_time_slots.filter(
                        day__icontains=day_of_week
                    ):
                        block_slot_key = (
                            product.id,
                            option.id,
                            date,
                            slot.start_time.strftime("%H:%M"),
                            slot.end_time.strftime("%H:%M"),
                        )
                        block_slot_capacity = block_slot_dict.get(block_slot_key)

                        # If block slot exists, use its capacity (even if 0)
                        if block_slot_key in block_slot_dict:
                            total_capacity = block_slot_capacity
                        else:
                            total_capacity = (
                                availability.pricing_tiers.aggregate(
                                    total_capacity=Sum("max_participants")
                                )["total_capacity"]
                                or 0
                            )

                        # FIX: Use product.id directly (it's an integer, but booking.product_id is string)
                        booking_key = (
                            str(product.id),  # Convert to string to match booking.product_id
                            date,
                            slot.start_time.strftime("%H:%M"),
                            slot.end_time.strftime("%H:%M"),
                        )
                        total_booked = booking_dict.get(booking_key, 0)

                        # Calculate available capacity
                        if total_capacity is None:
                            # No block slot and no pricing tiers
                            available_capacity = 0
                            is_available = False
                        elif total_capacity == 0:
                            available_capacity = 0  # Explicitly closed
                            is_available = False
                        else:
                            available_capacity = max(0, total_capacity - total_booked)
                            is_available = available_capacity > 0

                        time_slots.append(
                            {
                                "start_time": slot.start_time.strftime("%H:%M"),
                                "end_time": slot.end_time.strftime("%H:%M"),
                                "total_capacity": total_capacity if total_capacity is not None else 0,
                                "total_booked": total_booked,
                                "available_capacity": available_capacity,
                                "is_available": is_available,
                            }
                        )

                    option_data["time_slots"] = time_slots

                elif availability.availability_type == "operating":
                    operating_hours_list = []
                    for operating_hours in availability.operating_hours.filter(
                        day__icontains=day_of_week
                    ):
                        block_slot_key = (
                            product.id,
                            option.id,
                            date,
                            operating_hours.opening_time.strftime("%H:%M"),
                            operating_hours.closing_time.strftime("%H:%M"),
                        )
                        block_slot_capacity = block_slot_dict.get(block_slot_key)

                        if block_slot_key in block_slot_dict:
                            total_capacity = block_slot_capacity
                        else:
                            total_capacity = (
                                availability.pricing_tiers.aggregate(
                                    total_capacity=Sum("max_participants")
                                )["total_capacity"]
                                or 0
                            )

                        # FIX: Use product.id directly
                        booking_key = (
                            str(product.id),  # Convert to string to match booking.product_id
                            date,
                            operating_hours.opening_time.strftime("%H:%M"),
                            operating_hours.closing_time.strftime("%H:%M"),
                        )
                        total_booked = booking_dict.get(booking_key, 0)

                        if total_capacity is None:
                            available_capacity = 0
                            is_available = False
                        elif total_capacity == 0:
                            available_capacity = 0
                            is_available = False
                        else:
                            available_capacity = max(0, total_capacity - total_booked)
                            is_available = available_capacity > 0

                        operating_hours_list.append(
                            {
                                "opening_time": operating_hours.opening_time.strftime(
                                    "%H:%M"
                                ),
                                "closing_time": operating_hours.closing_time.strftime(
                                    "%H:%M"
                                ),
                                "total_capacity": total_capacity if total_capacity is not None else 0,
                                "total_booked": total_booked,
                                "available_capacity": available_capacity,
                                "is_available": is_available,
                            }
                        )

                    option_data["operating_hours"] = operating_hours_list

                if availability.availability_type == "fixed" and option_data.get("time_slots"):
                    product_data["options"].append(option_data)
                elif availability.availability_type == "operating" and option_data.get("operating_hours"):
                    product_data["options"].append(option_data)

            if product_data["options"]:
                day_data["products"].append(product_data)

        response_data.append(day_data)

    return Response(response_data)
# @api_view(["POST"])
# def create_or_update_blockslot(request):
#     data = request.data
#     try:
#         instance = BlockSlot.objects.get(
#             availability_type=data.get("availability_type"),
#             option_id=data.get("option"),
#             product_id=data.get("product"),
#             date=data.get("date"),
#             start_time=data.get("start_time"),
#             end_time=data.get("end_time"),
#         )
#         serializer = BlockSlotSerializer(instance, data=data, partial=True)
#         serializer.is_valid(raise_exception=True)
#         serializer.save()
#         return Response(serializer.data, status=status.HTTP_200_OK)
#     except BlockSlot.DoesNotExist:
#         serializer = BlockSlotSerializer(data=data)
#         try:
#             serializer.is_valid(raise_exception=True)
#             serializer.save()
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#         except ValidationError as e:
#             return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
def create_or_update_blockslot(request):
    data = request.data
    # Handle both single and bulk updates
    if isinstance(data, list):
        # Bulk operation
        results = []
        for item in data:
            try:
                instance = BlockSlot.objects.get(
                    availability_type=item.get("availability_type"),
                    option_id=item.get("option"),
                    product_id=item.get("product"),
                    date=item.get("date"),
                    start_time=item.get("start_time"),
                    end_time=item.get("end_time"),
                )
                serializer = BlockSlotSerializer(instance, data=item, partial=True)
                serializer.is_valid(raise_exception=True)
                serializer.save()
                results.append(serializer.data)
            except BlockSlot.DoesNotExist:
                serializer = BlockSlotSerializer(data=item)
                try:
                    serializer.is_valid(raise_exception=True)
                    serializer.save()
                    results.append(serializer.data)
                except ValidationError as e:
                    results.append({"error": str(e), "data": item})

        # Check if any errors occurred
        errors = [r for r in results if "error" in r]
        if errors:
            return Response({"errors": errors}, status=status.HTTP_400_BAD_REQUEST)
        return Response(results, status=status.HTTP_200_OK)
    else:
        # Single operation (original code)
        try:
            instance = BlockSlot.objects.get(
                availability_type=data.get("availability_type"),
                option_id=data.get("option"),
                product_id=data.get("product"),
                date=data.get("date"),
                start_time=data.get("start_time"),
                end_time=data.get("end_time"),
            )
            serializer = BlockSlotSerializer(instance, data=data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        except BlockSlot.DoesNotExist:
            serializer = BlockSlotSerializer(data=data)
            try:
                serializer.is_valid(raise_exception=True)
                serializer.save()
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            except ValidationError as e:
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([AllowAny])
def download_receipt(request):
    try:
        data = json.loads(request.body)
        booking_id = data.get("booking")
        guest_id = data.get("guest_id")
        if not booking_id:
            return Response({"error": "Booking ID is required"}, status=400)

        if request.user.is_authenticated:
            booking = Booking.objects.get(id=booking_id)
        else:
            if not guest_id:
                return Response(
                    {"message": "Guest ID is required for anonymous users"}, status=400
                )
            booking = Booking.objects.get(
                id=booking_id, guest_id=guest_id, is_guest=True
            )
        buffer = generate_pdf(booking)
        response = HttpResponse(buffer, content_type="application/pdf")
        response["Content-Disposition"] = (
            f'attachment; filename="TourGeeky_Booking_{booking_id}.pdf"'
        )
        return response

    except Booking.DoesNotExist:
        return Response({"error": "Booking not found or access denied"}, status=404)
    except json.JSONDecodeError:
        return Response({"error": "Invalid JSON data"}, status=400)
    except Exception as e:
        import traceback

        traceback.print_exc()
        return Response(
            {"error": "Failed to generate receipt", "details": str(e)}, status=500
        )
