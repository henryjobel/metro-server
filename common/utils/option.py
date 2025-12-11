from shop.models import (
    Availability,
    AvailabilityException,
    FixedTimeSlot,
    OperatingHours,
    Option,
    PricingTier,
)


def copy_option(template_option):
    new_option = Option.objects.create(
        name=template_option.name,
        reference_code=template_option.reference_code,
        maximum_group_size=template_option.maximum_group_size,
        is_wheelchair_accessible=template_option.is_wheelchair_accessible,
        skip_the_line_option=template_option.skip_the_line_option,
        skip_the_line_enabled=template_option.skip_the_line_enabled,
        valid_for=template_option.valid_for,
        has_fixed_time=template_option.has_fixed_time,
        audio_guide=template_option.audio_guide,
        booklet=template_option.booklet,
        is_private=template_option.is_private,
        drop_off_type=template_option.drop_off_type,
        meeting_point_type=template_option.meeting_point_type,
        is_template=False,
    )

    for availability in template_option.availabilities.all():
        new_availability = Availability.objects.create(
            option=new_option,
            availability_type=availability.availability_type,
            price_type=availability.price_type,
            schedule_name=availability.schedule_name,
            start_date=availability.start_date,
            end_date=availability.end_date,
        )

        for fixed_time_slot in availability.fixed_time_slots.all():
            FixedTimeSlot.objects.create(
                availability=new_availability,
                day=fixed_time_slot.day,
                start_time=fixed_time_slot.start_time,
                end_time=fixed_time_slot.end_time,
            )

        for operating_hour in availability.operating_hours.all():
            OperatingHours.objects.create(
                availability=new_availability,
                day=operating_hour.day,
                opening_time=operating_hour.opening_time,
                closing_time=operating_hour.closing_time,
            )

        for pricing_tier in availability.pricing_tiers.all():
            PricingTier.objects.create(
                participant_type=pricing_tier.participant_type,
                availability=new_availability,
                min_participants=pricing_tier.min_participants,
                max_participants=pricing_tier.max_participants,
                price=pricing_tier.price,
            )

        # Copy AvailabilityExceptions
        for exception in availability.exceptions.all():
            AvailabilityException.objects.create(
                availability=new_availability,
                date=exception.date,
                opening_time=exception.opening_time,
                closing_time=exception.closing_time,
            )

    return new_option
