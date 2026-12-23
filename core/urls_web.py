from django.urls import path
from .views import AccueilView, RepriseView

urlpatterns = [
    path('', AccueilView.as_view(), name='web-accueil'),
    path('revendre/', RepriseView.as_view(), name='web-reprise'),
]
