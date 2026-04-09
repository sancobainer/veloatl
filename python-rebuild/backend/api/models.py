from django.db import models


class Issue(models.Model):
    CATEGORY_CHOICES = [
        ('bike_lane',     'Bike Lane'),
        ('pothole',       'Pothole'),
        ('pedestrian',    'Pedestrian'),
        ('signage',       'Signage'),
        ('visibility',    'Visibility'),
        ('traffic_light', 'Traffic Light'),
        ('other',         'Other'),
    ]
    SOURCE_CHOICES = [
        ('seeclickfix', 'SeeClickFix / 311'),
        ('reddit',      'Reddit'),
        ('community',   'Community'),
    ]

    source       = models.CharField(max_length=50, choices=SOURCE_CHOICES)
    external_id  = models.CharField(max_length=200, null=True, blank=True, unique=True)
    external_url = models.URLField(null=True, blank=True)
    title        = models.CharField(max_length=500)
    description  = models.TextField(null=True, blank=True)
    category     = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='other')
    lat          = models.FloatField()
    lng          = models.FloatField()
    vote_count   = models.IntegerField(default=0)
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-vote_count', '-created_at']

    def __str__(self):
        return f"[{self.category}] {self.title[:60]}"


class Vote(models.Model):
    issue      = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='votes')
    device_id  = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('issue', 'device_id')


class CuratedRoute(models.Model):
    route_id           = models.CharField(max_length=100, unique=True)
    name               = models.CharField(max_length=200)
    description        = models.TextField()
    coordinates        = models.JSONField()          # [[lng, lat], ...]
    distance_mi        = models.FloatField()
    elevation_gain_ft  = models.IntegerField(default=0)
    estimated_time_min = models.IntegerField()
    surface            = models.CharField(max_length=50, default='paved')
    fun_score          = models.IntegerField(default=80)
    vibe_tags          = models.JSONField(default=list)
    elevation_profile  = models.JSONField(default=list)

    class Meta:
        ordering = ['-fun_score']

    def __str__(self):
        return self.name
