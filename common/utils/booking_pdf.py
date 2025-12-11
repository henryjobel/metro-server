import openpyxl
from io import BytesIO
from config.settings import BASE_DIR
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import Table, TableStyle
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from datetime import datetime


def generate_excel(booking):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Booking {booking.booking_reference}"
    email = booking.user.email if not booking.is_guest else booking.email

    # Booking Details
    data = [
        ["Booking ID", booking.id],
        ["User Email", email],
        ["Product ID", booking.product_id if booking.product_id else "N/A"],
        ["Product Title", booking.product_title],
        [
            "Start Time",
            booking.start_time.strftime("%H:%M") if booking.start_time else "N/A",
        ],
        ["End Time", booking.end_time.strftime("%H:%M") if booking.end_time else "N/A"],
        ["Duration", booking.duration],
        ["Departure From", booking.departure_from if booking.departure_from else "N/A"],
        [
            "Departure Date & Time",
            booking.departure_date_time.strftime("%Y-%m-%d %H:%M")
            if booking.departure_date_time
            else "N/A",
        ],
        ["Total Amount", booking.total_amount],
        ["Gross Amount", booking.gross_amount],
        ["Discount Percent", f"{booking.discount_percent}%"],
        ["Location", booking.location if booking.location else "N/A"],
        ["API Category", booking.api_category],
        [
            "Availability Type",
            booking.availability_type if booking.availability_type else "N/A",
        ],
        ["Status", booking.status],
        ["Is Valid", "Yes" if booking.is_valid else "No"],
        ["Ticket Checker", booking.ticket_checker if booking.ticket_checker else "N/A"],
        ["Created At", booking.created_at.strftime("%Y-%m-%d %H:%M")],
        ["Updated At", booking.updated_at.strftime("%Y-%m-%d %H:%M")],
    ]

    # Append Booking Info
    for row in data:
        ws.append(row)

    # Add Participants Section
    ws.append([])  # Empty row for spacing
    ws.append(["Participants"])  # Section Header
    ws.append(
        [
            "Participant Type",
            "Quantity",
            "Cost Per Unit",
            "Total Cost",
            "Ticket",
            "Option Name",
        ]
    )  # Headers

    for participant in booking.participants.all():
        ws.append(
            [
                participant.participant_type,
                participant.quantity,
                participant.cost_per_unit,
                participant.total_cost(),
                participant.ticket if participant.ticket else "N/A",
                participant.option_name if participant.option_name else "N/A",
            ]
        )

    # Save file to memory
    output = BytesIO()
    wb.save(output)
    output.seek(0)

    return output


def generate_pdf(booking):
    try:
        # Create PDF buffer
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=20,
            leftMargin=20,
            topMargin=10,
            bottomMargin=10,
        )
        symbol = booking.currency_type

        styles = getSampleStyleSheet()
        elements = []
        content_width = letter[0] - 40  # 20 left + 20 right margins

        # Custom styles
        right_align_style = ParagraphStyle(
            name="RightAlign",
            parent=styles["BodyText"],
            alignment=TA_RIGHT,
            fontSize=10,
            spaceAfter=2,
        )

        table_header_center_align_style = ParagraphStyle(
            name="CenterAlign",
            parent=styles["BodyText"],
            alignment=TA_CENTER,
            fontSize=10,
            textColor="#FFFFFF",
        )
        center_align_style = ParagraphStyle(
            name="CenterAlign",
            parent=styles["BodyText"],
            alignment=TA_CENTER,
            fontSize=10,
        )
        participant_detail_style = ParagraphStyle(
            name="ParticipantDetail",
            parent=styles["BodyText"],
            fontSize=9,
            textColor="#333333",
            leading=12,
            spaceAfter=5,
        )
        # ========== HEADER SECTION ========== #
        # Company details with right alignment
        company_details = Table(
            [
                [
                    Paragraph(
                        "<b>TOURGEEKY</b>",
                        ParagraphStyle(
                            name="CompanyName",
                            fontSize=14,
                            textColor="#2A5CAA",
                            alignment=TA_RIGHT,
                        ),
                    )
                ],
                [Paragraph("Suite A 82 James Carter Road, Mildenhall, Bury St. Edmunds", right_align_style)],
                [Paragraph("United Kingdom, IP28 7DE", right_align_style)],
                [Paragraph("info@tourgeeky.com", right_align_style)],
                [Paragraph("+44 1202 160349", right_align_style)],
            ],
            style=TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            ),
            colWidths=[content_width - 120],
        )

        header_table = Table(
            [
                [
                    Image(
                        f"{BASE_DIR}/media/images/company/logo.png",
                        width=120,
                        height=60,
                        hAlign="LEFT",
                    ),
                    company_details,
                ]
            ],
            colWidths=[120, content_width - 120],
            style=TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 20),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]
            ),
        )
        elements.append(header_table)

        # Receipt title bar
        elements.append(
            Table(
                [
                    [
                        Paragraph(
                            "<font color='#FFFFFF'><b>BOOKING CONFIRMATION</b></font>",
                            ParagraphStyle(
                                name="HeaderBar",
                                textColor=colors.white,
                                fontSize=12,
                                alignment=TA_CENTER,
                            ),
                        )
                    ]
                ],
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), "#2A5CAA"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("TOPPADDING", (0, 0), (-1, -1), 8),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ]
                ),
                colWidths=[content_width],
            )
        )
        elements.append(Spacer(1, 15))

        # ========== RECEIPT METADATA ========== #
        metadata = Table(
            [
                [
                    Paragraph(
                        f"<b>Booking Ref #:</b> {booking.booking_reference}",
                        styles["BodyText"],
                    ),
                    Paragraph(
                        f"<b>Date:</b> {booking.created_at.strftime('%b %d, %Y')}",
                        styles["BodyText"],
                    ),
                    Paragraph(
                        "<b>Status:</b> <font color='#2ecc71'>Confirmed</font>",
                        styles["BodyText"],
                    ),
                ]
            ],
            colWidths=[content_width / 3, content_width / 3, content_width / 3],
            style=TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 20),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ]
            ),
        )
        elements.append(metadata)

        # ========== BOOKING DETAILS ========== #
        elements.append(
            Paragraph(
                "<b>YOUR BOOKING DETAILS</b>",
                ParagraphStyle(
                    name="SectionHeader",
                    fontSize=12,
                    textColor="#2A5CAA",
                    spaceAfter=10,
                ),
            )
        )

        # Main experience card
        experience_data = Table(
            [
                [
                    Image(booking.product_thumbnail, width=80, height=80)
                    if booking.product_thumbnail
                    else Paragraph("No Image", styles["Normal"]),
                    Table(
                        [
                            [
                                Paragraph(
                                    f"<b>{booking.product_title}</b>",
                                    styles["BodyText"],
                                )
                            ],
                            [
                                Paragraph(
                                    f"<font color='#555555' size=10>{booking.duration} • {booking.departure_date_time.strftime('%a, %b %d, %Y at %I:%M %p')}</font>",
                                    styles["BodyText"],
                                )
                            ],
                            [
                                Paragraph(
                                    f"<font color='#555555' size=10>Booking Reference: {booking.booking_reference}</font>",
                                    styles["BodyText"],
                                )
                            ],
                        ],
                        style=TableStyle(
                            [
                                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                            ]
                        ),
                    ),
                ]
            ],
            colWidths=[100, content_width - 100],
            style=TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (0, 0), (0, 0), "CENTER"),
                    ("LEFTPADDING", (1, 0), (1, 0), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 15),
                    ("BOX", (0, 0), (-1, -1), 1, "#e0e0e0"),
                    ("BACKGROUND", (0, 0), (-1, -1), "#f9f9f9"),
                ]
            ),
        )
        elements.append(experience_data)

        # ========== PARTICIPANTS ========== #
        elements.append(Spacer(1, 15))
        elements.append(
            Paragraph(
                "<b>TRAVELERS</b>",
                ParagraphStyle(
                    name="SectionHeader",
                    fontSize=12,
                    textColor="#2A5CAA",
                    spaceAfter=10,
                ),
            )
        )

        # Centered participants table
        participant_col_widths = [
            content_width * 0.45,  # Type
            content_width * 0.15,  # Qty
            content_width * 0.20,  # Unit Price
            content_width * 0.20,  # Total
        ]

        participant_data = [
            [
                Paragraph("<b>Type</b>", table_header_center_align_style),
                Paragraph("<b>Qty</b>", table_header_center_align_style),
                Paragraph("<b>Unit Price</b>", table_header_center_align_style),
                Paragraph("<b>Total</b>", table_header_center_align_style),
            ]
        ]
        for participant in booking.participants.all():
            participant_data.append(
                [
                    Paragraph(participant.participant_type, center_align_style),
                    Paragraph(str(participant.quantity), center_align_style),
                    Paragraph(
                        f"{symbol}{participant.cost_per_unit:.2f}", center_align_style
                    ),
                    Paragraph(
                        f"{symbol}{(participant.cost_per_unit * participant.quantity):.2f}",
                        center_align_style,
                    ),
                ]
            )

        participant_table = Table(
            participant_data,
            colWidths=participant_col_widths,
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), "#2A5CAA"),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("FONT", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 10),
                    ("GRID", (0, 0), (-1, -1), 0.5, "#e0e0e0"),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                    ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
                ]
            ),
        )
        elements.append(participant_table)
        # ========== CUSTOMER INFO & PAYMENT SUMMARY SIDE BY SIDE ========== #
        elements.append(Spacer(1, 20))
        elements.append(
            Paragraph(
                "<b>CUSTOMER & PAYMENT INFORMATION</b>",
                ParagraphStyle(
                    name="SectionHeader",
                    fontSize=12,
                    textColor="#2A5CAA",
                    spaceAfter=10,
                ),
            )
        )

        # Prepare customer info
        email = booking.user.email if not booking.is_guest else booking.email
        first_name = (
            booking.user.first_name if not booking.is_guest else booking.first_name
        )
        last_name = (
            booking.user.last_name if not booking.is_guest else booking.last_name
        )
        phone = booking.user.phone if not booking.is_guest else booking.phone

        # Calculate column widths
        left_col_width = (
            content_width * 0.45
        )  # Slightly less than half to account for padding
        right_col_width = content_width * 0.45

        customer_data = [
            [
                Paragraph("<b>Primary Traveler:</b>", styles["BodyText"]),
                Paragraph(f"{first_name} {last_name}", styles["BodyText"]),
            ],
            [
                Paragraph("<b>Email:</b>", styles["BodyText"]),
                Paragraph(email, styles["BodyText"]),
            ],
            [
                Paragraph("<b>Phone:</b>", styles["BodyText"]),
                Paragraph(phone or "Not provided", styles["BodyText"]),
            ],
        ]

        customer_table = Table(
            customer_data,
            colWidths=[100, left_col_width - 100],  # Label width + remaining space
            style=TableStyle(
                [
                    ("FONT", (0, 0), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 10),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (0, -1), 0),  # Left align labels
                    ("LEFTPADDING", (1, 0), (1, -1), 5),  # Small padding for values
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            ),
        )

        # Prepare payment summary
        payment_data = [
            [
                Paragraph("<b>Subtotal:</b>", styles["BodyText"]),
                Paragraph(f"{symbol}{booking.gross_amount:.2f}", styles["BodyText"]),
            ],
            [
                Paragraph("<b>Taxes & Fees:</b>", styles["BodyText"]),
                Paragraph(f"{symbol}0.00", styles["BodyText"]),
            ],
            [
                Paragraph("<b>Discount:</b>", styles["BodyText"]),
                Paragraph(
                    f"-{symbol}{(booking.gross_amount - booking.total_amount):.2f}"
                    if booking.total_amount < booking.gross_amount
                    else f"-{symbol}0.00",
                    styles["BodyText"],
                ),
            ],
            [
                Paragraph("", styles["BodyText"]),
                Paragraph("", styles["BodyText"]),
            ],  # Spacer
            [
                Paragraph("<b>TOTAL PAID</b>", styles["BodyText"]),
                Paragraph(
                    f"<b>{symbol}{booking.total_amount:.2f}</b>", styles["BodyText"]
                ),
            ],
        ]

        payment_table = Table(
            payment_data,
            colWidths=[100, right_col_width - 100],  # Match customer table layout
            style=TableStyle(
                [
                    ("FONT", (0, 0), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 10),
                    ("ALIGN", (0, 0), (0, -1), "LEFT"),  # Left align labels
                    ("ALIGN", (1, 0), (1, -1), "RIGHT"),  # Right align values
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LINEABOVE", (0, 4), (1, 4), 1, "#2A5CAA"),  # Line above total
                    ("BOTTOMPADDING", (0, 3), (1, 3), 5),  # Spacing before total
                    ("LEFTPADDING", (0, 0), (0, -1), 0),
                    (
                        "RIGHTPADDING",
                        (1, 0),
                        (1, -1),
                        0,
                    ),  # No right padding for right-aligned numbers
                ]
            ),
        )

        # Combine into side-by-side tables with a small gap between them
        side_by_side_table = Table(
            [
                [customer_table, Spacer(10, 1), payment_table]
            ],  # Added spacer between tables
            colWidths=[left_col_width, 10, right_col_width],  # 10px spacer width
            style=TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ]
            ),
        )
        elements.append(side_by_side_table)
        # ========== PARTICIPANT DETAILS SECTION ========== #
        if booking.participants.exists():
            elements.append(Spacer(1, 15))
            elements.append(
                Paragraph(
                    "<b>PARTICIPANT DETAILS</b>",
                    ParagraphStyle(
                        name="SectionHeader",
                        fontSize=12,
                        textColor="#2A5CAA",
                        spaceAfter=10,
                    ),
                )
            )

            # Create a list to hold participant details
            participant_details = []

            for idx, participant in enumerate(booking.participants.all(), 1):
                # Format date of birth if available
                dob = (
                    participant.date_of_birth.strftime("%b %d, %Y")
                    if participant.date_of_birth
                    else "Not specified"
                )

                # Create participant details table
                participant_table = Table(
                    [
                        [
                            Paragraph(
                                f"<b>Participant {idx}:</b> {participant.participant_type}",
                                participant_detail_style,
                            )
                        ],
                        [
                            Paragraph(
                                f"<b>Name:</b> {participant.first_name or ''} {participant.last_name or ''}",
                                participant_detail_style,
                            )
                        ],
                        [
                            Paragraph(
                                f"<b>Date of Birth:</b> {dob}", participant_detail_style
                            )
                        ],
                        [
                            Paragraph(
                                f"<b>Ticket Type:</b> {participant.option_name or 'Standard'}",
                                participant_detail_style,
                            )
                        ],
                    ],
                    colWidths=[content_width],
                    style=TableStyle(
                        [
                            ("LEFTPADDING", (0, 0), (-1, -1), 10),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                            ("BOX", (0, 0), (-1, -1), 0.5, "#e0e0e0"),
                            ("BACKGROUND", (0, 0), (-1, -1), "#f9f9f9"),
                        ]
                    ),
                )

                participant_details.append(participant_table)
                participant_details.append(
                    Spacer(1, 10)
                )  # Add space between participants

            # Add all participant details to elements
            elements.extend(participant_details)

        # ========== FOOTER ========== #
        elements.append(Spacer(1, 30))
        elements.append(
            HRFlowable(width="100%", thickness=0.5, color="#e0e0e0", spaceAfter=10)
        )
        footer_text = f"""
            <para align=center>
                <font size=9 color='#555555'>
                    <b>Need help?</b> Contact our customer service at info@tourgeeky.com<br/>                   
                </font><br/><br/>
                <font size=8 color='#999999'>
                    © {datetime.now().year} TourGeeky. All rights reserved.<br/>
                     or call +44 1202 160349
                    Suite A 82 James Carter Road, Mildenhall, Bury St. Edmunds, United Kingdom
                </font>
            </para>
            """

        elements.append(Paragraph(footer_text, styles["Normal"]))

        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        return buffer
    except:
        return None


def generate_invoice(booking):
    try:
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=20,
            leftMargin=20,
            topMargin=20,
            bottomMargin=20,
        )
        symbol = booking.currency_type
        styles = getSampleStyleSheet()
        elements = []
        content_width = letter[0] - 40

        # Custom styles
        header_style = ParagraphStyle(
            name="Header",
            fontSize=16,
            textColor="#2A5CAA",
            spaceAfter=5,
            alignment=TA_CENTER,
            fontName="Helvetica-Bold",
        )

        status_style = ParagraphStyle(
            name="Status",
            fontSize=10,
            textColor="#FFFFFF",
            alignment=TA_CENTER,
            fontName="Helvetica-Bold",
            backColor="#2ecc71" if booking.status == "Confirmed" else "#e74c3c",
        )
        bold_style = ParagraphStyle(
            name="Bold", parent=styles["BodyText"], fontName="Helvetica-Bold"
        )
        participant_style = ParagraphStyle(
            name="Participant",
            fontSize=9,
            textColor="#333333",
            leftIndent=10,
            spaceAfter=5,
        )

        # ========== INVOICE HEADER ========== #
        header_table = Table(
            [
                [
                    Paragraph("<b>INVOICE</b>", header_style),
                    Paragraph(
                        f"{'PAID' if booking.status == 'Confirmed' else 'UNPAID'}",
                        status_style,
                    ),
                ],
                [
                    Paragraph(
                        f"<b>INVOICE #:</b> {booking.booking_reference}", styles["BodyText"]
                    )
                ],
                [
                    Paragraph(
                        f"<b>Date:</b> {datetime.now().strftime('%b %d, %Y')}",
                        styles["BodyText"],
                    )
                ],
            ],
            colWidths=[content_width - 60, 60],
        )

        elements.append(header_table)
        elements.append(Spacer(1, 15))

        email = booking.user.email if not booking.is_guest else booking.email
        first_name = (
            booking.user.first_name if not booking.is_guest else booking.first_name
        )
        last_name = (
            booking.user.last_name if not booking.is_guest else booking.last_name
        )
        phone = booking.user.phone if not booking.is_guest else booking.phone

        # ========== COMPANY & CLIENT INFO ========== #
        info_data = [
            [
                Paragraph("<b>From:</b>", styles["BodyText"]),
                Paragraph("<b>Bill To:</b>", styles["BodyText"]),
            ],
            [
                Paragraph("<b>TourGeeky</b>", styles["BodyText"]),
                Paragraph(f"<b>{f'{first_name} {last_name}'}</b>", styles["BodyText"]),
            ],
            [
                Paragraph("Suite A 82 James Carter Road, Mildenhall, Bury St. Edmunds, UK, IP28 7DE", styles["BodyText"]),
                Paragraph(email, styles["BodyText"]),
            ],
            [
                Paragraph(
                    "info@tourgeeky.com", styles["BodyText"]
                ),
                Paragraph(phone or "Phone not provided", styles["BodyText"]),
            ],
        ]

        info_table = Table(info_data, colWidths=[content_width / 2, content_width / 2])
        elements.append(info_table)
        elements.append(Spacer(1, 20))

        # ========== BOOKING DETAILS ========== #
        elements.append(Paragraph("BOOKING DETAILS", styles["Heading2"]))

        details_data = [
            [Paragraph("Reference:", bold_style), {booking.booking_reference}],
            [Paragraph("Tour:", bold_style), booking.product_title],
            [
                Paragraph("Date:", bold_style),
                booking.departure_date_time.strftime("%b %d, %Y"),
            ],
            [
                Paragraph("Time:", bold_style),
                booking.departure_date_time.strftime("%I:%M %p"),
            ],
            [Paragraph("Duration:", bold_style), booking.duration],
        ]

        details_table = Table(details_data, colWidths=[100, content_width - 100])
        elements.append(details_table)
        elements.append(Spacer(1, 15))

        # ========== PARTICIPANT DETAILS ========== #
        if booking.participants.exists():
            elements.append(
                Paragraph("<b>PARTICIPANT INFORMATION</b>", styles["Heading2"])
            )

            participant_data = []
            for idx, participant in enumerate(booking.participants.all(), 1):
                dob = (
                    participant.date_of_birth.strftime("%b %d, %Y")
                    if participant.date_of_birth
                    else "Not specified"
                )
                participant_info = [
                    Paragraph(
                        f"<b>Participant {idx}:</b> {participant.participant_type}",
                        participant_style,
                    ),
                    Paragraph(
                        f"<b>Name:</b> {participant.first_name or ''} {participant.last_name or ''}",
                        participant_style,
                    ),
                    Paragraph(f"<b>Date of Birth:</b> {dob}", participant_style),
                    Spacer(1, 10),
                ]
                participant_data.extend(participant_info)

            elements.extend(participant_data)
            elements.append(Spacer(1, 15))

        # ========== ITEMIZED CHARGES ========== #
        elements.append(Paragraph("<b>ITEMIZED CHARGES</b>", styles["Heading2"]))

        item_data = [
            [
                Paragraph("<b>Description</b>", styles["Heading3"]),
                Paragraph("<b>Qty</b>", styles["Heading3"]),
                Paragraph("<b>Unit Price</b>", styles["Heading3"]),
                Paragraph("<b>Amount</b>", styles["Heading3"]),
            ]
        ]

        for p in booking.participants.all():
            item_data.append(
                [
                    p.participant_type,
                    str(p.quantity),
                    f"{symbol}{p.cost_per_unit:.2f}",
                    f"{symbol}{(p.cost_per_unit * p.quantity):.2f}",
                ]
            )

        items_table = Table(
            item_data,
            colWidths=[
                content_width * 0.5,
                content_width * 0.15,
                content_width * 0.15,
                content_width * 0.2,
            ],
            style=[
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#2A5CAA")),
                ("LINEABOVE", (0, -1), (-1, -1), 0.5, colors.lightgrey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ],
        )
        elements.append(items_table)
        elements.append(Spacer(1, 10))

        # ========== PAYMENT SUMMARY ========== #
        summary_data = [
            ["Subtotal:", f"{symbol}{booking.gross_amount:.2f}"],
            ["Taxes:", f"{symbol}0.00"],
            [
                "Discount:",
                f"-{symbol}{(booking.gross_amount - booking.total_amount):.2f}",
            ],
            ["", ""],
            [
                Paragraph("TOTAL DUE", bold_style),
                Paragraph(f"{symbol}{booking.total_amount:.2f}", bold_style),
            ],
        ]

        summary_table = Table(
            summary_data,
            colWidths=[content_width * 0.8, content_width * 0.2],
            style=[
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("LINEABOVE", (0, -1), (1, -1), 1, colors.HexColor("#2A5CAA")),
                ("SPAN", (0, -2), (1, -2)),
            ],
        )
        elements.append(summary_table)
        elements.append(Spacer(1, 20))

        # ========== FOOTER ========== #
        elements.append(HRFlowable(width="100%", thickness=0.5, color="#e0e0e0"))
        elements.append(Spacer(1, 10))

        footer = Paragraph(
            f"Thank you for your business! • support@tourgeeky.com • +1 (800) 123-4567<br/>"
            f"© {datetime.now().year} TourGeeky. All rights reserved.",
            ParagraphStyle(
                name="Footer", fontSize=8, textColor="#555555", alignment=TA_CENTER
            ),
        )
        elements.append(footer)

        doc.build(elements)
        buffer.seek(0)
        return buffer
    except Exception as e:
        print(f"Error generating invoice: {str(e)}")
        return None
