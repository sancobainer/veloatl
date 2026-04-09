from django.urls import path
from . import views

urlpatterns = [
    path('issues/',                              views.issues_list,        name='issues-list'),
    path('issues/<int:pk>/vote/',               views.vote_on_issue,      name='vote-on-issue'),
    path('votes/mine/',                          views.my_votes,           name='my-votes'),
    path('routes/',                              views.routes_list,        name='routes-list'),
    path('stats/',                               views.stats,              name='stats'),
    path('strava-tiles/<int:z>/<int:x>/<int:y>/', views.strava_tile_proxy, name='strava-tiles'),
]
