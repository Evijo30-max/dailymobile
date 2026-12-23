from django.urls import path
from .views import CatalogueDetailWebView, CatalogueListWebView, SuggestionsView

urlpatterns = [
    path('catalogue/', CatalogueListWebView.as_view(), name='web-catalogue'),
    path('recherche/suggestions/', SuggestionsView.as_view(), name='web-suggestions'),
    path('produit/<slug:slug>/', CatalogueDetailWebView.as_view(), name='web-produit-detail'),
]
