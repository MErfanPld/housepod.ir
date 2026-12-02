
from django.urls import path
from .views import ProductListView, ProductDetailView

app_name = "products"

urlpatterns = [
    # لیست محصولات
    path(
        "",
        ProductListView.as_view(),
        name="product_list",
    ),

    # محصولات هر دسته‌بندی
    path(
        "category/<str:slug>/",
        ProductListView.as_view(),
        name="product_list_by_category",
    ),

    # جزئیات محصول با اسلاگ فارسی یا انگلیسی
    path(
        "product/<str:slug>/",
        ProductDetailView.as_view(),
        name="product_detail",
    ),
]
