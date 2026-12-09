from django.urls import path

from . import api

urlpatterns = [
    path("me/", api.MeView.as_view(), name="me"),
    path("zones/", api.ZoneListView.as_view(), name="zone-list"),
    path("subnets/", api.SubnetListView.as_view(), name="subnet-list"),
    path("subnets/plan/", api.SubnetPlanView.as_view(), name="subnet-plan"),
    path("subnets/<int:pk>/", api.SubnetDetailView.as_view(), name="subnet-detail"),
    path(
        "subnets/<int:pk>/utilization/",
        api.SubnetUtilizationView.as_view(),
        name="subnet-utilization",
    ),
    path("subnets/<int:pk>/allocate/", api.SubnetAllocateView.as_view(), name="subnet-allocate"),
    path("subnets/<int:pk>/reserve/", api.SubnetReserveView.as_view(), name="subnet-reserve"),
    path("subnets/<int:pk>/import/", api.SubnetImportView.as_view(), name="subnet-import"),
    path("ips/", api.IPListView.as_view(), name="ip-list"),
    path("history/", api.HistoryView.as_view(), name="history"),
    path("ips/locate/", api.IPLocateView.as_view(), name="ip-locate"),
    path("ips/<int:pk>/release/", api.IPReleaseView.as_view(), name="ip-release"),
]
