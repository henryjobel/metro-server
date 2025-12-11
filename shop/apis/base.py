from django.core.paginator import Paginator
from django.core.cache import cache
from .glt import GltAPI
from .utils.glt import formate_all_products_glt
from shop.models import WishlistItem
from collections import defaultdict
import ast
from django.core.paginator import Paginator


def format_tour_response(data):
    glt = data["formatted_glt"]
    filtered_data = glt[:16]

    for idx, item in enumerate(filtered_data, start=1):
        item["id"] = idx

    return {"status": True, "data": filtered_data}


def format_filter_tour_response(data, request=None):
    # Extract parameters safely
    try:
        params = {
            "category": (request.data.get("category", "") or "").lower(),
            "search": (request.data.get("search", "") or "").lower(),
            "tags": request.data.get(
                "tags", ""
            ),
            "sort": request.data.get("sort", ""),
            "page": int(request.data.get("page", 1)),
        }
    except (AttributeError, ValueError):
        params = {"category": "", "search": "", "tags": "", "sort": "", "page": 1}

    page_size = 12
    filtered_data = data.get("formatted_glt", [])

    # Filter by category
    if params["category"] and params["category"] != "all":
        filtered_data = [
            item
            for item in filtered_data
            if isinstance(item.get("category"), str)
            and params["category"] == item["category"].lower()
        ]

    # Filter by search term (only in title, not tags)
    if params["search"]:
        search_term = params["search"]
        filtered_data = [
            item
            for item in filtered_data
            if isinstance(item.get("title"), str)
            and search_term in item["title"].lower()
        ]

    # Filter by tags (separate from search)
    if params["tags"]:
        requested_tags = [
            tag.strip().lower() for tag in params["tags"].split(",") if tag.strip()
        ]

        filtered_data = [
            item
            for item in filtered_data
            if any(
                requested_tag
                in (
                    tag.get("name", "").lower()
                    if isinstance(tag, dict)
                    else str(tag).lower()
                )
                for requested_tag in requested_tags
                for tag in (
                    item.get("tags", [])
                    if isinstance(item.get("tags"), (list, tuple))
                    else []
                )
            )
        ]

    # Sorting
    sort_mapping = {
        "name-asc": ("title", False),
        "name-desc": ("title", True),
        "price-asc": ("price", False),
        "price-desc": ("price", True),
        "asc": ("id", False),
        "desc": ("id", True),
    }

    if params["sort"] in sort_mapping:
        field, reverse = sort_mapping[params["sort"]]
        filtered_data.sort(
            key=lambda x: (
                x[field].lower()
                if field == "title"
                else float(x[field])
                if field == "price"
                else x[field]
            ),
            reverse=reverse,
        )

    # Tag processing with safe iteration
    tag_stats = {}
    for item in filtered_data:
        tags = item.get("tags", [])
        if not isinstance(tags, (list, tuple)):
            continue

        for tag in tags:
            # Handle both dictionary tags and string tags
            if isinstance(tag, dict):
                tag_id = tag.get("id")
                tag_name = tag.get("name", "")
                tag_key = f"{tag_id}:{tag_name}" if tag_id else tag_name
                tag_data = tag
            else:
                tag_name = str(tag)
                tag_key = tag_name
                tag_data = {"name": tag_name}

            # Initialize or update tag stats
            if tag_key not in tag_stats:
                tag_stats[tag_key] = {**tag_data, "count": 0}
            tag_stats[tag_key]["count"] += 1

    # Pagination and final output
    paginator = Paginator(filtered_data, page_size)
    result_page = paginator.get_page(params["page"])

    # Add sequential IDs
    start_idx = (result_page.number - 1) * page_size + 1
    for idx, item in enumerate(result_page, start=start_idx):
        item["id"] = idx

    return {
        "status": True,
        "data": list(result_page),
        "tags": sorted(
            tag_stats.values(), key=lambda x: (-x["count"], x.get("name", ""))
        ),
        "pagination": {
            "total_pages": paginator.num_pages,
            "current_page": result_page.number,
            "total_items": paginator.count,
            "page_size": page_size,
        },
    }


def format_tour_detail_response(data={}, api_type=None, id=None, request=None):
    if api_type:
        is_favorite = False

        if request.user.is_authenticated:
            try:
                WishlistItem.objects.get(
                    api_category=api_type.upper(),
                    product_id=id,
                    wishlist__user=request.user,
                )
                is_favorite = True
            except WishlistItem.DoesNotExist:
                is_favorite = False

        data["is_favorite"] = is_favorite
        return {
            "status": True,
            "data": data,
        }
    return {
        "status": True,
        "data": data,
    }


class BaseAPI:
    @staticmethod
    def get_all_tours(request=None):
        glt = GltAPI.get_tours(request)
        popular = GltAPI.get_popular_products(request)
        blogs = GltAPI.get_blogs(request)
        reels = GltAPI.get_reels(request)
        formatted_glt = formate_all_products_glt(glt, request)
        formatted_popular_products = formate_all_products_glt(popular, request)

        data = {
            "formatted_glt": formatted_glt,
        }

        return {
            "tours": format_tour_response(data),
            "popular_products": formatted_popular_products,
            "blogs": blogs,
            "reels": reels,
        }

    @staticmethod
    def get_filter_tours(
        request=None,
    ):
        # cache_key = f"all-filter2-{category}"
        # cached_data = cache.get(cache_key)

        # if cached_data is not None:
        # return format_filter_tour_response(
        #     cached_data,
        #     sort,
        #     page,
        #     search,
        #     category,
        # )

        glt = GltAPI.get_tours(request)
        formatted_glt = formate_all_products_glt(glt, request)

        data = {
            "formatted_glt": formatted_glt,
        }
        # cache.set(cache_key, data, 60 * 15)

        return format_filter_tour_response(data, request)

    @staticmethod
    def get_tour_detail(api_type, id, request=None):
        data = {}

        if api_type.upper() == "G":
            data = GltAPI.get_tour_detail(id, request=request)

        return format_tour_detail_response(data, api_type, request=request, id=id)

    @staticmethod
    def check_availability(api_type, id, data=None, currency_type="USD"):
        if api_type.upper() == "G":
            data = GltAPI.check_availability(api_type, id, data, currency_type)
        return format_tour_detail_response(data)

    @staticmethod
    def create_booking(api_type, data=None, request=None):
        result = {}

        if api_type.upper() == "G":
            result = GltAPI.create_booking(data=data, request=request)

        return format_tour_detail_response(result)

    @staticmethod
    def get_detail_booking(api_type, booking_id=None):
        data = {}

        if api_type.upper() == "G":
            data = GltAPI.get_detail_booking(booking_id)

        return format_tour_detail_response(data)

    @staticmethod
    def update_detail_booking(api_type, booking_id=None):
        data = {}

        if api_type.upper() == "G":
            data = GltAPI.update_detail_booking(booking_id)

        return format_tour_detail_response(data)

    @staticmethod
    def edit_booking(data, request=None):
        data = GltAPI.edit_booking(data=data, request=request)
        return format_tour_detail_response(data)

    @staticmethod
    def update_participants(data):
        data = GltAPI.update_participants(data=data)
        return format_tour_detail_response(data)
