from shop.models import WishlistItem

def formate_all_products_glt(data, request):
    api_name = "GLT"
    api_type = "G"
    response_data = []

    for product in data:
        # Extract basic product info
        product_info = {
            "title": product.get("title", ""),
            "category": product.get("category", ""),
            "product_image": product.get("product_image", ""),
            "total_reviews": product.get("total_reviews", 0),
            "avg_rating": product.get("avg_rating", 0),
            "id": product.get("id", ""),
            "images": product.get("images", []),
            "price": float(product.get("basePrice", 0)),
            "discounted_price": product.get("discounted_price", 0),
            "discount_percent": product.get("discount_percent", 0),
            "has_discount": product.get("has_discount", False),
            "tags": product.get("tags", []),
            "is_favorite": False,
            "api": {
                "api_type": api_type,
                "api_name": api_name,
                "id": product.get("id", ""),
            },
            "basePriceFor": product.get("basePriceFor", ""),
            "duration": product.get("duration", ""),
            "currency_type": product.get("currency_type", "USD")
        }

        # Handle favorite status for authenticated users
        if request.user.is_authenticated:
            try:
                if WishlistItem.objects.filter(
                    api_category="G", 
                    product_id=product_info["id"],
                    wishlist__user=request.user
                ).exists():
                    product_info["is_favorite"] = True
            except Exception:
                pass

        # Handle image URLs
        if product_info["product_image"]:
            product_info["image"] = request.build_absolute_uri(product_info["product_image"])
        else:
            product_info["image"] = (
                request.build_absolute_uri(product_info["images"][0]["image"]) 
                if product_info["images"] else ""
            )

        response_data.append(product_info)

    return response_data