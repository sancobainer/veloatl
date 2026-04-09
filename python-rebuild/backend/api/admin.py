from django.contrib import admin
from .models import Issue, Vote, CuratedRoute


@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    list_display  = ['title', 'category', 'source', 'vote_count', 'created_at']
    list_filter   = ['category', 'source']
    search_fields = ['title']
    ordering      = ['-vote_count']


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ['issue', 'device_id', 'created_at']


@admin.register(CuratedRoute)
class CuratedRouteAdmin(admin.ModelAdmin):
    list_display = ['name', 'distance_mi', 'fun_score']
