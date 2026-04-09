"""
python manage.py fetch_civic_data
Pulls issues from SeeClickFix (Atlanta 311) and Reddit r/atlanta.
Idempotent — skips issues already stored via external_id.
"""
import re
import time
import requests
from django.core.management.base import BaseCommand
from api.models import Issue

ATLANTA_BBOX = (33.65, -84.55, 33.89, -84.28)

CATEGORY_KEYWORDS = {
    'bike_lane':     ['bike lane', 'bicycle lane', 'cycling lane'],
    'pothole':       ['pothole', 'cracked road', 'broken pavement'],
    'pedestrian':    ['sidewalk', 'crosswalk', 'pedestrian', 'walkway'],
    'visibility':    ['street light', 'dark street', 'light out'],
    'traffic_light': ['traffic light', 'signal', 'light timing'],
    'signage':       ['sign', 'lane marking', 'street sign'],
}

SCF_MAP = {
    'pothole': 'pothole', 'bike lane': 'bike_lane', 'sidewalk': 'pedestrian',
    'street light': 'visibility', 'traffic signal': 'traffic_light',
    'crosswalk': 'pedestrian', 'sign': 'signage',
}

STREET_RE = re.compile(
    r'\b([\w\s]+ (?:st|ave|blvd|rd|dr|ln|way|pkwy|hwy|pl|ct|terr?|trail)\b[\s,.]?'
    r'\s*(?:nw|ne|sw|se)?)', re.IGNORECASE
)


def guess_category(text):
    t = text.lower()
    for cat, kws in CATEGORY_KEYWORDS.items():
        if any(k in t for k in kws):
            return cat
    return 'other'


def geocode(street):
    try:
        r = requests.get('https://nominatim.openstreetmap.org/search',
                         params={'q': f'{street}, Atlanta, GA', 'format': 'json', 'limit': 1},
                         headers={'User-Agent': 'VeloAtl/1.0'}, timeout=10)
        data = r.json()
        if data:
            return float(data[0]['lat']), float(data[0]['lon'])
    except Exception:
        pass
    return None


class Command(BaseCommand):
    help = 'Fetch civic issues from SeeClickFix and Reddit'

    def add_arguments(self, parser):
        parser.add_argument('--sources', nargs='+', default=['seeclickfix', 'reddit'])
        parser.add_argument('--limit', type=int, default=50)

    def handle(self, *args, **options):
        if 'seeclickfix' in options['sources']:
            self.stdout.write('Fetching SeeClickFix...')
            self._fetch_scf(options['limit'])
        if 'reddit' in options['sources']:
            self.stdout.write('Fetching Reddit...')
            self._fetch_reddit(min(options['limit'] // 4, 20))
        self.stdout.write(self.style.SUCCESS(f'Done. Total: {Issue.objects.count()} issues'))

    def _fetch_scf(self, limit):
        created = skipped = page = 0
        per_page = 100  # SeeClickFix hard max per page

        while created + skipped < limit:
            page += 1
            try:
                r = requests.get(
                    'https://seeclickfix.com/api/v2/issues',
                    params={'place_url': 'atlanta', 'per_page': per_page,
                            'status': 'open', 'page': page},
                    timeout=15,
                )
                r.raise_for_status()
                items = r.json().get('issues', [])
            except Exception as e:
                self.stderr.write(f'SeeClickFix error (page {page}): {e}')
                break

            if not items:
                break

            for item in items:
                if created + skipped >= limit:
                    break
                if not item.get('lat') or not item.get('lng'):
                    continue
                ext_id = f'scf_{item["id"]}'
                if Issue.objects.filter(external_id=ext_id).exists():
                    skipped += 1
                    continue
                summary  = item.get('summary', '')
                category = next((cat for kw, cat in SCF_MAP.items() if kw in summary.lower()), 'other')
                Issue.objects.create(
                    source='seeclickfix', external_id=ext_id,
                    external_url=item.get('html_url'),
                    title=summary[:500], description=item.get('description', '')[:2000],
                    category=category,
                    lat=float(item['lat']), lng=float(item['lng']),
                    vote_count=item.get('rating', 0),
                )
                created += 1

            self.stdout.write(f'  page {page}: {len(items)} fetched ({created} new)')
            time.sleep(0.5)

            if len(items) < per_page:
                break  # last page

        self.stdout.write(f'  SeeClickFix: {created} created, {skipped} skipped')

    def _fetch_reddit(self, limit):
        query = 'pothole OR "bike lane" OR sidewalk OR "street light" OR crosswalk'
        try:
            r = requests.get('https://www.reddit.com/r/atlanta+bikeatlanta/search.json',
                             params={'q': query, 'sort': 'new', 'limit': limit, 't': 'month', 'restrict_sr': 1},
                             headers={'User-Agent': 'VeloAtl/1.0'}, timeout=15)
            r.raise_for_status()
            posts = r.json().get('data', {}).get('children', [])
        except Exception as e:
            self.stderr.write(f'Reddit error: {e}'); return

        created = skipped = 0
        for post in posts:
            d = post['data']
            ext_id = f'reddit_{d["id"]}'
            if Issue.objects.filter(external_id=ext_id).exists():
                skipped += 1; continue

            text = f'{d.get("title","")} {d.get("selftext","")}'
            streets = list(dict.fromkeys(m.strip() for m in STREET_RE.findall(text)))
            if not streets:
                continue

            coords = geocode(streets[0])
            if not coords:
                continue
            time.sleep(1.1)

            lat, lng = coords
            if not (ATLANTA_BBOX[0] <= lat <= ATLANTA_BBOX[2] and ATLANTA_BBOX[1] <= lng <= ATLANTA_BBOX[3]):
                continue

            Issue.objects.create(
                source='reddit', external_id=ext_id,
                external_url=f'https://reddit.com{d["permalink"]}',
                title=d['title'][:500], description=d.get('selftext', '')[:2000],
                category=guess_category(text),
                lat=lat, lng=lng, vote_count=d.get('score', 0),
            )
            created += 1
            self.stdout.write(f'  + {d["title"][:70]}')

        self.stdout.write(f'  Reddit: {created} created, {skipped} skipped')
