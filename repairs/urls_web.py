from django.urls import path
from .views_web import DemandeReparationWebView, SuiviReparationWebView

urlpatterns = [
    path('reparation/', DemandeReparationWebView.as_view(), name='web-demande-reparation'),
    path('reparation/suivi/', SuiviReparationWebView.as_view(), name='web-suivi-reparation'),
]
