import requests as http_requests
from django.db import IntegrityError
from django.http import HttpResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Issue, Vote, CuratedRoute
from .serializers import IssueSerializer, CuratedRouteSerializer


# Paste your Strava CloudFront cookies here to enable the heatmap.
# Get them from browser DevTools while logged into https://www.strava.com/heatmap
# They expire every ~7 days and must be refreshed manually.
STRAVA_COOKIES = {
    # 'CloudFront-Key-Pair-Id=; Max-Age=-1; Domain=.strava.com; Path=/; HttpOnly; Secure; SameSite=Lax',
    # 'CloudFront-Policy=; Max-Age=-1; Domain=.strava.com; Path=/; HttpOnly; Secure; SameSite=Lax',
    # 'CloudFront-Signature=; Max-Age=-1; Domain=.strava.com; Path=/; HttpOnly; Secure; SameSite=Lax',
}

# 1×1 transparent PNG returned when Strava tiles are unavailable
_TRANSPARENT_PNG = (
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
    b'\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01'
    b'\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
)


def strava_tile_proxy(request, z, x, y):
    """
    Server-side proxy for Strava heatmap tiles.
    - With STRAVA_COOKIES configured: fetches real heatmap tiles.
    - Without cookies: returns a transparent tile (no map errors).
    """
    if not STRAVA_COOKIES:
        # Auth not configured — return transparent tile silently
        resp = HttpResponse(_TRANSPARENT_PNG, content_type='image/png')
        resp['Cache-Control'] = 'public, max-age=300'
        return resp

    url = f"https://heatmap-external-a.strava.com/tiles-auth/cycling/hot/{z}/{x}/{y}.png"
    try:
        r = http_requests.get(url, timeout=8, cookies=STRAVA_COOKIES, headers={
            'User-Agent': 'Mozilla/5.0 (compatible; VeloAtl/1.0)',
            'Referer': 'https://www.strava.com/',
        })
        if r.status_code == 200:
            resp = HttpResponse(r.content, content_type='image/png')
            resp['Cache-Control'] = 'public, max-age=86400'
            return resp
        # Auth expired or invalid — return transparent tile
        resp = HttpResponse(_TRANSPARENT_PNG, content_type='image/png')
        resp['Cache-Control'] = 'no-cache'
        return resp
    except Exception:
        resp = HttpResponse(_TRANSPARENT_PNG, content_type='image/png')
        resp['Cache-Control'] = 'no-cache'
        return resp


@api_view(['GET'])
def issues_list(request):
    qs = Issue.objects.all()
    category = request.query_params.get('category')
    if category and category != 'all':
        qs = qs.filter(category=category)
    return Response(IssueSerializer(qs, many=True).data)


@api_view(['POST'])
def vote_on_issue(request, pk):
    device_id = request.data.get('device_id', '').strip()
    if not device_id:
        return Response({'error': 'device_id required'}, status=400)
    try:
        issue = Issue.objects.get(pk=pk)
    except Issue.DoesNotExist:
        return Response({'error': 'Not found'}, status=404)
    try:
        Vote.objects.create(issue=issue, device_id=device_id)
        issue.vote_count += 1
        issue.save(update_fields=['vote_count'])
        return Response({'voted': True, 'vote_count': issue.vote_count})
    except IntegrityError:
        return Response({'voted': False, 'already_voted': True, 'vote_count': issue.vote_count})


@api_view(['GET'])
def my_votes(request):
    device_id = request.query_params.get('device_id', '')
    ids = list(Vote.objects.filter(device_id=device_id).values_list('issue_id', flat=True))
    return Response({'voted_issue_ids': ids})


@api_view(['GET'])
def routes_list(request):
    routes = CuratedRoute.objects.all()
    return Response(CuratedRouteSerializer(routes, many=True).data)


@api_view(['GET'])
def stats(request):
    from django.db.models import Count
    return Response({
        'total_issues': Issue.objects.count(),
        'total_votes':  Vote.objects.count(),
        'by_category': {
            r['category']: r['count']
            for r in Issue.objects.values('category').annotate(count=Count('id'))
        },
        'top_voted': IssueSerializer(
            Issue.objects.order_by('-vote_count')[:5], many=True
        ).data,
    })
