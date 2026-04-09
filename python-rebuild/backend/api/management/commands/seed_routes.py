from django.core.management.base import BaseCommand
from api.models import CuratedRoute

ROUTES = [
    {'route_id':'beltline-eastside','name':'BeltLine Eastside Cruise',
     'description':'The classic — paved, flat, tree-lined from Inman Park to Piedmont Park.',
     'coordinates':[[-84.3643,33.7490],[-84.3650,33.7530],[-84.3660,33.7570],[-84.3672,33.7610],[-84.3685,33.7650],[-84.3700,33.7690],[-84.3718,33.7720],[-84.3740,33.7748],[-84.3765,33.7768],[-84.3792,33.7780],[-84.3820,33.7785]],
     'distance_mi':4.8,'elevation_gain_ft':45,'estimated_time_min':22,'surface':'paved','fun_score':95,
     'vibe_tags':['🌳 Shaded','🚲 Protected Lane','🏘 Neighborhood Gems'],
     'elevation_profile':[740,742,738,735,733,736,740,745,748,750]},
    {'route_id':'candler-freedom','name':'Candler Park → Little Five Points',
     'description':'Residential backstreets through one of Atlanta\'s most eclectic neighborhoods.',
     'coordinates':[[-84.3470,33.7568],[-84.3490,33.7545],[-84.3510,33.7520],[-84.3530,33.7500],[-84.3555,33.7485],[-84.3580,33.7475],[-84.3610,33.7468],[-84.3635,33.7462],[-84.3643,33.7490]],
     'distance_mi':3.2,'elevation_gain_ft':80,'estimated_time_min':18,'surface':'paved','fun_score':90,
     'vibe_tags':['🏘 Neighborhood Gems','🌳 Shaded','🛤 Quiet Streets'],
     'elevation_profile':[880,875,860,845,838,840,850,855,860,865]},
    {'route_id':'grant-park-loop','name':'Grant Park & Oakland Cemetery Loop',
     'description':'Peaceful loop through Atlanta\'s oldest park and historic cemetery.',
     'coordinates':[[-84.3720,33.7350],[-84.3700,33.7370],[-84.3680,33.7390],[-84.3665,33.7415],[-84.3658,33.7440],[-84.3660,33.7465],[-84.3672,33.7488],[-84.3690,33.7502],[-84.3710,33.7510],[-84.3730,33.7505],[-84.3745,33.7490],[-84.3750,33.7470],[-84.3745,33.7448],[-84.3735,33.7428],[-84.3720,33.7350]],
     'distance_mi':5.1,'elevation_gain_ft':110,'estimated_time_min':25,'surface':'mixed','fun_score':88,
     'vibe_tags':['🌳 Shaded','🏘 Neighborhood Gems','🛤 Greenway'],
     'elevation_profile':[860,855,850,848,852,858,865,870,868,860]},
    {'route_id':'proctor-creek','name':'Proctor Creek Greenway',
     'description':'West Atlanta\'s hidden gem. Creek views, herons, complete separation from traffic.',
     'coordinates':[[-84.4500,33.7650],[-84.4450,33.7640],[-84.4400,33.7630],[-84.4350,33.7615],[-84.4300,33.7595],[-84.4250,33.7570],[-84.4200,33.7545],[-84.4155,33.7520],[-84.4120,33.7490]],
     'distance_mi':4.0,'elevation_gain_ft':35,'estimated_time_min':20,'surface':'paved','fun_score':93,
     'vibe_tags':['🌳 Shaded','🛤 Greenway','🚲 Protected Lane'],
     'elevation_profile':[900,895,890,885,882,880,878,878,880,882]},
    {'route_id':'path400','name':'PATH400 — Buckhead Backroads',
     'description':'Paved greenway slicing through Buckhead, away from Peachtree traffic.',
     'coordinates':[[-84.3820,33.7785],[-84.3818,33.7840],[-84.3815,33.7900],[-84.3812,33.7960],[-84.3810,33.8020],[-84.3808,33.8080]],
     'distance_mi':3.8,'elevation_gain_ft':60,'estimated_time_min':20,'surface':'paved','fun_score':85,
     'vibe_tags':['🚲 Protected Lane','🌳 Shaded','🛤 Greenway'],
     'elevation_profile':[900,905,910,915,918,920,922,925,927,930]},
]


class Command(BaseCommand):
    help = 'Seed curated bike routes'

    def handle(self, *args, **options):
        created = skipped = 0
        for r in ROUTES:
            if CuratedRoute.objects.filter(route_id=r['route_id']).exists():
                skipped += 1; continue
            CuratedRoute.objects.create(**r)
            created += 1
        self.stdout.write(self.style.SUCCESS(f'Routes: {created} created, {skipped} skipped'))
