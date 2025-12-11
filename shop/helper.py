import os
import paypalrestsdk

# Configure PayPal SDK
paypalrestsdk.configure(
    {
        "mode": os.environ.get("PAYPAL_MODE", "sandbox"),
        "client_id": os.environ.get("PAYPAL_CLIENT_ID"),
        "client_secret": os.environ.get("PAYPAL_CLIENT_SECRET"),
    }
)


def process_paypal_payment(amount, currency, email, description, booking_id):
    try:
        if not isinstance(amount, (int, float)) or amount <= 0:
            return {"status": "failed", "error": "Invalid amount"}

        payment = paypalrestsdk.Payment(
            {
                "intent": "sale",
                "payer": {"payment_method": "paypal", "payer_info": {"email": email}},
                "redirect_urls": {
                    "return_url": "https://viewofbangladesh.com/shop/tours/paypal-return/",
                    "cancel_url": f"https://tourgeeky.com/confirm-checkout?api-type=G&id={booking_id}",
                },
                "transactions": [
                    {
                        "amount": {
                            "total": "{:.2f}".format(amount),
                            "currency": currency,
                        },
                        "description": description,
                        "invoice_number": str(booking_id),
                        "item_list": {
                            "items": [
                                {
                                    "name": description,
                                    "sku": "booking",
                                    "price": "{:.2f}".format(amount),
                                    "currency": currency,
                                    "quantity": 1,
                                }
                            ]
                        },
                    }
                ],
            }
        )

        if payment.create():
            for link in payment.links:
                if link.rel == "approval_url":
                    return {
                        "status": "success",
                        "approval_url": link.href,
                        "payment_id": payment.id,
                    }

        return {"status": "failed", "error": payment.error or "Payment creation failed"}

    except paypalrestsdk.exceptions.ConnectionError as e:
        return {"status": "failed", "error": "Could not connect to PayPal"}
    except Exception as e:
        return {"status": "failed", "error": str(e)}
