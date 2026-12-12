from django.urls import path
from .views import (
    DashboardAPIView, MaterialListCreateAPIView, MaterialDetailAPIView,
    CustomerListCreateAPIView, CustomerDetailAPIView, QuotationListCreateAPIView,
    QuotationDetailAPIView, QuotationPDFAPIView,index,
)

urlpatterns = [
    path("dashboard/", DashboardAPIView.as_view(), name="dashboard"),
    path("materials/", MaterialListCreateAPIView.as_view(), name="materials"),
    path("materials/<int:pk>/", MaterialDetailAPIView.as_view(), name="material-detail"),
    path("customers/", CustomerListCreateAPIView.as_view(), name="customers"),
    path("customers/<int:pk>/", CustomerDetailAPIView.as_view(), name="customer-detail"),
    path("quotations/", QuotationListCreateAPIView.as_view(), name="quotations"),
    path("quotations/<int:pk>/", QuotationDetailAPIView.as_view(), name="quotation-detail"),
    path("quotations/<int:pk>/pdf/", QuotationPDFAPIView.as_view(), name="quotation-pdf"),
    path('',index,name='index'),
]
