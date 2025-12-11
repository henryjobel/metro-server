from datetime import datetime
from decimal import Decimal
from django.utils import timezone
from django.db import transaction, IntegrityError
from django.core.exceptions import ObjectDoesNotExist
from blog.models import Blog, Reel
from blog.serializers import BlogListSerializer, ReelSerializer
from common.utils.convert_currency import convert_currency
from common.utils.guest_id_generate import generate_guest_id, verify_guest_id
from shop.sendMail import sendVoucherMail
from users.models import User
from shop.serializers import (
    GetBookingSerializer,
    ProductDetailSerializer,
    ProductSerializer,
)
from shop.models import (
    Availability,
    Booking,
    Participant,
    PricingTier,
    Product,
    Review,
)
from django.db.models import OuterRef, Subquery
from django.core.exceptions import ValidationError


class GltAPI:
    @staticmethod
    def get_tours(request=None):
        products = Product.objects.filter(status=True)
        
        if request and request.GET.get('date'):
            try:                
                available_products = []
                for product in products:
                    availability = Product.check_availability(
                        product.id, 
                        request.GET.get('date'),
                        currency=request.GET.get('currency_type', 'USD')
                    )
                    
                    if availability and any(slot.get('time_slots', []) for slot in availability):
                        available_products.append(product)
                products = available_products
            except:
                pass
        tour_serializer = ProductSerializer(
            products, many=True, context={"request": request}
        )
        return tour_serializer.data

    @staticmethod
    def get_reels(request=None):
        reel = Reel.objects.all().order_by("created_at")[:4]
        reel_serializer = ReelSerializer(reel, many=True, context={"request": request})
        return reel_serializer.data

    @staticmethod
    def get_blogs(request=None):
        blog = Blog.objects.all().order_by("-created_at")[:4]
        blog_serializer = BlogListSerializer(
            blog, many=True, context={"request": request}
        )
        return blog_serializer.data

    @staticmethod
    def get_popular_products(request=None):
        latest_reviews = Review.objects.filter(
            product_id=OuterRef("pk"), rating__gt=2
        ).order_by("-created_at")

        products = (
            Product.objects.annotate(
                latest_review=Subquery(latest_reviews.values("created_at")[:1])
            )
            .filter(latest_review__isnull=False, status=True)
            .order_by("-latest_review")[:8]
        )

        product_serializer = ProductSerializer(
            products, many=True, context={"request": request}
        )
        return product_serializer.data

    @staticmethod
    def get_tour_detail(id, request=None):
        products = Product.objects.get(id=id)
        tour_serializer = ProductDetailSerializer(
            products, context={"request": request}
        )
        return tour_serializer.data

    @staticmethod
    def check_availability(api_type, id, data=None, currency_type="USD"):
        if api_type.upper() == "G":
            availability = Product.check_availability(
                id, data["requested_date"], currency=currency_type
            )
            return availability
        else:
            return {"error": "Invalid API Type"}

    @staticmethod
    def create_booking(data, request=None):
        currency_type = request.GET.get("currency_type", "USD")
        required_fields = [
            "product_id",
            "departure_date",
            "start_time",
            "end_time",
            "items",
            "availability_id",
        ]

        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field: {field}")

        try:
            with transaction.atomic():
                usd_gross_amount = Decimal("0")
                usd_total_amount = Decimal("0")
                requested_gross_amount = Decimal("0")
                requested_total_amount = Decimal("0")

                tour = Product.objects.get(id=data["product_id"])
                availability = Availability.objects.get(id=data["availability_id"])
                discount = getattr(availability, "discount", None)

                departure_date = datetime.strptime(
                    data["departure_date"], "%Y-%m-%d"
                ).date()
                start_time = datetime.strptime(data["start_time"], "%H:%M:%S").time()
                departure_date_time = datetime.combine(departure_date, start_time)

                price_ids = [item["price_id"] for item in data["items"]]
                pricing_tiers = PricingTier.objects.filter(id__in=price_ids)
                price_lookup = {str(tier.id): tier for tier in pricing_tiers}

                for item in data["items"]:
                    if str(item["price_id"]) not in price_lookup:
                        raise ValueError(f"Invalid price ID: {item['price_id']}")

                image_url = (
                    tour.images.first().image.url if tour.images.exists() else ""
                )
                if image_url and not image_url.startswith("http"):
                    image_url = request.build_absolute_uri(image_url)

                user = None
                guest_id = None

                if data.get("user_id"):
                    user = User.objects.get(id=data["user_id"])
                elif data.get("guest_id"):
                    if 'verify_guest_id(data.get("guest_id"))':
                        guest_id = data.get("guest_id")

                    else:
                        raise ValueError("Missing guest id")

                booking = Booking.objects.create(
                    user=user,
                    is_guest=data.get("is_guest", False),
                    guest_id=guest_id,
                    # email=data.get("email"),
                    # first_name=data.get("first_name"),
                    # last_name=data.get("last_name"),
                    # city=data.get("city"),
                    # country=data.get("country"),
                    # blood_group=data.get("blood_group"),
                    # date_of_birth=data.get("date_of_birth"),
                    # address=data.get("address"),
                    # phone=data.get("phone"),
                    product_id=data["product_id"],
                    product_title=tour.title,
                    availability_type=availability.availability_type,
                    availability_id=availability.id,
                    duration=tour.duration,
                    start_time=start_time,
                    end_time=data["end_time"],
                    departure_from=tour.departure_from,
                    departure_date_time=departure_date_time,
                    product_thumbnail=image_url,
                    total_amount=Decimal("0"),
                    gross_amount=Decimal("0"),
                    original_total_amount=Decimal("0"),
                    original_gross_amount=Decimal("0"),
                    currency_type=currency_type,
                    api_category="G",
                    status="Reserved",
                )

                for item in data["items"]:
                    pricing_tier = price_lookup[str(item["price_id"])]
                    quantity = Decimal(
                        str(item["quantity"])
                    )  # Convert quantity to Decimal

                    # Original USD prices
                    usd_price = Decimal(str(pricing_tier.price))
                    usd_discounted_price = usd_price

                    # Apply discount if applicable
                    if discount and discount.is_booking_date_active(
                        departure_date_time
                    ):
                        if (
                            not discount.tiers.exists()
                            or pricing_tier in discount.tiers.all()
                        ):
                            if discount.discount_type == "percent":
                                usd_discounted_price = (
                                    usd_price
                                    * (Decimal("100") - Decimal(str(discount.percent)))
                                    / Decimal("100")
                                )
                            elif discount.discount_type == "fixed":
                                usd_discounted_price = max(
                                    usd_price - Decimal(str(discount.fixed_amount)),
                                    Decimal("0"),
                                )

                    # Convert to requested currency
                    requested_price = Decimal(
                        str(convert_currency(float(usd_price), "USD", currency_type))
                    )
                    requested_discounted_price = Decimal(
                        str(
                            convert_currency(
                                float(usd_discounted_price), "USD", currency_type
                            )
                        )
                    )

                    # Calculate amounts using Decimal operations
                    usd_gross_amount += usd_price * quantity
                    usd_total_amount += usd_discounted_price * quantity
                    requested_gross_amount += requested_price * quantity
                    requested_total_amount += requested_discounted_price * quantity

                    # Create participant
                    Participant.objects.create(
                        booking=booking,
                        participant_type=f"{pricing_tier.participant_type.name} ({pricing_tier.participant_type.min_age}-{pricing_tier.participant_type.max_age} years) ",
                        tier_id=pricing_tier.id,
                        option_name=pricing_tier.availability.option.name
                        if pricing_tier.availability.option
                        else "Default",
                        quantity=int(quantity),
                        cost_per_unit=requested_price,
                        discounted_cost_per_unit=requested_discounted_price,
                        original_cost_per_unit=usd_price,
                        original_discounted_cost_per_unit=usd_discounted_price,
                        currency_type=currency_type,
                    )

                # Update booking with Decimal values
                booking.gross_amount = requested_gross_amount
                booking.total_amount = requested_total_amount
                booking.original_gross_amount = usd_gross_amount
                booking.original_total_amount = usd_total_amount
                booking.save()

                booking_serializer = GetBookingSerializer(booking)
                serialized_data = booking_serializer.data
                return serialized_data

        except ObjectDoesNotExist as e:
            raise ValueError(f"Invalid reference: {e}")
        except IntegrityError as e:
            raise ValueError(f"Database error: {e}")
        except Exception as e:
            raise ValueError(f"An unexpected error occurred: {str(e)}")

    @staticmethod
    def edit_booking(data, request=None):
        currency_type = request.GET.get("currency_type", "USD")
        required_fields = [
            "booking_id",
            "user_id",
            "departure_date",
            "start_time",
            "end_time",
            "items",
            "availability_id",
        ]

        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field: {field}")

        try:
            with transaction.atomic():
                booking = Booking.objects.get(
                    id=data["booking_id"], user_id=data["user_id"]
                )

                # Check if departure is within 24 hours
                current_time = timezone.now()
                time_until_departure = booking.departure_date_time - current_time
                if booking.status != "Reserved" and  time_until_departure.total_seconds() <= 86400:  # 24 hours in seconds
                    raise ValueError("Cannot edit booking within 24 hours of departure")

                usd_gross_amount = Decimal("0")
                usd_total_amount = Decimal("0")
                requested_gross_amount = Decimal("0")
                requested_total_amount = Decimal("0")

                availability = Availability.objects.get(id=data["availability_id"])
                discount = getattr(availability, "discount", None)

                departure_date = datetime.strptime(
                    data["departure_date"], "%Y-%m-%d"
                ).date()
                start_time = datetime.strptime(data["start_time"], "%H:%M:%S").time()
                departure_date_time = datetime.combine(departure_date, start_time)

                price_ids = [item["price_id"] for item in data["items"]]
                pricing_tiers = PricingTier.objects.filter(id__in=price_ids)
                price_lookup = {str(tier.id): tier for tier in pricing_tiers}

                for item in data["items"]:
                    if str(item["price_id"]) not in price_lookup:
                        raise ValueError(f"Invalid price ID: {item['price_id']}")

                # Update booking fields
                booking.availability_type = availability.availability_type
                booking.availability_id = availability.id
                booking.start_time = start_time
                booking.end_time = data["end_time"]
                booking.departure_date_time = departure_date_time
                booking.currency_type = currency_type

                # Delete existing participants
                booking.participants.all().delete()

                # Create new participants and calculate amounts
                for item in data["items"]:
                    pricing_tier = price_lookup[str(item["price_id"])]
                    quantity = Decimal(str(item["quantity"]))

                    # Original USD prices
                    usd_price = Decimal(str(pricing_tier.price))
                    usd_discounted_price = usd_price

                    # Apply discount if applicable
                    if discount and discount.is_booking_date_active(
                        departure_date_time
                    ):
                        if (
                            not discount.tiers.exists()
                            or pricing_tier in discount.tiers.all()
                        ):
                            if discount.discount_type == "percent":
                                usd_discounted_price = (
                                    usd_price
                                    * (Decimal("100") - Decimal(str(discount.percent)))
                                    / Decimal("100")
                                )
                            elif discount.discount_type == "fixed":
                                usd_discounted_price = max(
                                    usd_price - Decimal(str(discount.fixed_amount)),
                                    Decimal("0"),
                                )

                    # Convert to requested currency
                    requested_price = Decimal(
                        str(convert_currency(float(usd_price), "USD", currency_type))
                    )
                    requested_discounted_price = Decimal(
                        str(
                            convert_currency(
                                float(usd_discounted_price), "USD", currency_type
                            )
                        )
                    )

                    # Calculate amounts using Decimal operations
                    usd_gross_amount += usd_price * quantity
                    usd_total_amount += usd_discounted_price * quantity
                    requested_gross_amount += requested_price * quantity
                    requested_total_amount += requested_discounted_price * quantity

                    # Create participant
                    Participant.objects.create(
                        booking=booking,
                        participant_type=f"{pricing_tier.participant_type.name} ({pricing_tier.participant_type.min_age}-{pricing_tier.participant_type.max_age} years) ",
                        tier_id=pricing_tier.id,
                        option_name=pricing_tier.availability.option.name
                        if pricing_tier.availability.option
                        else "Default",
                        quantity=int(quantity),
                        cost_per_unit=requested_price,
                        discounted_cost_per_unit=requested_discounted_price,
                        original_cost_per_unit=usd_price,
                        original_discounted_cost_per_unit=usd_discounted_price,
                        currency_type=currency_type,
                    )

                # Update booking amounts
                booking.gross_amount = requested_gross_amount
                booking.total_amount = requested_total_amount
                booking.original_gross_amount = usd_gross_amount
                booking.original_total_amount = usd_total_amount
                booking.save()

                booking_serializer = GetBookingSerializer(booking)
                serialized_data = booking_serializer.data
                return serialized_data

        except ObjectDoesNotExist as e:
            raise ValueError(f"Invalid reference: {e}")
        except IntegrityError as e:
            raise ValueError(f"Database error: {e}")
        except Exception as e:
            raise ValueError(f"{str(e)}")

    @staticmethod
    def update_detail_booking(booking_id):
        booking = Booking.objects.get(id=booking_id)
        booking.status = "Confirmed"
        booking.save()
        booking_serializer = GetBookingSerializer(booking)
        serialized_data = booking_serializer.data
        return serialized_data

    @staticmethod
    def get_detail_booking(booking_id):
        tours = Booking.objects.get(id=booking_id)
        tour_serializer = GetBookingSerializer(tours)
        return tour_serializer.data

    @staticmethod
    def update_participants(data):
        is_guest = data.get("is_guest", False)
        user_id = data.get("user_id")
        participants_data = data.get("participants", [])

        if not participants_data:
            raise ValidationError("Participants data is required")

        if is_guest:
            # required_fields = ["email", "first_name", "last_name"]
            # missing_fields = [field for field in required_fields if not data.get(field)]
            # if missing_fields:
            #     raise ValidationError(
            #         f"Missing required fields for guest: {', '.join(missing_fields)}"
            #     )
            pass

        elif not user_id:
            raise ValidationError("User ID is required for authenticated bookings")

        participant_ids = [p["id"] for p in participants_data]
        if not participant_ids:
            raise ValidationError("No participant IDs provided")

        participants = Participant.objects.filter(
            id__in=participant_ids
        ).select_related("booking")
        if not participants.exists():
            raise ValidationError("No participants found with the given IDs")

        booking_ids = {p.booking_id for p in participants}
        if len(booking_ids) > 1:
            raise ValidationError("Participants must belong to the same booking")

        booking = participants[0].booking

        if is_guest:
            if booking.user_id:
                raise ValidationError("This booking belongs to an authenticated user")
        else:
            if booking.user_id != user_id:
                raise ValidationError("Booking doesn't belong to this user")
            if booking.is_guest:
                raise ValidationError("This is a guest booking")

        # if is_guest:
        #     if not verify_guest_id(data.get("guest_id")):
        #         raise ValueError("Invalid guest id")

            booking.email = data.get("email")
            booking.first_name = data.get("first_name")
            booking.last_name = data.get("last_name")
            booking.city = data.get("city")
            booking.country = data.get("country")
            booking.blood_group = data.get("blood_group")
            booking.date_of_birth = data.get("date_of_birth")
            booking.address = data.get("address")
            booking.phone = data.get("phone")
            booking.save()

        participant_map = {p.id: p for p in participants}
        updated_participants = []

        for participant_data in participants_data:
            participant = participant_map.get(participant_data["id"])
            if not participant:
                continue

            if "first_name" in participant_data:
                participant.first_name = participant_data["first_name"]
            if "last_name" in participant_data:
                participant.last_name = participant_data["last_name"]
            if "date_of_birth" in participant_data:
                try:
                    dob = datetime.strptime(
                        participant_data["date_of_birth"], "%Y-%m-%d"
                    ).date()
                    participant.date_of_birth = dob
                except ValueError:
                    raise ValidationError(
                        f"Invalid date format for participant {participant.id}. Use YYYY-MM-DD"
                    )

            updated_participants.append(participant)

        Participant.objects.bulk_update(
            updated_participants, ["first_name", "last_name", "date_of_birth"]
        )

        return {
            "message": "Participants updated successfully",
            "count": len(updated_participants),
        }
