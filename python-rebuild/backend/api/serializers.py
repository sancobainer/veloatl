from rest_framework import serializers
from .models import Issue, CuratedRoute


class IssueSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Issue
        fields = ['id', 'source', 'external_id', 'external_url', 'title',
                  'description', 'category', 'lat', 'lng', 'vote_count', 'created_at']


class CuratedRouteSerializer(serializers.ModelSerializer):
    class Meta:
        model  = CuratedRoute
        fields = ['id', 'route_id', 'name', 'description', 'coordinates',
                  'distance_mi', 'elevation_gain_ft', 'estimated_time_min',
                  'surface', 'fun_score', 'vibe_tags', 'elevation_profile']
