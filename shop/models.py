from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.db.models import Prefetch
from django.core.validators import MaxValueValidator, MinValueValidator
from django.core.exceptions import ValidationError
from common.utils.convert_currency import convert_currency
from users.models import User


API_CATEGORY_CHOICES = [
    ("G", "GLT"),
]

AVAILIBILITY_TYPE_CHOICES = [
    ("fixed", "Fixed"),
    ("operating", "Operating"),
]

PRICE_TYPE_CHOICES = [
    ("person", "Per Person"),
    ("group", "Per Group"),
]

DAY_CHOICES = [
    ("Sunday", "Sunday"),
    ("Monday", "Monday"),
    ("Tuesday", "Tuesday"),
    ("Wednesday", "Wednesday"),
    ("Thursday", "Thursday"),
    ("Friday", "Friday"),
    ("Saturday", "Saturday"),
]

AVAILABILITY_TYPE_CHOICES = [
    ("fixed", "Fixed time slots"),
    ("operating", "Operating hours"),
]

PRICE_TYPE_CHOICES = [
    ("person", "Price per person"),
    ("group", "Price per group/vehicle"),
]


class Option(models.Model):
    DROP_OFF_SAME_PLACE = "same_place"
    DROP_OFF_DIFFERENT_PLACE = "different_place"
    DROP_OFF_NO_SERVICE = "no_service"
    DROP_OFF_CHOICES = [
        (DROP_OFF_SAME_PLACE, "At the same place you meet them"),
        (DROP_OFF_DIFFERENT_PLACE, "At a different place"),
        (
            DROP_OFF_NO_SERVICE,
            "No drop-off service, the customer stays at the site or destination",
        ),
    ]
    name = models.CharField(max_length=100)
    reference_code = models.CharField(max_length=100, blank=True, null=True)
    maximum_group_size = models.IntegerField(default=2)
    is_wheelchair_accessible = models.BooleanField(default=False)
    skip_the_line_option = models.CharField(max_length=100, blank=True, null=True)
    skip_the_line_enabled = models.BooleanField(default=False)
    valid_for = models.IntegerField(default=1)
    has_fixed_time = models.BooleanField(default=False)
    audio_guide = models.BooleanField(default=False)
    booklet = models.BooleanField(default=False)
    host_language = models.BooleanField(default=False)
    is_private = models.BooleanField(default=False)
    is_template = models.BooleanField(default=True)
    drop_off_type = models.CharField(
        max_length=20,
        choices=DROP_OFF_CHOICES,
        default=DROP_OFF_SAME_PLACE,
        help_text="Specify the drop-off type for this option.",
    )
    MEETING_POINT_SET = "set_meeting_point"
    MEETING_POINT_CHOOSE = "choose_meeting_point"
    MEETING_POINT_CHOICES = [
        (MEETING_POINT_SET, "They go to a set meeting point"),
        (
            MEETING_POINT_CHOOSE,
            "They can choose where you pick them up from certain areas or a list of places",
        ),
    ]
    meeting_point_type = models.CharField(
        max_length=20,
        choices=MEETING_POINT_CHOICES,
        default=MEETING_POINT_SET,
        help_text="Specify how the meeting point is determined.",
    )

    def __str__(self):
        return f"{self.name}"


class Availability(models.Model):
    option = models.ForeignKey(
        Option,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="availabilities",
    )
    availability_type = models.CharField(
        max_length=20, choices=AVAILABILITY_TYPE_CHOICES, default="fixed"
    )
    price_type = models.CharField(
        max_length=20, choices=PRICE_TYPE_CHOICES, default="person"
    )
    schedule_name = models.CharField(max_length=255)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)


class FixedTimeSlot(models.Model):
    availability = models.ForeignKey(
        Availability, on_delete=models.CASCADE, related_name="fixed_time_slots"
    )
    day = models.CharField(max_length=10, choices=DAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    capacity = models.PositiveIntegerField(default=0)


class OperatingHours(models.Model):
    availability = models.ForeignKey(
        Availability,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="operating_hours",
    )
    day = models.CharField(max_length=10, choices=DAY_CHOICES)
    opening_time = models.TimeField()
    closing_time = models.TimeField()
    capacity = models.PositiveIntegerField(default=0)


class BlockSlot(models.Model):
    availability_type = models.CharField(
        max_length=20, choices=AVAILABILITY_TYPE_CHOICES, default="fixed"
    )
    option = models.ForeignKey(Option, on_delete=models.CASCADE)
    product = models.ForeignKey("Product", on_delete=models.CASCADE)
    max_participants = models.IntegerField()
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        unique_together = [
            "availability_type",
            "option",
            "product",
            "date",
            "start_time",
            "end_time",
        ]


class AvailabilityException(models.Model):
    availability = models.ForeignKey(
        Availability,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="exceptions",
    )
    date = models.DateField()
    opening_time = models.TimeField()
    closing_time = models.TimeField()


class ParticipantType(models.Model):
    name = models.CharField(max_length=50)
    min_age = models.IntegerField(default=0)
    max_age = models.IntegerField(default=100)

    def __str__(self):
        return f"{self.name} ({self.min_age}-{self.max_age})"


class PricingTier(models.Model):
    participant_type = models.ForeignKey(
        ParticipantType, on_delete=models.CASCADE, related_name="pricing_tiers"
    )
    availability = models.ForeignKey(
        Availability,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="pricing_tiers",
    )
    min_participants = models.IntegerField(default=1)
    max_participants = models.IntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.participant_type.name}: {self.min_participants}-{self.max_participants} participants"


class DiscountOffer(models.Model):
    DAY_CHOICES = [
        ("MON", "Monday"),
        ("TUE", "Tuesday"),
        ("WED", "Wednesday"),
        ("THU", "Thursday"),
        ("FRI", "Friday"),
        ("SAT", "Saturday"),
        ("SUN", "Sunday"),
    ]

    title = models.CharField(max_length=255)
    availability = models.OneToOneField(
        Availability,
        on_delete=models.CASCADE,
        related_name="discount",
        null=True,  # Make it optional
        blank=True,
    )
    tiers = models.ManyToManyField(PricingTier)

    days = models.JSONField(default=list, blank=True, null=True)  # Changed to JSONField
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    min_participants = models.IntegerField(null=True, blank=True)
    max_participants = models.IntegerField(null=True, blank=True)

    percent = models.PositiveIntegerField(default=0)
    fixed_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    discount_type = models.CharField(
        max_length=10,
        choices=[("percent", "Percentage"), ("fixed", "Fixed Amount")],
        default="percent",
    )

    def clean(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError("End date must be after start date")

        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValidationError("End time must be after start time")

        if (self.start_time and not self.end_time) or (
            not self.start_time and self.end_time
        ):
            raise ValidationError(
                "Both start and end time must be provided or both omitted"
            )

        if self.days and not (self.start_time and self.end_time):
            raise ValidationError("Day-specific discounts require time window")

        if self.discount_type == "percent" and self.percent > 100:
            raise ValidationError("Percentage discount cannot exceed 100%")

        if self.discount_type == "fixed" and not self.fixed_amount:
            raise ValidationError("Fixed amount discount requires amount specification")

        # Validate days format
        if self.days:
            if not isinstance(self.days, list):
                raise ValidationError("Days must be a list of day codes")

            invalid_days = [
                d for d in self.days if d not in dict(self.DAY_CHOICES).keys()
            ]
            if invalid_days:
                raise ValidationError(f"Invalid day codes: {', '.join(invalid_days)}")

    def get_days_list(self):
        """Return selected days as a list of codes"""
        return self.days if self.days else []

    def set_days_list(self, day_codes):
        """Set days from a list of day codes"""
        valid_codes = [
            code for code in day_codes if code in dict(self.DAY_CHOICES).keys()
        ]
        self.days = valid_codes

    def is_active(self):
        now = timezone.now()
        current_date = now.date()
        current_time = now.time()
        current_day = current_date.strftime("%A").upper()[:3]

        if self.start_date and current_date < self.start_date:
            return False
        if self.end_date and current_date > self.end_date:
            return False

        if self.days and current_day not in self.get_days_list():
            return False

        if self.start_time and self.end_time:
            if not (self.start_time <= current_time <= self.end_time):
                return False

        return True

    def is_booking_date_active(self, booking_date=None):
        """Check if the discount is active for a given booking date/time.

        Args:
            booking_date: Optional datetime/date object to check. If None, uses current time.

        Returns:
            bool: True if discount is active for the given date/time, False otherwise
        """
        # Use current time if no booking_date provided
        now = timezone.now()
        check_datetime = booking_date if booking_date is not None else now

        # Handle both date and datetime objects
        if isinstance(check_datetime, datetime):
            check_date = check_datetime.date()
            check_time = check_datetime.time()
        else:  # It's already a date object
            check_date = check_datetime
            check_time = now.time()  # Use current time for time checks

        check_day = check_date.strftime("%A").upper()[
            :3
        ]  # Get 3-letter day code (MON, TUE, etc.)

        # Check date range
        if self.start_date and check_date < self.start_date:
            return False
        if self.end_date and check_date > self.end_date:
            return False

        # Check day restrictions if specified
        if self.days and check_day not in self.get_days_list():
            return False

        # Check time window if specified
        if self.start_time and self.end_time:
            if not (self.start_time <= check_time <= self.end_time):
                return False

        return True

    def matches_date_range(self, date):
        if self.start_date and date < self.start_date:
            return False
        if self.end_date and date > self.end_date:
            return False
        return True

    def matches_day_time(self, day, time):
        """Check if day/time matches discount constraints"""
        if self.days and day not in self.get_days_list():
            return False
        if self.start_time and self.end_time:
            return self.start_time <= time <= self.end_time
        return True

    def matches_participant_count(self, count):
        """Check if participant count matches discount constraints"""
        if self.min_participants and count < self.min_participants:
            return False
        if self.max_participants and count > self.max_participants:
            return False
        return True

    def matches_pricing_tier(self, pricing_tier):
        """Check if pricing tier is included in discount"""
        if self.tiers.exists():
            return self.tiers.filter(id=pricing_tier.id).exists()
        return True

    def calculate_discounted_price(self, original_price):
        """Calculate discounted price based on discount type"""
        if self.discount_type == "percent":
            return original_price * (100 - self.percent) / 100
        elif self.discount_type == "fixed":
            return max(original_price - self.fixed_amount, 0)
        return original_price

    def applies_to(self, **kwargs):
        """Flexible method to check if discount applies to given parameters"""
        # Check date constraints
        date = kwargs.get("date")
        if date and not self.matches_date_range(date):
            return False

        # Check day/time constraints
        day = kwargs.get("day")
        time = kwargs.get("time")
        if day and time and not self.matches_day_time(day, time):
            return False

        # Check participant count
        participants = kwargs.get("participants")
        if participants is not None and not self.matches_participant_count(
            participants
        ):
            return False

        # Check pricing tier
        pricing_tier = kwargs.get("pricing_tier")
        if pricing_tier and not self.matches_pricing_tier(pricing_tier):
            return False

        return True

    @classmethod
    def find_applicable_discounts(cls, **kwargs):
        # Base queryset - active discounts (by date/time if specified)
        queryset = cls.objects.all()

        # Filter by current time if not explicitly checking specific time
        if "date" not in kwargs and "day" not in kwargs and "time" not in kwargs:
            now = timezone.now()
            today = now.date()
            current_time = now.time()
            current_day = today.strftime("%A").upper()[:3]

            queryset = queryset.filter(
                models.Q(start_date__lte=today) | models.Q(start_date__isnull=True),
                models.Q(end_date__gte=today) | models.Q(end_date__isnull=True),
            )

            # Filter for days (using JSON field contains)
            queryset = queryset.filter(
                models.Q(days__contains=[current_day])
                | models.Q(days__isnull=True)
                | models.Q(days__len=0)
            )

            # Filter for time window
            queryset = queryset.exclude(
                models.Q(start_time__isnull=False, end_time__isnull=False)
                & ~models.Q(start_time__lte=current_time, end_time__gte=current_time)
            )

        # Apply additional filters from kwargs
        if "availability" in kwargs:
            queryset = queryset.filter(availability=kwargs["availability"])

        if "date" in kwargs:
            date = kwargs["date"]
            queryset = queryset.filter(
                models.Q(start_date__lte=date) | models.Q(start_date__isnull=True),
                models.Q(end_date__gte=date) | models.Q(end_date__isnull=True),
            )

        # Get all potential matches and then filter in Python for complex combinations
        potential_discounts = queryset.prefetch_related("tiers")
        return [d for d in potential_discounts if d.applies_to(**kwargs)]


class Tags(models.Model):
    name = models.CharField(max_length=255)
    image = models.ImageField(upload_to="images/tags", null=True, blank=True)

    def __str__(self):
        return f"{self.name}"


class Product(models.Model):
    languageType = models.CharField(max_length=100, null=True, blank=True)
    category = models.CharField(max_length=100, null=True, blank=True)
    whoWillGuide = models.CharField(max_length=100, null=True, blank=True)
    title = models.CharField(max_length=255)
    metaTitle = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    shortDescription = models.TextField(null=True, blank=True)
    metaDescription = models.TextField(null=True, blank=True)
    reference_code = models.CharField(max_length=100, blank=True, null=True)
    isFoodIncluded = models.BooleanField(default=False)
    isTransportIncluded = models.BooleanField(default=False)

    contactInformation = models.TextField(null=True, blank=True)
    bookingInformation = models.TextField(null=True, blank=True)
    termsAndConditions = models.TextField(null=True, blank=True)
    cancellationPolicy = models.TextField(null=True, blank=True)
    duration = models.CharField(max_length=255, null=True, blank=True)
    basePrice = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    basePriceFor = models.CharField(max_length=255, null=True, blank=True)
    departure_from = models.CharField(max_length=255, null=True, blank=True)

    option = models.OneToOneField(
        Option,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="product",
    )
    tags = models.ManyToManyField(Tags)
    status = models.BooleanField(default=False)
    createdAt = models.DateTimeField(auto_now_add=True)
    updatedAt = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.metaTitle

    def get_related_products(self):
        same_category = (
            Product.objects.filter(category=self.category, status=True)
            .exclude(id=self.id)
            .distinct()[:4]
        )

        same_location = (
            Product.objects.filter(
                location__address__in=self.location.values_list("address", flat=True)
            )
            .exclude(id=self.id)
            .distinct()[:4]
        )

        related_products = (same_category | same_location).distinct()[:4]
        return related_products

    @staticmethod 
    def check_availability(product_id, requested_date, currency="USD"):
        requested_date = timezone.make_aware(
            datetime.strptime(requested_date, "%Y-%m-%d")
        ).date()

        product = (
            Product.objects.filter(id=product_id, status=True)
            .select_related("option")
            .prefetch_related(
                Prefetch(
                    "option__availabilities",
                    queryset=Availability.objects.prefetch_related(
                        Prefetch(
                            "fixed_time_slots",
                            queryset=FixedTimeSlot.objects.filter(
                                day=requested_date.strftime("%A")
                            ),
                        ),
                        Prefetch(
                            "operating_hours",
                            queryset=OperatingHours.objects.filter(
                                day=requested_date.strftime("%A")
                            ),
                        ),
                        Prefetch(
                            "pricing_tiers",
                            queryset=PricingTier.objects.all().select_related(
                                "participant_type"
                            ),
                        ),
                        Prefetch(
                            "discount",
                            queryset=DiscountOffer.objects.prefetch_related("tiers"),
                        ),
                    ),
                )
            )
            .first()
        )

        if not product:
            return {"success": False, "status": False, "error": "Product not found."}

        option = product.option
        if not option:
            return {
                "success": False,
                "status": False,
                "error": "No option associated with this product.",
            }

        if option.is_template:
            return {
                "success": False,
                "status": False,
                "error": "This option is a template and cannot be used for availability checks.",
            }

        # FIX 1: Proper block slot calculation with availability type
        block_slots = BlockSlot.objects.filter(
            option=option,
            date=requested_date,
        )

        # Create a dictionary for block slots with composite key
        block_slot_dict = {}
        for block_slot in block_slots:
            key = (
                block_slot.availability_type,
                block_slot.start_time,
                block_slot.end_time,
            )
            block_slot_dict[key] = block_slot.max_participants

        bookings = Booking.objects.filter(
            product_id=product.id,
            departure_date_time__date=requested_date,
            status__in=["Confirmed", "Reserved"],
        ).prefetch_related("participants")

        booking_dict = defaultdict(lambda: defaultdict(int))
        for booking in bookings:
            key = (
                booking.start_time,
                booking.end_time,
            )
            for participant in booking.participants.all():
                booking_dict[key][participant.participant_type] += participant.quantity

        response_data = []

        def get_discount_info(tier, discount_obj, slot_time):
            base_price = Decimal(str(tier.price))
            converted_price = convert_currency(base_price, "USD", currency)

            default_response = {
                "discounted_price": float(converted_price),
                "price": float(converted_price),
                "original_price": float(base_price),
                "discount_percent": 0,
                "has_discount": False,
                "currency": currency,
            }
            if not discount_obj:
                return default_response

            try:
                if not discount_obj.is_booking_date_active(requested_date):
                    return default_response

                if discount_obj.tiers.exists() and tier not in discount_obj.tiers.all():
                    return default_response

                if isinstance(slot_time, dict):
                    slot_start = datetime.strptime(
                        slot_time["start_time"], "%H:%M:%S"
                    ).time()
                    slot_end = datetime.strptime(
                        slot_time["end_time"], "%H:%M:%S"
                    ).time()
                elif hasattr(slot_time, "opening_time"):
                    slot_start = slot_time.opening_time
                    slot_end = slot_time.closing_time
                else:
                    slot_start = slot_time.start_time
                    slot_end = slot_time.end_time

                if discount_obj.start_time and discount_obj.end_time:
                    if not (
                        discount_obj.start_time <= slot_start <= discount_obj.end_time
                        and discount_obj.start_time <= slot_end <= discount_obj.end_time
                    ):
                        return default_response

                if discount_obj.discount_type == "percent":
                    discounted_price = (
                        base_price
                        * (Decimal("100") - Decimal(str(discount_obj.percent)))
                        / Decimal("100")
                    )
                elif discount_obj.discount_type == "fixed":
                    discounted_price = max(
                        base_price - Decimal(str(discount_obj.fixed_amount)),
                        Decimal("0"),
                    )
                else:
                    discounted_price = base_price

                original_price_converted = convert_currency(base_price, "USD", currency)
                discounted_price_converted = convert_currency(
                    discounted_price, "USD", currency
                )

                discount_percent = 0
                if discount_obj.discount_type == "percent":
                    discount_percent = discount_obj.percent
                elif discount_obj.discount_type == "fixed":
                    discount_percent = (
                        Decimal(str(discount_obj.fixed_amount)) / base_price
                    ) * Decimal("100")

                return {
                    "discounted_price": float(discounted_price_converted),
                    "price": float(original_price_converted),
                    "original_price": float(base_price),
                    "discount_percent": float(discount_percent),
                    "has_discount": True,
                    "currency": currency,
                }
            except Exception:
                return default_response

        for availability in option.availabilities.all():
            if availability.start_date > requested_date or (
                availability.end_date and availability.end_date < requested_date
            ):
                continue

            availability_data = {
                "availability_id": availability.id,
                "availability_type": availability.availability_type,
                "price_type": availability.price_type,
                "schedule_name": availability.schedule_name,
                "start_date": availability.start_date,
                "end_date": availability.end_date,
                "time_slots": [],
            }

            if availability.availability_type == "fixed":
                for slot in availability.fixed_time_slots.all():
                    # FIX 1: Use proper key with availability type
                    block_slot_key = (
                        availability.availability_type,
                        slot.start_time,
                        slot.end_time,
                    )

                    # Get block slot capacity if exists, otherwise use sum of tier capacities
                    block_slot_capacity = block_slot_dict.get(block_slot_key)

                    booking_key = (slot.start_time, slot.end_time)
                    total_booked = sum(booking_dict[booking_key].values())

                    # Calculate total capacity considering block slots
                    if block_slot_capacity is not None:
                        total_capacity = block_slot_capacity
                    else:
                        total_capacity = sum(
                            tier.max_participants
                            for tier in availability.pricing_tiers.all()
                        )

                    available_capacity = total_capacity - total_booked

                    if available_capacity > 0:
                        slot_prices = []
                        for tier in availability.pricing_tiers.all():
                            tier_booked = booking_dict[booking_key].get(
                                tier.participant_type.name, 0
                            )

                            # FIX 2: Calculate tier available capacity considering block slots
                            if block_slot_capacity is not None:
                                # When block slot exists, calculate available capacity based on total capacity distribution
                                tier_ratio = tier.max_participants / sum(
                                    t.max_participants
                                    for t in availability.pricing_tiers.all()
                                )
                                tier_capacity = max(1, int(total_capacity * tier_ratio))
                            else:
                                tier_capacity = tier.max_participants

                            tier_available_capacity = tier_capacity - tier_booked

                            if tier_available_capacity > 0:
                                discount_info = get_discount_info(
                                    tier, getattr(availability, "discount", None), slot
                                )
                                slot_prices.append(
                                    {
                                        "price_id": tier.id,
                                        "name": tier.participant_type.name,
                                        "option": option.name,
                                        "price": float(tier.price),
                                        **discount_info,
                                        "capacity": tier_capacity,  # Use adjusted capacity
                                        "available_capacity": tier_available_capacity,
                                    }
                                )

                        availability_data["time_slots"].append(
                            {
                                "start_time": slot.start_time.strftime("%H:%M:%S"),
                                "end_time": slot.end_time.strftime("%H:%M:%S"),
                                "total_capacity": total_capacity,
                                "total_booked": total_booked,
                                "available_capacity": available_capacity,
                                "prices": slot_prices,
                            }
                        )

            elif availability.availability_type == "operating":
                for hours in availability.operating_hours.all():
                    # FIX 1: Use proper key with availability type
                    block_slot_key = (
                        availability.availability_type,
                        hours.opening_time,
                        hours.closing_time,
                    )

                    # Get block slot capacity if exists, otherwise use sum of tier capacities
                    block_slot_capacity = block_slot_dict.get(block_slot_key)

                    booking_key = (hours.opening_time, hours.closing_time)
                    total_booked = sum(booking_dict[booking_key].values())

                    # Calculate total capacity considering block slots
                    if block_slot_capacity is not None:
                        total_capacity = block_slot_capacity
                    else:
                        total_capacity = sum(
                            tier.max_participants
                            for tier in availability.pricing_tiers.all()
                        )

                    available_capacity = total_capacity - total_booked

                    if available_capacity > 0:
                        slot_prices = []
                        for tier in availability.pricing_tiers.all():
                            tier_booked = booking_dict[booking_key].get(
                                tier.participant_type.name, 0
                            )

                            # FIX 2: Calculate tier available capacity considering block slots
                            if block_slot_capacity is not None:
                                # When block slot exists, calculate available capacity based on total capacity distribution
                                tier_ratio = tier.max_participants / sum(
                                    t.max_participants
                                    for t in availability.pricing_tiers.all()
                                )
                                tier_capacity = max(1, int(total_capacity * tier_ratio))
                            else:
                                tier_capacity = tier.max_participants

                            tier_available_capacity = tier_capacity - tier_booked

                            if tier_available_capacity > 0:
                                discount_info = get_discount_info(
                                    tier, getattr(availability, "discount", None), hours
                                )
                                slot_prices.append(
                                    {
                                        "price_id": tier.id,
                                        "name": tier.participant_type.name,
                                        "option": option.name,
                                        "price": float(tier.price),
                                        **discount_info,
                                        "capacity": tier_capacity,  # Use adjusted capacity
                                        "available_capacity": tier_available_capacity,
                                    }
                                )

                        availability_data["time_slots"].append(
                            {
                                "start_time": hours.opening_time.strftime("%H:%M:%S"),
                                "end_time": hours.closing_time.strftime("%H:%M:%S"),
                                "total_capacity": total_capacity,
                                "total_booked": total_booked,
                                "available_capacity": available_capacity,
                                "prices": slot_prices,
                            }
                        )

            if availability_data["time_slots"]:
                response_data.append(availability_data)

        return response_data


# >>>>>>>>>>>>>> Product details releted model <<<<<<<<<<<<<<<<<<<<<<
class MeetingPoint(models.Model):
    address = models.CharField(max_length=255, blank=True, null=True)
    landmark = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    option = models.OneToOneField(Option, on_delete=models.CASCADE, related_name="meet")


class DropOff(models.Model):
    address = models.CharField(max_length=255, blank=True, null=True)
    landmark = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    option = models.OneToOneField(Option, on_delete=models.CASCADE, related_name="drop")


class Itinerary(models.Model):
    product = models.ForeignKey(
        "Product", on_delete=models.CASCADE, related_name="itineraries"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    order = models.PositiveIntegerField(default=0)
    is_main_stop = models.BooleanField(default=False)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Itineraries"
        ordering = ["order"]

    def __str__(self):
        return self.title


class HostLanguage(models.Model):
    keyword = models.CharField(max_length=255)
    option = models.ForeignKey(
        Option, on_delete=models.CASCADE, related_name="host_languages"
    )

    def __str__(self):
        return self.keyword


class AudioGuideLanguage(models.Model):
    keyword = models.CharField(max_length=255)
    option = models.ForeignKey(
        Option, on_delete=models.CASCADE, related_name="audio_guides_languages"
    )

    def __str__(self):
        return self.keyword


class BookletLanguage(models.Model):
    keyword = models.CharField(max_length=255)
    option = models.ForeignKey(
        Option, on_delete=models.CASCADE, related_name="booklet_languages"
    )

    def __str__(self):
        return self.keyword


class Summarize(models.Model):
    summaryText = models.TextField()
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="summarize"
    )

    def __str__(self):
        return self.summaryText


class Location(models.Model):
    address = models.TextField()
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="location"
    )

    def __str__(self):
        return self.address


class Keyword(models.Model):
    keyword = models.CharField(max_length=255)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="productKeywords"
    )

    def __str__(self):
        return self.keyword


class Image(models.Model):
    image = models.ImageField(upload_to="images/tours")
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="images"
    )


class InclusionService(models.Model):
    name = models.CharField(max_length=255)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="inclusions"
    )

    def __str__(self):
        return self.name


class ExclusionService(models.Model):
    name = models.CharField(max_length=255)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="exclusions"
    )

    def __str__(self):
        return self.name


class EmergencyContact(models.Model):
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=255)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="emergencyContacts"
    )

    def __str__(self):
        return self.name


class OverviewCard1(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="overviewcards"
    )
    icon = models.TextField()
    title = models.CharField(max_length=255)
    subtitle = models.TextField()

    def __str__(self):
        return self.title


class NotSuitable(models.Model):
    condition = models.CharField(max_length=255)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="notSuitable"
    )

    def __str__(self):
        return self.condition


class NotAllowed(models.Model):
    restriction = models.CharField(max_length=255)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="notAllowed"
    )

    def __str__(self):
        return self.restriction


class MustCarryItem(models.Model):
    item = models.CharField(max_length=255)
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="mustCarryItems"
    )

    def __str__(self):
        return self.item


# >>>>>>>>>>>>>> User Actions releted model <<<<<<<<<<<<<<<<<<<<<<
class Wishlist(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="wishlist")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.email}'s Wishlist"


class WishlistItem(models.Model):
    wishlist = models.ForeignKey(
        Wishlist, on_delete=models.CASCADE, related_name="wishitems"
    )
    api_category = models.CharField(max_length=20, choices=API_CATEGORY_CHOICES)
    product_id = models.CharField(max_length=255)
    product_title = models.CharField(max_length=255, blank=True, null=True)
    product_image = models.CharField(max_length=255, blank=True, null=True)
    product_duration = models.CharField(max_length=255, blank=True, null=True)
    product_location = models.CharField(max_length=255, blank=True, null=True)
    product_price = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product_title} - {self.wishlist.user}"


class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reviews")
    api_category = models.CharField(
        max_length=20, choices=API_CATEGORY_CHOICES, default="G"
    )
    product_id = models.CharField(max_length=255)
    product_title = models.CharField(max_length=255, blank=True, null=True)
    product_image = models.CharField(max_length=255, blank=True, null=True)
    product_duration = models.CharField(max_length=255, blank=True, null=True)
    product_location = models.CharField(max_length=255, blank=True, null=True)
    product_price = models.CharField(max_length=255, blank=True, null=True)
    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.product_title} - {self.user}"


class Booking(models.Model):
    BOOKING_STATUS_CHOICES = [
        ("Reserved", "Reserved"),
        ("Expired", "Expired"),
        ("Confirmed", "Confirmed"),
        ("Cancelled", "Cancelled"),
        ("Completed", "Completed"),
        ("Refunded", "Refunded"),
    ]

    booking_reference = models.CharField(
        max_length=20,  blank=True, null=True
    )

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, blank=True, null=True, related_name="bookings"
    )
    product_id = models.CharField(max_length=100, blank=True, null=True)
    availability_id = models.CharField(max_length=100, blank=True, null=True)
    product_title = models.CharField(max_length=255, blank=True, null=True)
    start_time = models.TimeField(blank=True, null=True)
    end_time = models.TimeField(blank=True, null=True)
    subtitle = models.CharField(max_length=255, blank=True, null=True)
    duration = models.CharField(max_length=255, blank=True, null=True)
    departure_from = models.CharField(max_length=255, blank=True, null=True)
    departure_date_time = models.DateTimeField(blank=True, null=True)
    product_thumbnail = models.CharField(max_length=255)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    gross_amount = models.DecimalField(max_digits=10, decimal_places=2)
    original_total_amount = models.DecimalField(
        max_digits=10, decimal_places=3, default=0
    )
    original_gross_amount = models.DecimalField(
        max_digits=10, decimal_places=3, default=0
    )
    currency_type = models.CharField(max_length=5, default="USD")
    qr_code = models.ImageField(upload_to="images/qr_code/", null=True, blank=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    api_category = models.CharField(max_length=20, choices=API_CATEGORY_CHOICES)
    availability_type = models.CharField(max_length=255, blank=True, null=True)
    payment_gateway = models.CharField(max_length=255, blank=True, null=True)
    paypal_payment_id = models.CharField(max_length=255, blank=True, null=True)
    stripe_payment_intent_id = models.CharField(max_length=255, blank=True, null=True)
    stripe_refund_id = models.TextField(blank=True, null=True)
    paypal_refund_id = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=20, choices=BOOKING_STATUS_CHOICES, default="Reserved"
    )

    is_valid = models.BooleanField(default=False)
    ticket_checker = models.CharField(max_length=255, blank=True, null=True)

    #   guest
    email = models.EmailField(null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    phone = models.CharField(max_length=15, null=True, blank=True)
    address = models.CharField(max_length=255, null=True, blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    country = models.CharField(max_length=50, null=True, blank=True)
    blood_group = models.CharField(max_length=6, null=True, blank=True)
    first_name = models.CharField(max_length=255, null=True, blank=True)
    last_name = models.CharField(max_length=255, null=True, blank=True)
    is_guest = models.BooleanField(default=False)
    guest_id = models.CharField(max_length=255, null=True, blank=True)

    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        user_email = getattr(self.user, "email", "N/A")
        return f"{user_email} - {self.product_title}"

    @property
    def is_expired(self):
        if self.status != "Reserved":
            return False
        return timezone.now() > self.created_at + timedelta(hours=1)

    def check_and_update_expired(self):
        if self.is_expired and self.status == "Reserved":
            self.status = "Expired"
            self.save()
            return True
        return False


    def save(self, *args, **kwargs):
        if not self.booking_reference:
            self.booking_reference = self.generate_booking_reference()
        super().save(*args, **kwargs)

    def generate_booking_reference(self):
        prefix = "TRG-"
        last_booking = Booking.objects.order_by("-id").first()
        if last_booking and last_booking.booking_reference:
            try:
                last_number = int(last_booking.booking_reference.split("-")[1])
            except (IndexError, ValueError):
                last_number = 200
        else:
            last_number = 200
        new_number = last_number + 1
        return f"{prefix}{new_number:06d}"

class Participant(models.Model):
    booking = models.ForeignKey(
        Booking, on_delete=models.CASCADE, related_name="participants"
    )
    participant_type = models.CharField(max_length=100)
    quantity = models.PositiveIntegerField()
    cost_per_unit = models.DecimalField(max_digits=10, decimal_places=3)
    discounted_cost_per_unit = models.DecimalField(
        max_digits=10, decimal_places=3, default=0
    )
    tier_id = models.CharField(max_length=100, blank=True, null=True)
    first_name = models.CharField(max_length=255, blank=True, null=True)
    last_name = models.CharField(max_length=255, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    original_cost_per_unit = models.DecimalField(
        max_digits=10, decimal_places=3, default=0
    )
    original_discounted_cost_per_unit = models.DecimalField(
        max_digits=10, decimal_places=3, default=0
    )
    ticket = models.TextField(blank=True, null=True)
    ticket_info = models.TextField(blank=True, null=True)
    option_name = models.CharField(max_length=255, blank=True, null=True)
    currency_type = models.CharField(max_length=5, default="USD")

    def total_cost(self):
        return self.quantity * self.cost_per_unit
