from django.db.models import Q, Count
from django.shortcuts import get_object_or_404
from django.views.generic import ListView, DetailView

from .models import Product, Category, Flavor


class ProductListView(ListView):
    model = Product
    template_name = "products/product_list.html"
    context_object_name = "products"
    paginate_by = 12

    def get_category(self):
        slug = self.kwargs.get("category_slug")
        if slug:
            return get_object_or_404(
                Category,
                slug=slug,
                is_active=True,
            )
        return None

    def get_queryset(self):
        qs = (
            Product.objects.filter(is_active=True)
            .select_related("category")
            .prefetch_related("flavors")
        )

        self.category = self.get_category()

        # Category filter
        if self.category:
            qs = qs.filter(category=self.category)

        # Search
        search_query = self.request.GET.get("q", "").strip()

        if search_query:
            qs = qs.filter(
                Q(name__icontains=search_query)
                | Q(name_en__icontains=search_query)
                | Q(brand__icontains=search_query)
                | Q(sku__icontains=search_query)
            )

        # Brand filter
        self.current_brand = self.request.GET.get("brand", "").strip()

        if self.current_brand:
            qs = qs.filter(brand=self.current_brand)

        # Multiple flavor filters
        self.current_flavors = self.request.GET.getlist("flavor")

        valid_flavor_ids = [
            int(flavor_id)
            for flavor_id in self.current_flavors
            if flavor_id.isdigit()
        ]

        self.current_flavors = [str(pk) for pk in valid_flavor_ids]

        if valid_flavor_ids:
            qs = qs.filter(
                flavors__id__in=valid_flavor_ids,
                flavors__is_active=True,
            )

        # Stock filter
        self.in_stock = self.request.GET.get("in_stock", "")

        if self.in_stock == "1":
            qs = qs.filter(is_in_stock=True)

        # Minimum price
        self.price_min = self.request.GET.get("price_min", "").strip()

        if self.price_min.isdigit():
            qs = qs.filter(final_price__gte=int(self.price_min))

        # Maximum price
        self.price_max = self.request.GET.get("price_max", "").strip()

        if self.price_max.isdigit():
            qs = qs.filter(final_price__lte=int(self.price_max))

        # Sorting
        self.current_sort = self.request.GET.get("sort", "newest")

        sort_options = {
            "newest": "-created_at",
            "featured": "-is_featured",
            "price_asc": "price",
            "price_desc": "-price",
            "name": "name",
        }

        ordering = sort_options.get(
            self.current_sort,
            "-created_at",
        )

        return qs.order_by(ordering, "-id").distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        request = self.request

        context["current_category"] = self.category
        context["search_query"] = request.GET.get("q", "").strip()
        context["current_brand"] = self.current_brand
        context["current_flavors"] = self.current_flavors

        context["in_stock"] = self.in_stock
        context["price_min"] = self.price_min
        context["price_max"] = self.price_max
        context["current_sort"] = self.current_sort

        # Active categories
        context["categories"] = (
            Category.objects.filter(is_active=True)
            .annotate(
                product_count=Count(
                    "products",
                    filter=Q(products__is_active=True),
                    distinct=True,
                )
            )
            .order_by("name")
        )

        # Available brands
        context["brands"] = (
            Product.objects.filter(is_active=True)
            .exclude(brand__isnull=True)
            .exclude(brand="")
            .values("brand")
            .annotate(count=Count("id"))
            .order_by("brand")
        )

        # Active flavors used by active products
        context["flavors"] = (
            Flavor.objects.filter(
                is_active=True,
                products__is_active=True,
            )
            .distinct()
            .order_by("name")
        )

        # Total active products
        context["total_active_products"] = (
            Product.objects.filter(is_active=True).count()
        )

        # Active filter labels
        active_filters = []

        if self.current_brand:
            active_filters.append({
                "label": self.current_brand,
            })

        if self.current_flavors:
            selected_flavors = Flavor.objects.filter(
                pk__in=self.current_flavors
            )

            for flavor in selected_flavors:
                active_filters.append({
                    "label": flavor.name,
                })

        if self.in_stock == "1":
            active_filters.append({
                "label": "فقط موجود در انبار",
            })

        if self.price_min:
            active_filters.append({
                "label": f"حداقل قیمت: {self.price_min}",
            })

        if self.price_max:
            active_filters.append({
                "label": f"حداکثر قیمت: {self.price_max}",
            })

        if context["search_query"]:
            active_filters.append({
                "label": f"جستجو: {context['search_query']}",
            })

        context["active_filters"] = active_filters

        # Preserve query parameters for pagination
        query_params = request.GET.copy()
        query_params.pop("page", None)

        context["querystring"] = query_params.urlencode()

        return context


class ProductDetailView(DetailView):
    model = Product
    template_name = "products/product_detail.html"
    context_object_name = "product"

    def get_queryset(self):
        return (
            Product.objects.filter(is_active=True)
            .select_related("category")
            .prefetch_related("flavors", "images")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        product = self.object

        # Related products
        context["related_products"] = (
            Product.objects.filter(
                is_active=True,
                category=product.category,
            )
            .exclude(pk=product.pk)
            .select_related("category")
            .prefetch_related("flavors", "images")
            .order_by("-is_featured", "-created_at")[:8]
        )

        # Active categories
        context["categories"] = (
            Category.objects.filter(is_active=True)
            .order_by("name")
        )

        return context
