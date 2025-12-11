from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Option,
    Availability,
    FixedTimeSlot,
    OperatingHours,
    BlockSlot,
    AvailabilityException,
    ParticipantType,
    PricingTier,
    DiscountOffer,
    Tags,
    Product,
    MeetingPoint,
    DropOff,
    Itinerary,
    HostLanguage,
    AudioGuideLanguage,
    BookletLanguage,
    Summarize,
    Location,
    Keyword,
    Image,
    InclusionService,
    ExclusionService,
    EmergencyContact,
    OverviewCard1,
    NotSuitable,
    NotAllowed,
    MustCarryItem,
    Wishlist,
    WishlistItem,
    Review,
    Booking,
    Participant,
)
from django import forms
from django.core.exceptions import ValidationError

from django.utils import timezone


class FixedTimeSlotInline(admin.TabularInline):
    model = FixedTimeSlot
    extra = 1
    fields = ("day", "start_time", "end_time", 'capacity')


class OperatingHoursInline(admin.TabularInline):
    model = OperatingHours
    extra = 1
    fields = ("day", "opening_time", "closing_time",'capacity')


class AvailabilityExceptionInline(admin.TabularInline):
    model = AvailabilityException
    extra = 1
    fields = ("date", "opening_time", "closing_time")


@admin.register(Availability)
class AvailabilityAdmin(admin.ModelAdmin):
    list_display = (
        "schedule_name",
        "option",
        "availability_type",
        "price_type",
        "start_date",
        "end_date",
    )
    list_filter = ("availability_type", "price_type", "start_date")
    search_fields = ("schedule_name", "option__name")
    date_hierarchy = "start_date"
    inlines = [FixedTimeSlotInline, OperatingHoursInline, AvailabilityExceptionInline]
    fieldsets = (
        (
            "Basic Information",
            {"fields": ("option", "schedule_name", "availability_type", "price_type")},
        ),
        ("Date Range", {"fields": ("start_date", "end_date")}),
    )


@admin.register(Option)
class OptionAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "reference_code",
        "maximum_group_size",
        "is_wheelchair_accessible",
        "is_private",
        "is_template",
        "drop_off_type_display",
        "meeting_point_type_display",
    )
    list_filter = (
        "is_wheelchair_accessible",
        "skip_the_line_enabled",
        "has_fixed_time",
        "audio_guide",
        "booklet",
        "host_language",
        "is_private",
        "is_template",
        "drop_off_type",
        "meeting_point_type",
    )
    search_fields = ("name", "reference_code")
    list_editable = ("is_template", "is_private")
    readonly_fields = ("availabilities_count",)
    fieldsets = (
        (
            "Basic Information",
            {"fields": ("name", "reference_code", "maximum_group_size")},
        ),
        (
            "Accessibility & Features",
            {
                "fields": (
                    "is_wheelchair_accessible",
                    "skip_the_line_option",
                    "skip_the_line_enabled",
                    "audio_guide",
                    "booklet",
                    "host_language",
                )
            },
        ),
        (
            "Service Type",
            {"fields": ("has_fixed_time", "valid_for", "is_private", "is_template")},
        ),
        ("Location Settings", {"fields": ("drop_off_type", "meeting_point_type")}),
        ("Statistics", {"fields": ("availabilities_count",), "classes": ("collapse",)}),
    )

    def drop_off_type_display(self, obj):
        return dict(obj.DROP_OFF_CHOICES).get(obj.drop_off_type, obj.drop_off_type)

    drop_off_type_display.short_description = "Drop-off Type"

    def meeting_point_type_display(self, obj):
        return dict(obj.MEETING_POINT_CHOICES).get(
            obj.meeting_point_type, obj.meeting_point_type
        )

    meeting_point_type_display.short_description = "Meeting Point Type"

    def availabilities_count(self, obj):
        count = obj.availabilities.count()
        return format_html(
            '<a href="{}?option__id__exact={}">{}</a>',
            f"/admin/{Availability._meta.app_label}/{Availability._meta.model_name}/",
            obj.id,
            f"{count} availability schedule{'s' if count != 1 else ''}",
        )

    availabilities_count.short_description = "Availability Schedules"


@admin.register(FixedTimeSlot)
class FixedTimeSlotAdmin(admin.ModelAdmin):
    list_display = ("availability", "day", "start_time", "end_time",'capacity')
    list_filter = ("day", "availability__option")
    search_fields = ("availability__schedule_name", "availability__option__name")
    ordering = ("availability", "day", "start_time")


@admin.register(OperatingHours)
class OperatingHoursAdmin(admin.ModelAdmin):
    list_display = ("availability", "day", "opening_time", "closing_time",'capacity')
    list_filter = ("day", "availability__option")
    search_fields = ("availability__schedule_name", "availability__option__name")
    ordering = ("availability", "day", "opening_time")


@admin.register(BlockSlot)
class BlockSlotAdmin(admin.ModelAdmin):
    list_display = (
        "option",
        "product",
        "date",
        "start_time",
        "end_time",
        "max_participants",
        "availability_type",
    )
    list_filter = ("availability_type", "date", "option")
    search_fields = ("option__name", "product__name")
    date_hierarchy = "date"
    ordering = ("-date", "start_time")
    fieldsets = (
        (
            "Slot Configuration",
            {"fields": ("availability_type", "option", "product", "max_participants")},
        ),
        ("Time Details", {"fields": ("date", "start_time", "end_time")}),
    )


@admin.register(AvailabilityException)
class AvailabilityExceptionAdmin(admin.ModelAdmin):
    list_display = ("availability", "date", "opening_time", "closing_time")
    list_filter = ("date", "availability__option")
    search_fields = ("availability__schedule_name", "availability__option__name")
    date_hierarchy = "date"
    ordering = ("-date", "opening_time")


class PricingTierInline(admin.TabularInline):
    model = PricingTier
    extra = 1
    fields = ("participant_type", "min_participants", "max_participants", "price")
    autocomplete_fields = ["participant_type"]


class DiscountOfferForm(forms.ModelForm):
    class Meta:
        model = DiscountOffer
        fields = "__all__"
        widgets = {
            "days": forms.CheckboxSelectMultiple(choices=DiscountOffer.DAY_CHOICES),
        }

    def clean(self):
        cleaned_data = super().clean()

        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")
        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")
        days = cleaned_data.get("days")
        discount_type = cleaned_data.get("discount_type")
        percent = cleaned_data.get("percent")
        fixed_amount = cleaned_data.get("fixed_amount")

        # Date validation
        if start_date and end_date and start_date > end_date:
            raise ValidationError("End date must be after start date")

        # Time validation
        if start_time and end_time and start_time >= end_time:
            raise ValidationError("End time must be after start time")

        if (start_time and not end_time) or (not start_time and end_time):
            raise ValidationError(
                "Both start and end time must be provided or both omitted"
            )

        # Day-time validation
        if days and not (start_time and end_time):
            raise ValidationError("Day-specific discounts require time window")

        # Discount amount validation
        if discount_type == "percent" and percent and percent > 100:
            raise ValidationError("Percentage discount cannot exceed 100%")

        if discount_type == "fixed" and not fixed_amount:
            raise ValidationError("Fixed amount discount requires amount specification")

        return cleaned_data


@admin.register(ParticipantType)
class ParticipantTypeAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "min_age",
        "max_age",
        "age_range_display",
        "pricing_tiers_count",
    )
    list_filter = ("min_age", "max_age")
    search_fields = ("name",)
    ordering = ("min_age", "name")
    fieldsets = (
        ("Basic Information", {"fields": ("name",)}),
        (
            "Age Range",
            {
                "fields": ("min_age", "max_age"),
                "description": "Set the minimum and maximum age for this participant type",
            },
        ),
    )

    def age_range_display(self, obj):
        return f"{obj.min_age}-{obj.max_age} years"

    age_range_display.short_description = "Age Range"

    def pricing_tiers_count(self, obj):
        count = obj.pricing_tiers.count()
        return format_html(
            '<a href="{}?participant_type__id__exact={}">{}</a>',
            f"/admin/{PricingTier._meta.app_label}/{PricingTier._meta.model_name}/",
            obj.id,
            f"{count} pricing tier{'s' if count != 1 else ''}",
        )

    pricing_tiers_count.short_description = "Pricing Tiers"


@admin.register(PricingTier)
class PricingTierAdmin(admin.ModelAdmin):
    list_display = (
        "participant_type",
        "availability",
        "min_participants",
        "max_participants",
        "price",
        "participant_range",
    )
    list_filter = ("participant_type", "availability__option")
    search_fields = (
        "participant_type__name",
        "availability__schedule_name",
        "availability__option__name",
    )
    autocomplete_fields = ["participant_type", "availability"]
    list_select_related = ("participant_type", "availability", "availability__option")
    fieldsets = (
        (
            "Participant Configuration",
            {"fields": ("participant_type", "min_participants", "max_participants")},
        ),
        ("Pricing & Availability", {"fields": ("availability", "price")}),
    )

    def participant_range(self, obj):
        if obj.min_participants == obj.max_participants:
            return f"{obj.min_participants} participant{'s' if obj.min_participants != 1 else ''}"
        return f"{obj.min_participants}-{obj.max_participants} participants"

    participant_range.short_description = "Group Size"

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("participant_type", "availability", "availability__option")
        )


class PricingTierInlineForDiscount(admin.TabularInline):
    model = DiscountOffer.tiers.through
    extra = 1
    autocomplete_fields = ["pricingtier"]
    verbose_name = "Applicable Pricing Tier"
    verbose_name_plural = "Applicable Pricing Tiers"


@admin.register(DiscountOffer)
class DiscountOfferAdmin(admin.ModelAdmin):
    form = DiscountOfferForm
    list_display = (
        "title",
        "availability",
        "discount_type",
        "discount_value",
        "date_range_display",
        "time_range_display",
        "days_display",
        "participant_range_display",
        "is_active_display",
        "tiers_count",
    )
    list_filter = ("discount_type", "start_date", "end_date", "availability__option")
    search_fields = (
        "title",
        "availability__schedule_name",
        "availability__option__name",
    )
    autocomplete_fields = ["availability"]
    readonly_fields = ("is_active_display",)
    filter_horizontal = ("tiers",)
    date_hierarchy = "start_date"

    fieldsets = (
        ("Basic Information", {"fields": ("title", "availability")}),
        (
            "Discount Configuration",
            {"fields": ("discount_type", "percent", "fixed_amount")},
        ),
        (
            "Date & Time Restrictions",
            {
                "fields": ("start_date", "end_date", "start_time", "end_time", "days"),
                "description": "Set when this discount is applicable",
            },
        ),
        (
            "Participant Restrictions",
            {"fields": ("min_participants", "max_participants")},
        ),
        (
            "Applicable Pricing Tiers",
            {
                "fields": ("tiers",),
                "description": "Select which pricing tiers this discount applies to (leave empty for all tiers)",
            },
        ),
        ("Status", {"fields": ("is_active_display",), "classes": ("collapse",)}),
    )

    def discount_value(self, obj):
        if obj.discount_type == "percent":
            return f"{obj.percent}%"
        elif obj.discount_type == "fixed":
            return f"${obj.fixed_amount}"
        return "No discount"

    discount_value.short_description = "Discount Value"

    def date_range_display(self, obj):
        if obj.start_date and obj.end_date:
            return f"{obj.start_date} to {obj.end_date}"
        elif obj.start_date:
            return f"From {obj.start_date}"
        elif obj.end_date:
            return f"Until {obj.end_date}"
        return "No date restrictions"

    date_range_display.short_description = "Date Range"

    def time_range_display(self, obj):
        if obj.start_time and obj.end_time:
            return (
                f"{obj.start_time.strftime('%H:%M')} - {obj.end_time.strftime('%H:%M')}"
            )
        return "No time restrictions"

    time_range_display.short_description = "Time Window"

    def days_display(self, obj):
        if obj.days:
            day_names = {
                "MON": "Mon",
                "TUE": "Tue",
                "WED": "Wed",
                "THU": "Thu",
                "FRI": "Fri",
                "SAT": "Sat",
                "SUN": "Sun",
            }
            return ", ".join([day_names.get(day, day) for day in obj.days])
        return "All days"

    days_display.short_description = "Days"

    def participant_range_display(self, obj):
        if obj.min_participants and obj.max_participants:
            if obj.min_participants == obj.max_participants:
                return f"{obj.min_participants} participants"
            return f"{obj.min_participants}-{obj.max_participants} participants"
        elif obj.min_participants:
            return f"Min {obj.min_participants} participants"
        elif obj.max_participants:
            return f"Max {obj.max_participants} participants"
        return "No participant restrictions"

    participant_range_display.short_description = "Participants"

    def is_active_display(self, obj):
        is_active = obj.is_active()
        if is_active:
            return format_html('<span style="color: green;">● Active</span>')
        else:
            return format_html('<span style="color: red;">● Inactive</span>')

    is_active_display.short_description = "Current Status"

    def tiers_count(self, obj):
        count = obj.tiers.count()
        if count == 0:
            return "All tiers"
        return f"{count} tier{'s' if count != 1 else ''}"

    tiers_count.short_description = "Applies To"

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("tiers")


@admin.register(Tags)
class TagsAdmin(admin.ModelAdmin):
    list_display = ("name", "image_display", "image_preview")
    search_fields = ("name",)
    list_per_page = 20
    fieldsets = (
        ("Tag Information", {"fields": ("name", "image")}),
        ("Image Preview", {"fields": ("image_preview",), "classes": ("collapse",)}),
    )
    readonly_fields = ("image_preview",)

    def image_display(self, obj):
        if obj.image:
            return "Yes"
        return "No"

    image_display.short_description = "Has Image"

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 100px; max-width: 100px;" />',
                obj.image.url,
            )
        return "No image"

    image_preview.short_description = "Preview"


class ItineraryInline(admin.TabularInline):
    model = Itinerary
    extra = 1
    fields = ("title", "description", "order", "is_main_stop", "latitude", "longitude")
    ordering = ("order",)


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = "__all__"
        widgets = {
            "shortDescription": forms.Textarea(attrs={"rows": 3}),
            "metaDescription": forms.Textarea(attrs={"rows": 3}),
            "bookingInformation": forms.Textarea(attrs={"rows": 4}),
            "termsAndConditions": forms.Textarea(attrs={"rows": 4}),
            "cancellationPolicy": forms.Textarea(attrs={"rows": 4}),
        }

    def clean(self):
        cleaned_data = super().clean()

        # Validate that base price is non-negative
        base_price = cleaned_data.get("basePrice")
        if base_price and base_price < 0:
            raise ValidationError("Base price cannot be negative.")

        return cleaned_data


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductForm
    list_display = (
        "title",
        "category",
        "reference_code",
        "languageType",
        "whoWillGuide",
        "basePrice",
        "status",
        "created_at_display",
        "availability_status",
    )
    list_filter = (
        "category",
        "languageType",
        "whoWillGuide",
        "status",
        "isFoodIncluded",
        "isTransportIncluded",
        "createdAt",
    )
    search_fields = (
        "title",
        "metaTitle",
        "reference_code",
        "category",
        "description",
        "shortDescription",
    )
    readonly_fields = (
        "createdAt",
        "updatedAt",
        "availability_status",
        "related_products_display",
    )
    autocomplete_fields = ["option", "tags"]
    filter_horizontal = ["tags"]
    date_hierarchy = "createdAt"
    inlines = [ItineraryInline]

    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "title",
                    "metaTitle",
                    "reference_code",
                    "status",
                    "category",
                    "languageType",
                    "whoWillGuide",
                )
            },
        ),
        (
            "Descriptions",
            {
                "fields": ("description", "shortDescription", "metaDescription"),
                "classes": ("collapse",),
            },
        ),
        (
            "Pricing & Duration",
            {
                "fields": (
                    "basePrice",
                    "basePriceFor",
                    "duration",
                    "isFoodIncluded",
                    "isTransportIncluded",
                )
            },
        ),
        (
            "Location & Departure",
            {"fields": ("departure_from",), "classes": ("collapse",)},
        ),
        (
            "Additional Information",
            {
                "fields": (
                    "contactInformation",
                    "bookingInformation",
                    "termsAndConditions",
                    "cancellationPolicy",
                ),
                "classes": ("collapse",),
            },
        ),
        ("Relations", {"fields": ("option", "tags")}),
        (
            "Status & Analytics",
            {
                "fields": (
                    "availability_status",
                    "related_products_display",
                    "createdAt",
                    "updatedAt",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def created_at_display(self, obj):
        return obj.createdAt.strftime("%Y-%m-%d")

    created_at_display.short_description = "Created"

    def availability_status(self, obj):
        """Display current availability status"""
        if not obj.option:
            return format_html(
                '<span style="color: orange;">● No Option Configured</span>'
            )

        try:
            # Check availability for today
            today = timezone.now().date()
            availability_data = obj.check_availability(
                obj.id, today.strftime("%Y-%m-%d")
            )

            if (
                isinstance(availability_data, dict)
                and availability_data.get("success") is False
            ):
                return format_html(
                    '<span style="color: red;">● Error: {}</span>',
                    availability_data.get("error", "Unknown error"),
                )

            if availability_data and len(availability_data) > 0:
                total_slots = sum(
                    len(avail["time_slots"]) for avail in availability_data
                )
                if total_slots > 0:
                    return format_html(
                        '<span style="color: green;">● Available ({} slots)</span>',
                        total_slots,
                    )
                else:
                    return format_html(
                        '<span style="color: red;">● Fully Booked</span>'
                    )
            else:
                return format_html(
                    '<span style="color: orange;">● No Availability</span>'
                )

        except Exception as e:
            return format_html('<span style="color: red;">● Error Checking</span>')

    availability_status.short_description = "Availability"

    def related_products_display(self, obj):
        """Display related products count with link"""
        try:
            related_products = obj.get_related_products()
            count = related_products.count()
            return format_html(
                '<a href="{}?category={}">{}</a>',
                f"/admin/{Product._meta.app_label}/{Product._meta.model_name}/",
                obj.category,
                f"{count} related product{'s' if count != 1 else ''}",
            )
        except:
            return "Unable to calculate"

    related_products_display.short_description = "Related Products"

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("option")
            .prefetch_related("tags")
        )

    def save_model(self, request, obj, form, change):
        # Auto-generate metaTitle if not provided
        if not obj.metaTitle and obj.title:
            obj.metaTitle = obj.title

        # Auto-generate metaDescription if not provided
        if not obj.metaDescription and obj.shortDescription:
            obj.metaDescription = obj.shortDescription[:160]  # SEO friendly length

        super().save_model(request, obj, form, change)

    actions = ["activate_products", "deactivate_products"]

    def activate_products(self, request, queryset):
        updated = queryset.update(status=True)
        self.message_user(request, f"{updated} products were successfully activated.")

    activate_products.short_description = "Activate selected products"

    def deactivate_products(self, request, queryset):
        updated = queryset.update(status=False)
        self.message_user(request, f"{updated} products were successfully deactivated.")

    deactivate_products.short_description = "Deactivate selected products"


@admin.register(MeetingPoint)
class MeetingPointAdmin(admin.ModelAdmin):
    list_display = ("option", "address", "landmark", "latitude", "longitude")
    list_filter = ("option",)
    search_fields = ("address", "landmark", "description", "option__name")
    autocomplete_fields = ["option"]

    fieldsets = (
        ("Location Details", {"fields": ("address", "landmark", "description")}),
        (
            "Coordinates",
            {
                "fields": ("latitude", "longitude"),
                "description": "Optional coordinates for map integration",
            },
        ),
        ("Related Option", {"fields": ("option",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("option")


@admin.register(DropOff)
class DropOffAdmin(admin.ModelAdmin):
    list_display = ("option", "address", "landmark", "latitude", "longitude")
    list_filter = ("option",)
    search_fields = ("address", "landmark", "description", "option__name")
    autocomplete_fields = ["option"]

    fieldsets = (
        ("Location Details", {"fields": ("address", "landmark", "description")}),
        (
            "Coordinates",
            {
                "fields": ("latitude", "longitude"),
                "description": "Optional coordinates for map integration",
            },
        ),
        ("Related Option", {"fields": ("option",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("option")


@admin.register(Itinerary)
class ItineraryAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "product",
        "order",
        "is_main_stop",
        "has_coordinates",
        "description_preview",
    )
    list_filter = ("is_main_stop", "product", "product__category")
    search_fields = ("title", "description", "product__title")
    autocomplete_fields = ["product"]
    list_editable = ("order", "is_main_stop")
    ordering = ("product", "order")

    fieldsets = (
        (
            "Basic Information",
            {"fields": ("product", "title", "order", "is_main_stop")},
        ),
        ("Description", {"fields": ("description",), "classes": ("collapse",)}),
        (
            "Coordinates",
            {
                "fields": ("latitude", "longitude"),
                "description": "Optional coordinates for map display",
                "classes": ("collapse",),
            },
        ),
    )

    def description_preview(self, obj):
        if obj.description:
            return (
                obj.description[:50] + "..."
                if len(obj.description) > 50
                else obj.description
            )
        return "-"

    description_preview.short_description = "Description"

    def has_coordinates(self, obj):
        return bool(obj.latitude and obj.longitude)

    has_coordinates.short_description = "Has Coordinates"
    has_coordinates.boolean = True

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("product")


class HostLanguageInline(admin.TabularInline):
    model = HostLanguage
    extra = 1
    fields = ("keyword",)
    autocomplete_fields = ["option"]


class AudioGuideLanguageInline(admin.TabularInline):
    model = AudioGuideLanguage
    extra = 1
    fields = ("keyword",)
    autocomplete_fields = ["option"]


class BookletLanguageInline(admin.TabularInline):
    model = BookletLanguage
    extra = 1
    fields = ("keyword",)
    autocomplete_fields = ["option"]


class SummarizeInline(admin.TabularInline):
    model = Summarize
    extra = 1
    fields = ("summaryText",)
    verbose_name = "Product Summary"
    verbose_name_plural = "Product Summaries"


class LocationInline(admin.TabularInline):
    model = Location
    extra = 1
    fields = ("address",)
    verbose_name_plural = "Product Locations"


class KeywordInline(admin.TabularInline):
    model = Keyword
    extra = 3
    fields = ("keyword",)
    verbose_name_plural = "Product Keywords"


class ImageInline(admin.TabularInline):
    model = Image
    extra = 1
    fields = ("image", "image_preview")
    readonly_fields = ("image_preview",)

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 50px; max-width: 50px;" />',
                obj.image.url,
            )
        return "No image"

    image_preview.short_description = "Preview"


class InclusionServiceInline(admin.TabularInline):
    model = InclusionService
    extra = 3
    fields = ("name",)
    verbose_name = "Included Service"
    verbose_name_plural = "Included Services"


class ExclusionServiceInline(admin.TabularInline):
    model = ExclusionService
    extra = 3
    fields = ("name",)
    verbose_name = "Excluded Service"
    verbose_name_plural = "Excluded Services"


class EmergencyContactInline(admin.TabularInline):
    model = EmergencyContact
    extra = 1
    fields = ("name", "phone")
    verbose_name = "Emergency Contact"
    verbose_name_plural = "Emergency Contacts"


class OverviewCard1Inline(admin.TabularInline):
    model = OverviewCard1
    extra = 1
    fields = ("icon", "title", "subtitle")
    verbose_name = "Overview Card"
    verbose_name_plural = "Overview Cards"


class NotSuitableInline(admin.TabularInline):
    model = NotSuitable
    extra = 3
    fields = ("condition",)
    verbose_name = "Not Suitable For"
    verbose_name_plural = "Not Suitable For"


class NotAllowedInline(admin.TabularInline):
    model = NotAllowed
    extra = 3
    fields = ("restriction",)
    verbose_name = "Not Allowed"
    verbose_name_plural = "Not Allowed Items/Activities"


class MustCarryItemInline(admin.TabularInline):
    model = MustCarryItem
    extra = 3
    fields = ("item",)
    verbose_name = "Must Carry Item"
    verbose_name_plural = "Must Carry Items"


# Main Admin Classes
@admin.register(HostLanguage)
class HostLanguageAdmin(admin.ModelAdmin):
    list_display = ("keyword", "option", "option_product")
    list_filter = ("option",)
    search_fields = ("keyword", "option__name")
    autocomplete_fields = ["option"]

    def option_product(self, obj):
        if hasattr(obj.option, "product"):
            return obj.option.product.title
        return "No product"

    option_product.short_description = "Product"


@admin.register(AudioGuideLanguage)
class AudioGuideLanguageAdmin(admin.ModelAdmin):
    list_display = ("keyword", "option", "option_product")
    list_filter = ("option",)
    search_fields = ("keyword", "option__name")
    autocomplete_fields = ["option"]

    def option_product(self, obj):
        if hasattr(obj.option, "product"):
            return obj.option.product.title
        return "No product"

    option_product.short_description = "Product"


@admin.register(BookletLanguage)
class BookletLanguageAdmin(admin.ModelAdmin):
    list_display = ("keyword", "option", "option_product")
    list_filter = ("option",)
    search_fields = ("keyword", "option__name")
    autocomplete_fields = ["option"]

    def option_product(self, obj):
        if hasattr(obj.option, "product"):
            return obj.option.product.title
        return "No product"

    option_product.short_description = "Product"


@admin.register(Summarize)
class SummarizeAdmin(admin.ModelAdmin):
    list_display = ("summary_preview", "product", "created_at")
    list_filter = ("product",)
    search_fields = ("summaryText", "product__title")
    autocomplete_fields = ["product"]
    readonly_fields = ("created_at",)

    def summary_preview(self, obj):
        return (
            obj.summaryText[:100] + "..."
            if len(obj.summaryText) > 100
            else obj.summaryText
        )

    summary_preview.short_description = "Summary"

    def created_at(self, obj):
        # Assuming you have created_at field, if not, remove this method
        return obj.product.createdAt if hasattr(obj.product, "createdAt") else "N/A"

    created_at.short_description = "Product Created"


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("address_preview", "product", "product_category")
    list_filter = ("product__category",)
    search_fields = ("address", "product__title")
    autocomplete_fields = ["product"]

    def address_preview(self, obj):
        return obj.address[:50] + "..." if len(obj.address) > 50 else obj.address

    address_preview.short_description = "Address"

    def product_category(self, obj):
        return obj.product.category

    product_category.short_description = "Category"


@admin.register(Keyword)
class KeywordAdmin(admin.ModelAdmin):
    list_display = ("keyword", "product", "product_category")
    list_filter = ("product__category",)
    search_fields = ("keyword", "product__title")
    autocomplete_fields = ["product"]

    def product_category(self, obj):
        return obj.product.category

    product_category.short_description = "Category"


@admin.register(Image)
class ImageAdmin(admin.ModelAdmin):
    list_display = ("image_preview", "product", "product_category")
    list_filter = ("product__category",)
    search_fields = ("product__title",)
    autocomplete_fields = ["product"]
    readonly_fields = ("image_preview_large",)

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 50px; max-width: 50px;" />',
                obj.image.url,
            )
        return "No image"

    image_preview.short_description = "Preview"

    def image_preview_large(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 300px; max-width: 300px;" />',
                obj.image.url,
            )
        return "No image"

    image_preview_large.short_description = "Large Preview"

    def product_category(self, obj):
        return obj.product.category

    product_category.short_description = "Category"


@admin.register(InclusionService)
class InclusionServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "product", "product_category")
    list_filter = ("product__category",)
    search_fields = ("name", "product__title")
    autocomplete_fields = ["product"]

    def product_category(self, obj):
        return obj.product.category

    product_category.short_description = "Category"


@admin.register(ExclusionService)
class ExclusionServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "product", "product_category")
    list_filter = ("product__category",)
    search_fields = ("name", "product__title")
    autocomplete_fields = ["product"]

    def product_category(self, obj):
        return obj.product.category

    product_category.short_description = "Category"


@admin.register(EmergencyContact)
class EmergencyContactAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "product", "product_category")
    list_filter = ("product__category",)
    search_fields = ("name", "phone", "product__title")
    autocomplete_fields = ["product"]

    def product_category(self, obj):
        return obj.product.category

    product_category.short_description = "Category"


@admin.register(OverviewCard1)
class OverviewCard1Admin(admin.ModelAdmin):
    list_display = ("title", "icon_preview", "product", "product_category")
    list_filter = ("product__category",)
    search_fields = ("title", "subtitle", "product__title")
    autocomplete_fields = ["product"]
    readonly_fields = ("icon_preview_large",)

    def icon_preview(self, obj):
        if obj.icon:
            return format_html(
                '<div style="max-width: 100px; overflow: hidden; text-overflow: ellipsis;">{}</div>',
                obj.icon[:50] + "..." if len(obj.icon) > 50 else obj.icon,
            )
        return "No icon"

    icon_preview.short_description = "Icon Preview"

    def icon_preview_large(self, obj):
        if obj.icon:
            return format_html('<div style="font-size: 24px;">{}</div>', obj.icon)
        return "No icon"

    icon_preview_large.short_description = "Icon Display"

    def product_category(self, obj):
        return obj.product.category

    product_category.short_description = "Category"


@admin.register(NotSuitable)
class NotSuitableAdmin(admin.ModelAdmin):
    list_display = ("condition", "product", "product_category")
    list_filter = ("product__category",)
    search_fields = ("condition", "product__title")
    autocomplete_fields = ["product"]

    def product_category(self, obj):
        return obj.product.category

    product_category.short_description = "Category"


@admin.register(NotAllowed)
class NotAllowedAdmin(admin.ModelAdmin):
    list_display = ("restriction", "product", "product_category")
    list_filter = ("product__category",)
    search_fields = ("restriction", "product__title")
    autocomplete_fields = ["product"]

    def product_category(self, obj):
        return obj.product.category

    product_category.short_description = "Category"


@admin.register(MustCarryItem)
class MustCarryItemAdmin(admin.ModelAdmin):
    list_display = ("item", "product", "product_category")
    list_filter = ("product__category",)
    search_fields = ("item", "product__title")
    autocomplete_fields = ["product"]

    def product_category(self, obj):
        return obj.product.category

    product_category.short_description = "Category"


# Inline Admin Classes
class WishlistItemInline(admin.TabularInline):
    model = WishlistItem
    extra = 1
    fields = (
        "api_category",
        "product_id",
        "product_title",
        "product_image_preview",
        "created_at",
    )
    readonly_fields = ("product_image_preview", "created_at")
    can_delete = True
    show_change_link = True

    def product_image_preview(self, obj):
        if obj.product_image:
            return format_html(
                '<img src="{}" style="max-height: 50px; max-width: 50px;" />',
                obj.product_image,
            )
        return "No image"

    product_image_preview.short_description = "Image"


class ParticipantInline(admin.TabularInline):
    model = Participant
    extra = 1
    fields = (
        "participant_type",
        "quantity",
        "cost_per_unit",
        "discounted_cost_per_unit",
        "first_name",
        "last_name",
        "total_cost_display",
    )
    readonly_fields = ("total_cost_display",)

    def total_cost_display(self, obj):
        return ""
    total_cost_display.short_description = "Total Cost"


# Main Admin Classes
@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ("user", "items_count", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__email", "user__username")
    readonly_fields = ("created_at", "items_count_display")
    inlines = [WishlistItemInline]
    autocomplete_fields = ["user"]

    def items_count(self, obj):
        return obj.wishitems.count()

    items_count.short_description = "Items"

    def items_count_display(self, obj):
        count = obj.wishitems.count()
        return format_html(
            '<a href="{}?wishlist__id__exact={}">{}</a>',
            f"/admin/{WishlistItem._meta.app_label}/{WishlistItem._meta.model_name}/",
            obj.id,
            f"{count} item{'s' if count != 1 else ''}",
        )

    items_count_display.short_description = "Wishlist Items"


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = (
        "product_title",
        "wishlist_user",
        "api_category",
        "product_duration",
        "product_location",
        "product_price",
        "created_at",
        "product_image_preview",
    )
    list_filter = ("api_category", "created_at", "wishlist__user")
    search_fields = (
        "product_title",
        "product_id",
        "wishlist__user__email",
        "wishlist__user__username",
    )
    readonly_fields = ("created_at", "product_image_large_preview")
    autocomplete_fields = ["wishlist"]

    fieldsets = (
        (
            "Product Information",
            {
                "fields": (
                    "api_category",
                    "product_id",
                    "product_title",
                    "product_duration",
                    "product_location",
                    "product_price",
                )
            },
        ),
        (
            "Image",
            {
                "fields": ("product_image", "product_image_large_preview"),
                "classes": ("collapse",),
            },
        ),
        ("Wishlist Details", {"fields": ("wishlist", "created_at")}),
    )

    def wishlist_user(self, obj):
        return obj.wishlist.user.email

    wishlist_user.short_description = "User"

    def product_image_preview(self, obj):
        if obj.product_image:
            return format_html(
                '<img src="{}" style="max-height: 50px; max-width: 50px;" />',
                obj.product_image,
            )
        return "No image"

    product_image_preview.short_description = "Image"

    def product_image_large_preview(self, obj):
        if obj.product_image:
            return format_html(
                '<img src="{}" style="max-height: 200px; max-width: 200px;" />',
                obj.product_image,
            )
        return "No image"

    product_image_large_preview.short_description = "Large Preview"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("wishlist__user")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "product_title",
        "user_email",
        "rating_stars",
        "api_category",
        "created_at",
        "comment_preview",
    )
    list_filter = ("rating", "api_category", "created_at")
    search_fields = (
        "product_title",
        "user__email",
        "user__username",
        "comment",
        "product_id",
    )
    readonly_fields = ("created_at", "rating_stars_display")
    autocomplete_fields = ["user"]
    date_hierarchy = "created_at"

    fieldsets = (
        (
            "Review Details",
            {"fields": ("user", "rating", "comment", "rating_stars_display")},
        ),
        (
            "Product Information",
            {
                "fields": (
                    "api_category",
                    "product_id",
                    "product_title",
                    "product_image",
                    "product_duration",
                    "product_location",
                    "product_price",
                )
            },
        ),
        ("Metadata", {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def user_email(self, obj):
        return obj.user.email

    user_email.short_description = "User"

    def rating_stars(self, obj):
        stars = "★" * obj.rating + "☆" * (5 - obj.rating)
        return format_html(
            '<span style="color: gold; font-size: 14px;">{}</span>', stars
        )

    rating_stars.short_description = "Rating"

    def rating_stars_display(self, obj):
        stars = "★" * obj.rating + "☆" * (5 - obj.rating)
        return format_html(
            '<span style="color: gold; font-size: 18px;">{}</span>', stars
        )

    rating_stars_display.short_description = "Rating Display"

    def comment_preview(self, obj):
        if obj.comment:
            return obj.comment[:50] + "..." if len(obj.comment) > 50 else obj.comment
        return "-"

    comment_preview.short_description = "Comment"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "booking_id_display",
        "user_email",
        "product_title_preview",
        "status_badge",
        "total_amount",
        "currency_type",
        "departure_date_time",
        "created_at",
        "is_expired_display",
    )
    list_filter = (
        "status",
        "api_category",
        "currency_type",
        "is_guest",
        "created_at",
        "departure_date_time",
    )
    search_fields = (
        "user__email",
        "user__username",
        "product_title",
        "product_id",
        "email",
        "first_name",
        "last_name",
        "phone",
        "stripe_payment_intent_id",
        "paypal_payment_id",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
        "is_expired_display",
        "booking_duration",
        "qr_code_preview",
    )
    autocomplete_fields = ["user"]
    inlines = [ParticipantInline]
    date_hierarchy = "created_at"
    list_per_page = 20

    fieldsets = (
        (
            "Booking Information",
            {"fields": ("user", "is_guest", "status", "api_category", "currency_type")},
        ),
        (
            "Product Details",
            {
                "fields": (
                    "product_id",
                    "availability_id",
                    "product_title",
                    "subtitle",
                    "duration",
                    "departure_from",
                    "departure_date_time",
                    "start_time",
                    "end_time",
                    "product_thumbnail",
                    "location",
                )
            },
        ),
        (
            "Pricing",
            {
                "fields": (
                    "total_amount",
                    "gross_amount",
                    "original_total_amount",
                    "original_gross_amount",
                )
            },
        ),
        (
            "Payment Information",
            {
                "fields": (
                    "payment_gateway",
                    "paypal_payment_id",
                    "stripe_payment_intent_id",
                    "stripe_refund_id",
                    "paypal_refund_id",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            "Guest Information",
            {
                "fields": (
                    "email",
                    "first_name",
                    "last_name",
                    "phone",
                    "date_of_birth",
                    "address",
                    "city",
                    "country",
                    "blood_group",
                    "guest_id",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            "Additional Information",
            {
                "fields": (
                    "availability_type",
                    "is_valid",
                    "ticket_checker",
                    "qr_code",
                    "qr_code_preview",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            "Metadata",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                    "is_expired_display",
                    "booking_duration",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    actions = [
        "mark_as_confirmed",
        "mark_as_completed",
        "mark_as_cancelled",
        "mark_as_refunded",
        "check_expired_bookings",
    ]

    def booking_id_display(self, obj):
        return f"Booking #{obj.id}"

    booking_id_display.short_description = "Booking ID"

    def user_email(self, obj):
        if obj.user:
            return obj.user.email
        return obj.email or "Guest"

    user_email.short_description = "User"

    def product_title_preview(self, obj):
        return (
            obj.product_title[:30] + "..."
            if obj.product_title and len(obj.product_title) > 30
            else obj.product_title
        )

    product_title_preview.short_description = "Product"

    def status_badge(self, obj):
        status_colors = {
            "Reserved": "blue",
            "Confirmed": "green",
            "Completed": "purple",
            "Cancelled": "red",
            "Expired": "orange",
            "Refunded": "gray",
        }
        color = status_colors.get(obj.status, "black")
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; border-radius: 12px; font-size: 12px;">{}</span>',
            color,
            obj.status,
        )

    status_badge.short_description = "Status"

    def is_expired_display(self, obj):
        if obj.is_expired:
            return format_html('<span style="color: red;">● Expired</span>')
        return format_html('<span style="color: green;">● Active</span>')

    is_expired_display.short_description = "Expiry Status"

    def booking_duration(self, obj):
        if obj.created_at:
            duration = timezone.now() - obj.created_at
            hours = duration.total_seconds() / 3600
            return f"{hours:.1f} hours ago"
        return "N/A"

    booking_duration.short_description = "Time Since Booking"

    def qr_code_preview(self, obj):
        if obj.qr_code:
            return format_html(
                '<img src="{}" style="max-height: 200px; max-width: 200px;" />',
                obj.qr_code.url,
            )
        return "No QR Code"

    qr_code_preview.short_description = "QR Code Preview"

    # Admin Actions
    def mark_as_confirmed(self, request, queryset):
        updated = queryset.update(status="Confirmed")
        self.message_user(request, f"{updated} bookings were confirmed.")

    mark_as_confirmed.short_description = "Mark selected bookings as Confirmed"

    def mark_as_completed(self, request, queryset):
        updated = queryset.update(status="Completed")
        self.message_user(request, f"{updated} bookings were completed.")

    mark_as_completed.short_description = "Mark selected bookings as Completed"

    def mark_as_cancelled(self, request, queryset):
        updated = queryset.update(status="Cancelled")
        self.message_user(request, f"{updated} bookings were cancelled.")

    mark_as_cancelled.short_description = "Mark selected bookings as Cancelled"

    def mark_as_refunded(self, request, queryset):
        updated = queryset.update(status="Refunded")
        self.message_user(request, f"{updated} bookings were refunded.")

    mark_as_refunded.short_description = "Mark selected bookings as Refunded"

    def check_expired_bookings(self, request, queryset):
        expired_count = 0
        for booking in queryset:
            if booking.check_and_update_expired():
                expired_count += 1
        self.message_user(request, f"{expired_count} bookings were marked as expired.")

    check_expired_bookings.short_description = "Check and update expired bookings"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = (
        "booking_product",
        "participant_type",
        "quantity",
        "cost_per_unit",
        "total_cost",
        "first_name",
        "last_name",
        "booking_status",
    )
    list_filter = ("participant_type", "booking__status", "currency_type")
    search_fields = (
        "booking__product_title",
        "first_name",
        "last_name",
        "participant_type",
        "booking__user__email",
    )
    readonly_fields = ("total_cost_display",)
    autocomplete_fields = ["booking"]

    fieldsets = (
        (
            "Participant Information",
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "date_of_birth",
                    "participant_type",
                    "quantity",
                )
            },
        ),
        (
            "Pricing",
            {
                "fields": (
                    "cost_per_unit",
                    "discounted_cost_per_unit",
                    "original_cost_per_unit",
                    "original_discounted_cost_per_unit",
                    "currency_type",
                    "total_cost_display",
                )
            },
        ),
        (
            "Additional Information",
            {
                "fields": ("tier_id", "option_name", "ticket", "ticket_info"),
                "classes": ("collapse",),
            },
        ),
        ("Booking Reference", {"fields": ("booking",)}),
    )

    def booking_product(self, obj):
        return obj.booking.product_title

    booking_product.short_description = "Product"

    def booking_status(self, obj):
        return obj.booking.status

    booking_status.short_description = "Booking Status"

    def total_cost(self):
        return self.quantity * self.cost_per_unit

    total_cost.short_description = "Total Cost"

    def total_cost_display(self, obj):
        return f"${obj.total_cost():.2f} {obj.currency_type}"

    total_cost_display.short_description = "Total Cost"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("booking", "booking__user")


# Optional: Add wishlist inline to User admin
class WishlistInline(admin.StackedInline):
    model = Wishlist
    can_delete = False
    verbose_name_plural = "Wishlist"
    fields = ("created_at",)
    readonly_fields = ("created_at",)
