# tournaments/urls.py
from django.urls import path
from . import views

app_name = 'tournaments'

urlpatterns = [
    path('', views.tournament_list, name='home'),
    path('tournament/<int:tournament_id>/', views.tournament_detail, name='tournament_detail'),
    path('players/', views.player_stats, name='player_stats'),
    path('tournament/<int:tournament_id>/playoff/', views.playoff_bracket, name='playoff_bracket'),
]