import json
from rest_framework import serializers
from django.db.models import Sum
from django.db.models import Avg

from common.serializers.user import SimpleUserListSerializer, UserListSerializer
from common.utils.option import copy_option
from common.utils.convert_currency import convert_currency
from shop.apis.utils.glt import formate_all_products_glt

from .models import (
    AudioGuideLanguage,
    Availability,
    AvailabilityException,
    BlockSlot,
    Booking,
    BookletLanguage,
    DiscountOffer,
    DropOff,
    FixedTimeSlot,
    HostLanguage,
    Itinerary,
    MeetingPoint,
    OperatingHours,
    Option,
    OverviewCard1,
    ParticipantType,
    PricingTier,
    Participant,
    Review,
    Tags,
    Wishlist,
    WishlistItem,
    Product,
    Summarize,
    Location,
    Keyword,
    Image,
    InclusionService,
    ExclusionService,
    EmergencyContact,
    NotSuitable,
    NotAllowed,
    MustCarryItem,
)


class CurrencyField(serializers.Field):
    def __init__(self, source_currency="USD", **kwargs):
        self.source_currency = source_currency
        super().__init__(**kwargs)

    def to_representation(self, value):
        request = self.context.get("request")
        if not request or not value:
            return value

        target_currency = request.GET.get("currency_type", "USD").upper()
        if target_currency == self.source_currency:
            return value

        try:
            return convert_currency(value, self.source_currency, target_currency)
        except Exception as e:
            print(f"Currency conversion error: {e}")
            return value


class ParticipantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Participant
        fields = "__all__"


class GetBookingSerializer(serializers.ModelSerializer):
    participants = ParticipantSerializer(many=True)
    user = UserListSerializer()
    total_persons = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = "__all__"

    def get_total_persons(self, obj):
        return obj.participants.aggregate(total=Sum("quantity"))["total"] or 0


class BookingListSerializer(serializers.ModelSerializer):
    total_persons = serializers.SerializerMethodField()
    user = UserListSerializer()
    participants = ParticipantSerializer(many=True, read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "user",
            "product_title",
            "product_id",
            "departure_date_time",
            "booking_reference",
            "email",
            "duration",
            "departure_from",
            "product_thumbnail",
            "total_amount",
            "location",
            "gross_amount",
            "total_persons",
            "currency_type",
            "original_total_amount",
            "availability_id",
            "original_gross_amount",
            "participants",
            "api_category",
            "status",
            "created_at",
            "updated_at",
            "is_guest",
        ]

    def get_total_persons(self, obj):
        return obj.participants.aggregate(total=Sum("quantity"))["total"] or 0


class BookingDetailSerializer(serializers.ModelSerializer):
    participants = ParticipantSerializer(many=True, read_only=True)
    user = UserListSerializer()

    class Meta:
        model = Booking
        fields = [
            "id",
            "user",
            "product_id",
            "product_title",
            "subtitle",
            "duration",
            "booking_reference",
            "departure_from",
            "departure_date_time",
            "product_thumbnail",
            "total_amount",
            "location",
            "currency_type",
            "qr_code",
            "availability_id",
            "api_category",
            "status",
            "is_valid",
            "ticket_checker",
            "updated_at",
            "created_at",
            "participants",
            "email",
            "date_of_birth",
            "phone",
            "address",
            "city",
            "country",
            "blood_group",
            "first_name",
            "last_name",
            "is_guest",
        ]


class BookingCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = [
            "user",
            "product_id",
            "product_title",
            "subtitle",
            "duration",
            "departure_from",
            "departure_date_time",
            "product_thumbnail",
            "total_amount",
            "location",
            "api_category",
            "status",
            "ticket_checker",
            "is_valid",
        ]


class WishlistItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = WishlistItem
        fields = "__all__"


class WishlistSerializer(serializers.ModelSerializer):
    wishitems = WishlistItemSerializer(many=True)

    class Meta:
        model = Wishlist
        fields = "__all__"


class ReviewSerializer(serializers.ModelSerializer):
    # user = UserListSerializer()
    user = SimpleUserListSerializer()

    class Meta:
        model = Review
        fields = "__all__"
        read_only_fields = [
            "id",
            "user",
            "product_id",
            "product_title",
            "product_image",
            "product_duration",
            "product_location",
            "product_price",
        ]


class ReviewCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = "__all__"
        read_only_fields = [
            "id",
            "user",
        ]


# ----------------------------------------------------------------------------------------------------------------------------------------------------


class SummarizeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Summarize
        fields = ["id", "summaryText"]


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ["id", "address"]


class KeywordSerializer(serializers.ModelSerializer):
    class Meta:
        model = Keyword
        fields = ["id", "keyword"]


class OverviewCard1Serializer(serializers.ModelSerializer):
    class Meta:
        model = OverviewCard1
        fields = [
            "icon",
            "title",
            "subtitle",
        ]


class ImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Image
        fields = ["id", "image"]
        read_only_fields = ["id"]


class InclusionServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = InclusionService
        fields = ["id", "name"]


class ExclusionServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExclusionService
        fields = ["id", "name"]


class EmergencyContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmergencyContact
        fields = ["id", "name", "phone"]


class NotSuitableSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotSuitable
        fields = ["id", "condition"]


class ItinerarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Itinerary
        fields = [
            "id",
            "title",
            "description",
            "order",
            "is_main_stop",
            "latitude",
            "longitude",
        ]


class NotAllowedSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotAllowed
        fields = ["id", "restriction"]


class MustCarryItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MustCarryItem
        fields = ["id", "item"]


class MeetingPointSerializer(serializers.ModelSerializer):
    class Meta:
        model = MeetingPoint
        fields = ["address", "landmark", "description", "latitude", "longitude"]


class DropOffSerializer(serializers.ModelSerializer):
    class Meta:
        model = DropOff
        fields = ["address", "landmark", "description", "latitude", "longitude"]


class HostLanguageSerializer(serializers.ModelSerializer):
    class Meta:
        model = HostLanguage
        fields = ["keyword"]


class AudioGuideLanguageSerializer(serializers.ModelSerializer):
    class Meta:
        model = AudioGuideLanguage
        fields = ["keyword"]


class BookletLanguageSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookletLanguage
        fields = ["keyword"]


class AvailabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Availability
        fields = [
            "availability_type",
            "price_type",
            "schedule_name",
            "start_date",
            "end_date",
        ]


class OperatingHoursSerializer(serializers.ModelSerializer):
    class Meta:
        model = OperatingHours
        fields = ["day", "opening_time", "closing_time", "capacity"]


class FixedTimeSlotSerializer(serializers.ModelSerializer):
    class Meta:
        model = FixedTimeSlot
        fields = ["day", "start_time", "end_time", "capacity"]


class BlockSlotSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlockSlot
        fields = "__all__"


class AvailabilityExceptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AvailabilityException
        fields = ["date", "opening_time", "closing_time"]


class AvailabilityListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Availability
        fields = [
            "availability_type",
            "price_type",
            "schedule_name",
            "start_date",
            "end_date",
        ]


class ParticipantTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParticipantType
        fields = ["name", "min_age", "max_age"]


class PricingSerializer(serializers.ModelSerializer):
    participant_type = ParticipantTypeSerializer(required=False)

    class Meta:
        model = PricingTier
        fields = [
            "id",
            "participant_type",
            "min_participants",
            "max_participants",
            "price",
        ]


class DiscountOfferSerializer(serializers.ModelSerializer):
    tiers = PricingSerializer(many=True)

    class Meta:
        model = DiscountOffer
        fields = [
            "id",
            "title",
            "tiers",
            "days",
            "start_time",
            "end_time",
            "start_date",
            "end_date",
            "min_participants",
            "max_participants",
            "percent",
            "fixed_amount",
            "discount_type",
        ]


class AvailabilityCreateUpdateSerializer(serializers.ModelSerializer):
    operating_hours = OperatingHoursSerializer(many=True, required=False)
    fixed_time_slots = FixedTimeSlotSerializer(many=True, required=False)
    exceptions = AvailabilityExceptionSerializer(many=True, required=False)
    pricing_tiers = PricingSerializer(many=True, required=False)
    discount = DiscountOfferSerializer(required=False)

    class Meta:
        model = Availability
        fields = [
            "id",  # Include ID for updates
            "availability_type",
            "price_type",
            "schedule_name",
            "start_date",
            "end_date",
            "fixed_time_slots",
            "operating_hours",
            "exceptions",
            "pricing_tiers",
            "discount",
        ]


class OptionDetailSerializer(serializers.ModelSerializer):
    meet = MeetingPointSerializer(required=False)
    drop = MeetingPointSerializer(required=False)
    host_languages = HostLanguageSerializer(many=True, required=False)
    audio_guides_languages = AudioGuideLanguageSerializer(many=True, required=False)
    booklet_languages = BookletLanguageSerializer(many=True, required=False)
    availabilities = AvailabilityCreateUpdateSerializer(many=True, required=False)

    class Meta:
        model = Option
        fields = "__all__"


class OptionListSerializer(serializers.ModelSerializer):
    availabilities = AvailabilityCreateUpdateSerializer(many=True)

    class Meta:
        model = Option
        fields = "__all__"


class OptionCreateUpdateSerializer(serializers.ModelSerializer):
    meet = MeetingPointSerializer(required=False)
    drop = DropOffSerializer(required=False)
    host_languages = HostLanguageSerializer(many=True, required=False)
    audio_guides_languages = AudioGuideLanguageSerializer(many=True, required=False)
    booklet_languages = BookletLanguageSerializer(many=True, required=False)
    availabilities = AvailabilityCreateUpdateSerializer(
        many=True, required=False
    )  # Includes pricing_tiers

    class Meta:
        model = Option
        fields = "__all__"

    def create(self, validated_data):
        request = self.context.get("request")
        data = request.data

        meet_data = self._parse_json_field(data, "meet")
        drop_data = self._parse_json_field(data, "drop")
        host_languages_data = self._parse_json_field(data, "host_languages")
        audio_guides_languages_data = self._parse_json_field(
            data, "audio_guides_languages"
        )
        booklet_languages_data = self._parse_json_field(data, "booklet_languages")
        availabilities_data = self._parse_json_field(data, "availabilities")

        validated_data.pop("meet", None)
        validated_data.pop("drop", None)
        validated_data.pop("host_languages", None)
        validated_data.pop("audio_guides_languages", None)
        validated_data.pop("booklet_languages", None)
        validated_data.pop("availabilities", None)

        option = Option.objects.create(**validated_data)

        if meet_data:
            MeetingPoint.objects.create(option=option, **meet_data)

        if drop_data:
            DropOff.objects.create(option=option, **drop_data)

        if host_languages_data:
            for item in host_languages_data:
                HostLanguage.objects.create(option=option, **item)

        if audio_guides_languages_data:
            for item in audio_guides_languages_data:
                AudioGuideLanguage.objects.create(option=option, **item)

        if booklet_languages_data:
            for item in booklet_languages_data:
                BookletLanguage.objects.create(option=option, **item)

        if availabilities_data:
            self._create_or_update_availabilities(option, availabilities_data)

        option.save()
        return option

    def update(self, instance, validated_data):
        request = self.context.get("request")
        data = request.data

        # Parse nested fields
        meet_data = self._parse_json_field(data, "meet")
        drop_data = self._parse_json_field(data, "drop")
        host_languages_data = self._parse_json_field(data, "host_languages")
        audio_guides_languages_data = self._parse_json_field(
            data, "audio_guides_languages"
        )
        booklet_languages_data = self._parse_json_field(data, "booklet_languages")
        availabilities_data = self._parse_json_field(data, "availabilities")

        # Remove nested fields from validated_data to avoid conflicts
        validated_data.pop("meet", None)
        validated_data.pop("drop", None)
        validated_data.pop("host_languages", None)
        validated_data.pop("audio_guides_languages", None)
        validated_data.pop("booklet_languages", None)
        validated_data.pop("availabilities", None)

        # Update the instance with the remaining validated_data
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Handle meet_data
        if meet_data:
            if (
                hasattr(instance, "meet") and instance.meet
            ):  # Check if the instance already has a related MeetingPoint
                # Update the existing MeetingPoint
                for attr, value in meet_data.items():
                    setattr(instance.meet, attr, value)
                instance.meet.save()
            else:
                # Create a new MeetingPoint and assign it to the instance
                meet_instance = MeetingPoint.objects.create(
                    option=instance, **meet_data
                )  # Set option=instance
                instance.meet = meet_instance
                instance.save()

        # Handle drop_data
        if drop_data:
            if (
                hasattr(instance, "drop") and instance.drop
            ):  # Check if the instance already has a related DropOff
                # Update the existing DropOff
                for attr, value in drop_data.items():
                    setattr(instance.drop, attr, value)
                instance.drop.save()
            else:
                # Create a new DropOff and assign it to the instance
                drop_instance = DropOff.objects.create(
                    option=instance, **drop_data
                )  # Set option=instance
                instance.drop = drop_instance
                instance.save()

        # Handle host_languages_data
        if host_languages_data:
            instance.host_languages.all().delete()
            for item in host_languages_data:
                HostLanguage.objects.create(option=instance, **item)

        # Handle audio_guides_languages_data
        if audio_guides_languages_data:
            instance.audio_guides_languages.all().delete()
            for item in audio_guides_languages_data:
                AudioGuideLanguage.objects.create(option=instance, **item)

        # Handle booklet_languages_data
        if booklet_languages_data:
            instance.booklet_languages.all().delete()
            for item in booklet_languages_data:
                BookletLanguage.objects.create(option=instance, **item)

        # Handle availabilities_data
        if availabilities_data:
            self._create_or_update_availabilities(instance, availabilities_data)

        return instance

    def _create_or_update_availabilities(self, option, availabilities_data):
        # Delete existing availabilities if needed
        option.availabilities.all().delete()

        for availability_data in availabilities_data:
            operating_hours_data = availability_data.pop("operating_hours", [])
            availability_data.pop("discount", [])
            fixed_time_slots_data = availability_data.pop("fixed_time_slots", [])
            exceptions_data = availability_data.pop("exceptions", [])
            pricing_tiers_data = availability_data.pop(
                "pricing_tiers", []
            )  # Added pricing_tiers

            availability = Availability.objects.create(
                option=option, **availability_data
            )

            for item in operating_hours_data:
                OperatingHours.objects.create(availability=availability, **item)

            for item in fixed_time_slots_data:
                FixedTimeSlot.objects.create(availability=availability, **item)

            for item in exceptions_data:
                AvailabilityException.objects.create(availability=availability, **item)

            for pricing_tier_data in pricing_tiers_data:
                participant_type_data = pricing_tier_data.pop("participant_type", None)
                if participant_type_data:
                    participant_type, _ = ParticipantType.objects.get_or_create(
                        **participant_type_data
                    )
                    pricing_tier_data["participant_type"] = participant_type
                PricingTier.objects.create(
                    availability=availability, **pricing_tier_data
                )

    def _parse_json_field(self, data, field_name):
        field_value = data.get(field_name, None)
        if field_value and isinstance(field_value, str):
            try:
                return json.loads(field_value)
            except json.JSONDecodeError:
                raise serializers.ValidationError({field_name: "Invalid JSON format."})
        return field_value


class DiscountMixin:
    """Mixin containing shared discount-related methods"""

    def get_has_discount(self, obj):
        """Check if product has any active discounts"""
        if not obj.option:
            return False

        for availability in obj.option.availabilities.all():
            if hasattr(availability, "discount"):
                if availability.discount.is_active():
                    return True
        return False

    def _get_best_discount(self, obj):
        """Helper method to find the best available discount"""
        if not obj.option or not self.get_has_discount(obj):
            return None

        best_discount = None
        best_discount_value = 0

        for availability in obj.option.availabilities.all():
            if hasattr(availability, "discount"):
                discount = availability.discount
                if discount.is_active():
                    if discount.discount_type == "percent":
                        current_value = (obj.basePrice * discount.percent) / 100
                    else:
                        current_value = discount.fixed_amount

                    if current_value > best_discount_value:
                        best_discount_value = current_value
                        best_discount = discount

        return best_discount

    def get_discounted_price(self, obj):
        best_discount = self._get_best_discount(obj)
        if not best_discount:
            return None

        discounted_price = best_discount.calculate_discounted_price(obj.basePrice)
        request = self.context.get("request")
        if request:
            target_currency = request.GET.get("currency_type", "USD").upper()
            if target_currency != "USD":
                try:
                    return convert_currency(discounted_price, "USD", target_currency)
                except Exception as e:
                    print(f"Currency conversion error: {e}")
        return discounted_price

    def get_discount_percent(self, obj):
        best_discount = self._get_best_discount(obj)
        if not best_discount:
            return None

        if best_discount.discount_type == "percent":
            return best_discount.percent
        else:
            return round((best_discount.fixed_amount / obj.basePrice) * 100)


class TagsSerializer(serializers.ModelSerializer):
    # total_products = serializers.SerializerMethodField()

    class Meta:
        model = Tags
        fields = "__all__"
        # read_only_fields = ["total_products"]

    # def get_total_products(self, obj):
    #     return obj.product_set.count()


class BaseProductSerializer(DiscountMixin, serializers.ModelSerializer):
    avg_rating = serializers.SerializerMethodField()
    total_reviews = serializers.SerializerMethodField()
    discounted_price = serializers.SerializerMethodField()
    discount_percent = serializers.SerializerMethodField()
    has_discount = serializers.SerializerMethodField()
    currency_type = serializers.SerializerMethodField()
    basePrice = CurrencyField(source_currency="USD")
    tags = TagsSerializer(many=True, required=False)

    def get_currency_type(self, obj):
        request = self.context.get("request")
        return request.GET.get("currency_type", "USD").upper() if request else "USD"

    def get_avg_rating(self, obj):
        avg_rating = Review.objects.filter(product_id=obj.id).aggregate(Avg("rating"))[
            "rating__avg"
        ]
        return round(avg_rating, 2) if avg_rating is not None else 0

    def get_total_reviews(self, obj):
        return Review.objects.filter(product_id=obj.id).count()


class ProductSerializer(BaseProductSerializer):
    location = LocationSerializer(many=True, required=False)
    images = ImageSerializer(many=True, required=False)

    class Meta:
        model = Product
        fields = [
            "id",
            "title",
            "metaTitle",
            "basePrice",
            "basePriceFor",
            "discounted_price",
            "discount_percent",
            "has_discount",
            "location",
            "currency_type",
            "duration",
            "status",
            "departure_from",
            "category",
            "images",
            "isFoodIncluded",
            "isTransportIncluded",
            "createdAt",
            "updatedAt",
            "avg_rating",
            "total_reviews",
            "tags",
        ]


class ProductDetailSerializer(BaseProductSerializer):
    summarize = SummarizeSerializer(many=True, required=False)
    location = LocationSerializer(many=True, required=False)
    productKeywords = KeywordSerializer(many=True, required=False)
    overviewcards = OverviewCard1Serializer(many=True, required=False)
    images = ImageSerializer(many=True, required=False)
    inclusions = InclusionServiceSerializer(many=True, required=False)
    exclusions = ExclusionServiceSerializer(many=True, required=False)
    emergencyContacts = EmergencyContactSerializer(many=True, required=False)
    option = OptionDetailSerializer(required=False)
    notSuitable = NotSuitableSerializer(many=True, required=False)
    notAllowed = NotAllowedSerializer(many=True, required=False)
    mustCarryItems = MustCarryItemSerializer(many=True, required=False)
    itineraries = ItinerarySerializer(many=True, required=False)
    related_products = serializers.SerializerMethodField()
    star_distribution = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = "__all__"

    def get_related_products(self, obj):
        request = self.context.get("request")
        related = obj.get_related_products()
        serializer = ProductSerializer(related, many=True, context=self.context)

        if not request:
            return []

        return formate_all_products_glt(serializer.data, request)

    def get_star_distribution(self, obj):
        distribution = {}
        for star in [5, 4, 3, 2, 1]:
            count = Review.objects.filter(product_id=obj.id, rating=star).count()
            total = self.get_total_reviews(obj)
            percentage = round((count / total) * 100) if total > 0 else 0
            distribution[star] = percentage
        return distribution


class DiscountOfferCreateUpdateSerializer(serializers.ModelSerializer):
    tiers = serializers.PrimaryKeyRelatedField(
        many=True, queryset=PricingTier.objects.all(), required=False
    )

    class Meta:
        model = DiscountOffer
        fields = [
            "id",
            "title",
            "tiers",
            "days",
            "start_time",
            "end_time",
            "start_date",
            "end_date",
            "min_participants",
            "max_participants",
            "percent",
            "fixed_amount",
            "discount_type",
            "availability",
        ]
        extra_kwargs = {"availability": {"required": True}}

    def validate(self, data):
        # Validate date ranges
        if data.get("start_date") and data.get("end_date"):
            if data["start_date"] > data["end_date"]:
                raise serializers.ValidationError(
                    {"end_date": "End date must be after start date"}
                )

        # Validate time ranges
        if data.get("start_time") and data.get("end_time"):
            if data["start_time"] >= data["end_time"]:
                raise serializers.ValidationError(
                    {"end_time": "End time must be after start time"}
                )

        # Validate discount amount
        if data.get("discount_type") == "percent" and data.get("percent", 0) > 100:
            raise serializers.ValidationError(
                {"percent": "Percentage discount cannot exceed 100%"}
            )

        if data.get("discount_type") == "fixed" and not data.get("fixed_amount"):
            raise serializers.ValidationError(
                {"fixed_amount": "Fixed amount discount requires amount specification"}
            )

        return data


class ProductCreateUpdateSerializer(serializers.ModelSerializer):
    summarize = SummarizeSerializer(many=True, required=False)
    location = LocationSerializer(many=True, required=False)
    productKeywords = KeywordSerializer(many=True, required=False)
    overviewcards = OverviewCard1Serializer(many=True, required=False)
    inclusions = InclusionServiceSerializer(many=True, required=False)
    exclusions = ExclusionServiceSerializer(many=True, required=False)
    emergencyContacts = EmergencyContactSerializer(many=True, required=False)
    notSuitable = NotSuitableSerializer(many=True, required=False)
    itineraries = ItinerarySerializer(many=True, required=False)
    notAllowed = NotAllowedSerializer(many=True, required=False)
    mustCarryItems = MustCarryItemSerializer(many=True, required=False)
    images = ImageSerializer(many=True, required=False)
    discount_offers = DiscountOfferCreateUpdateSerializer(
        many=True, required=False, write_only=True
    )
    current_discounts = serializers.SerializerMethodField(read_only=True)
    tags = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Tags.objects.all(),
        required=False,
    )

    class Meta:
        model = Product
        fields = [
            "id",
            "languageType",
            "title",
            "category",
            "metaTitle",
            "departure_from",
            "metaDescription",
            "description",
            "basePrice",
            "basePriceFor",
            "discount_offers",
            "cancellationPolicy",
            "duration",
            "option",
            "contactInformation",
            "termsAndConditions",
            "bookingInformation",
            "status",
            "whoWillGuide",
            "shortDescription",
            "reference_code",
            "isFoodIncluded",
            "itineraries",
            "isTransportIncluded",
            "createdAt",
            "updatedAt",
            "summarize",
            "location",
            "productKeywords",
            "overviewcards",
            "images",
            "inclusions",
            "exclusions",
            "emergencyContacts",
            "notSuitable",
            "notAllowed",
            "mustCarryItems",
            "current_discounts",
            "tags",
        ]

    def get_current_discounts(self, obj):
        """Get all active discount information for the product"""
        if not obj.option:
            return []

        discounts = []
        for availability in obj.option.availabilities.all():
            if hasattr(availability, "discount"):
                discount = availability.discount
                if discount.is_active():
                    discounts.append(DiscountOfferCreateUpdateSerializer(discount).data)
        return discounts

    def update(self, instance, validated_data):
        request = self.context.get("request")
        data = request.data

        # Parse nested fields
        summarize_data = self._parse_json_field(data, "summarize")
        location_data = self._parse_json_field(data, "location")
        product_keywords_data = self._parse_json_field(data, "productKeywords")
        overviewcards_data = self._parse_json_field(data, "overviewcards")
        inclusions_data = self._parse_json_field(data, "inclusions")
        exclusions_data = self._parse_json_field(data, "exclusions")
        emergency_contacts_data = self._parse_json_field(data, "emergencyContacts")
        not_suitable_data = self._parse_json_field(data, "notSuitable")
        not_allowed_data = self._parse_json_field(data, "notAllowed")
        must_carry_items_data = self._parse_json_field(data, "mustCarryItems")
        discount_offers_data = self._parse_json_field(data, "discount_offers")
        itineraries_data = self._parse_json_field(data, "itineraries")

        # Remove nested fields from validated_data to avoid conflicts
        validated_data.pop("images", None)
        validated_data.pop("summarize", None)
        validated_data.pop("location", None)
        validated_data.pop("productKeywords", None)
        validated_data.pop("overviewcards", None)
        validated_data.pop("inclusions", None)
        validated_data.pop("exclusions", None)
        validated_data.pop("emergencyContacts", None)
        validated_data.pop("notSuitable", None)
        validated_data.pop("notAllowed", None)
        validated_data.pop("mustCarryItems", None)
        validated_data.pop("discount_offers", None)
        validated_data.pop("itineraries", None)
        tags_data = validated_data.pop("tags", None)

        # Handle image updates
        delete_images = data.get("delete_images", [])
        if delete_images and isinstance(delete_images, str):
            try:
                delete_images = json.loads(delete_images)
            except json.JSONDecodeError:
                raise serializers.ValidationError(
                    {"delete_images": "Invalid JSON format."}
                )

        if delete_images:
            instance.images.filter(id__in=delete_images).delete()

        images_data = request.FILES.getlist("images")
        for image in images_data:
            Image.objects.create(product=instance, image=image)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Update nested fields
        if summarize_data:
            instance.summarize.all().delete()
            for data in summarize_data:
                Summarize.objects.create(**data, product=instance)

        if location_data:
            instance.location.all().delete()
            for data in location_data:
                Location.objects.create(**data, product=instance)

        if product_keywords_data:
            instance.productKeywords.all().delete()
            for data in product_keywords_data:
                Keyword.objects.create(**data, product=instance)

        if overviewcards_data:
            instance.overviewcards.all().delete()
            for data in overviewcards_data:
                OverviewCard1.objects.create(**data, product=instance)

        if itineraries_data:
            instance.itineraries.all().delete()
            for data in itineraries_data:
                Itinerary.objects.create(**data, product=instance)

        if inclusions_data:
            instance.inclusions.all().delete()
            for data in inclusions_data:
                InclusionService.objects.create(**data, product=instance)

        if exclusions_data:
            instance.exclusions.all().delete()
            for data in exclusions_data:
                ExclusionService.objects.create(**data, product=instance)

        if emergency_contacts_data:
            instance.emergencyContacts.all().delete()
            for data in emergency_contacts_data:
                EmergencyContact.objects.create(**data, product=instance)

        if not_suitable_data:
            instance.notSuitable.all().delete()
            for data in not_suitable_data:
                NotSuitable.objects.create(**data, product=instance)

        if not_allowed_data:
            instance.notAllowed.all().delete()
            for data in not_allowed_data:
                NotAllowed.objects.create(**data, product=instance)

        if must_carry_items_data:
            instance.mustCarryItems.all().delete()
            for data in must_carry_items_data:
                MustCarryItem.objects.create(**data, product=instance)

        if discount_offers_data is not None and instance.option:
            self._process_discount_offers(instance.option, discount_offers_data)
        if tags_data:
            instance.tags.set(tags_data)
            instance.save()
        instance.save()

        return instance

    def _parse_json_field(self, data, field_name):
        field_value = data.get(field_name, None)
        if field_value and isinstance(field_value, str):
            try:
                return json.loads(field_value)
            except json.JSONDecodeError:
                raise serializers.ValidationError({field_name: "Invalid JSON format."})
        return field_value

    def _process_discount_offers(self, option, discounts_data):
        """Process discount offers data, ensuring proper format and validation"""
        if not discounts_data:
            return

        # Convert string to list if needed
        if isinstance(discounts_data, str):
            try:
                discounts_data = json.loads(discounts_data)
            except json.JSONDecodeError:
                raise serializers.ValidationError(
                    {"discount_offers": "Invalid JSON format."}
                )

        if not isinstance(discounts_data, list):
            raise serializers.ValidationError(
                {"discount_offers": "Expected a list of discount offers."}
            )

        # Clear existing discounts
        for availability in option.availabilities.all():
            if hasattr(availability, "discount"):
                availability.discount.delete()

        # Process each discount
        for idx, discount_data in enumerate(discounts_data):
            try:
                if not isinstance(discount_data, dict):
                    raise serializers.ValidationError(
                        {f"discount_offers.{idx}": "Expected a dictionary"}
                    )

                # Make a copy to avoid modifying original data
                data = discount_data.copy()

                # Validate required fields
                availability_id = data.get("availability")
                if not availability_id:
                    raise serializers.ValidationError(
                        {
                            f"discount_offers.{idx}.availability": "This field is required."
                        }
                    )

                # Verify availability belongs to this option
                availability = option.availabilities.filter(id=availability_id).first()
                if not availability:
                    raise serializers.ValidationError(
                        {
                            f"discount_offers.{idx}.availability": "Availability not found for this product option."
                        }
                    )

                # Ensure availability is included in the data
                data["availability"] = availability.id

                # Process days field - ensure it's a valid list of day codes
                if "days" in data:
                    if data["days"] is None:
                        data["days"] = []
                    elif isinstance(data["days"], str):
                        try:
                            data["days"] = json.loads(data["days"])
                        except json.JSONDecodeError:
                            raise serializers.ValidationError(
                                {
                                    f"discount_offers.{idx}.days": "Invalid JSON format for days."
                                }
                            )

                    # Validate day codes
                    if isinstance(data["days"], list):
                        valid_days = [day for day in DiscountOffer.DAY_CHOICES]
                        valid_day_codes = [day[0] for day in valid_days]
                        invalid_days = [
                            day for day in data["days"] if day not in valid_day_codes
                        ]

                        if invalid_days:
                            raise serializers.ValidationError(
                                {
                                    f"discount_offers.{idx}.days": f"Invalid day codes: {', '.join(invalid_days)}. Valid codes are: {', '.join(valid_day_codes)}"
                                }
                            )
                    else:
                        raise serializers.ValidationError(
                            {
                                f"discount_offers.{idx}.days": "Days must be a list of day codes."
                            }
                        )

                # Clean tiers data
                if "tiers" in data and isinstance(data["tiers"], list):
                    data["tiers"] = [tier for tier in data["tiers"] if tier is not None]

                # Validate and save
                serializer = DiscountOfferCreateUpdateSerializer(data=data)
                if not serializer.is_valid():
                    raise serializers.ValidationError(
                        {f"discount_offers.{idx}": serializer.errors}
                    )

                # Save the discount
                discount = serializer.save(availability=availability)

                # Add tiers if they exist
                if "tiers" in data and data["tiers"]:
                    discount.tiers.set(data["tiers"])

            except serializers.ValidationError as e:
                raise e
            except Exception as e:
                raise serializers.ValidationError({f"discount_offers.{idx}": str(e)})

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation["current_discounts"] = self.get_current_discounts(instance)
        return representation

    def create(self, validated_data):
        request = self.context.get("request")
        data = request.data
        template_option_id = data.get("option", None)
        if template_option_id:
            try:
                template_option = Option.objects.get(id=template_option_id)
            except Option.DoesNotExist:
                raise serializers.ValidationError({"option_id": "Invalid option ID."})

            new_option = copy_option(template_option)
            validated_data["option"] = new_option
        else:
            validated_data["option"] = None

        summarize_data = self._parse_json_field(data, "summarize")
        location_data = self._parse_json_field(data, "location")
        product_keywords_data = self._parse_json_field(data, "productKeywords")
        overviewcards_data = self._parse_json_field(data, "overviewcards")
        inclusions_data = self._parse_json_field(data, "inclusions")
        itineraries_data = self._parse_json_field(data, "itineraries")
        exclusions_data = self._parse_json_field(data, "exclusions")
        emergency_contacts_data = self._parse_json_field(data, "emergencyContacts")
        not_suitable_data = self._parse_json_field(data, "notSuitable")
        not_allowed_data = self._parse_json_field(data, "notAllowed")
        must_carry_items_data = self._parse_json_field(data, "mustCarryItems")

        validated_data.pop("notSuitable", None)
        validated_data.pop("notAllowed", None)
        validated_data.pop("itineraries", None)
        validated_data.pop("mustCarryItems", None)
        tags_data = validated_data.pop("tags", [])

        images_data = request.FILES.getlist("images")

        product = Product.objects.create(**validated_data)

        if images_data:
            for image_file in images_data:
                Image.objects.create(product=product, image=image_file)

        if summarize_data:
            for item in summarize_data:
                Summarize.objects.create(product=product, **item)

        if location_data:
            for item in location_data:
                Location.objects.create(product=product, **item)

        if product_keywords_data:
            for item in product_keywords_data:
                Keyword.objects.create(product=product, **item)

        if itineraries_data:
            for item in itineraries_data:
                Itinerary.objects.create(product=product, **item)

        if overviewcards_data:
            for item in overviewcards_data:
                OverviewCard1.objects.create(product=product, **item)

        if inclusions_data:
            for item in inclusions_data:
                InclusionService.objects.create(product=product, **item)

        if exclusions_data:
            for item in exclusions_data:
                ExclusionService.objects.create(product=product, **item)

        if emergency_contacts_data:
            for item in emergency_contacts_data:
                EmergencyContact.objects.create(product=product, **item)

        if not_suitable_data:
            for item in not_suitable_data:
                NotSuitable.objects.create(product=product, **item)

        if not_allowed_data:
            for item in not_allowed_data:
                NotAllowed.objects.create(product=product, **item)

        if must_carry_items_data:
            for item in must_carry_items_data:
                MustCarryItem.objects.create(product=product, **item)

        if tags_data:
            product.tags.set(tags_data)
            product.save()
        return product
