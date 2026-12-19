import os, json, time, threading
from datetime import datetime, date
from zoneinfo import ZoneInfo
from pathlib import Path
import requests
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
API_BASE = 'https://v3.football.api-sports.io'
TZ = os.getenv('APP_TIMEZONE', 'Europe/Vienna')
API_KEY = os.getenv('API_FOOTBALL_KEY', '').strip()
CACHE_FILE = Path('scan_cache.json')
lock = threading.Lock()


def api_get(endpoint, params=None):
    if not API_KEY:
        raise RuntimeError('API ključ nije podešen. Unesi ga u .env fajl kao API_FOOTBALL_KEY.')
    r = requests.get(f'{API_BASE}/{endpoint}', params=params or {}, headers={'x-apisports-key': API_KEY}, timeout=30)
    r.raise_for_status()
    payload = r.json()
    errors = payload.get('errors')
    if errors:
        raise RuntimeError(f'API greška: {errors}')
    return payload


def finished(f):
    return (f.get('fixture', {}).get('status', {}).get('short') or '') in {'FT', 'AET', 'PEN'}


def team_stats(team_id):
    payload = api_get('fixtures', {'team': team_id, 'last': 10, 'timezone': TZ})
    games = [x for x in payload.get('response', []) if finished(x)]
    games.sort(key=lambda x: x.get('fixture', {}).get('timestamp', 0), reverse=True)
    games = games[:10]
    fts = cs = gg = 0
    rows = []
    for item in games:
        teams, goals = item.get('teams', {}), item.get('goals', {})
        home_id = (teams.get('home') or {}).get('id')
        is_home = home_id == team_id
        gf = goals.get('home') if is_home else goals.get('away')
        ga = goals.get('away') if is_home else goals.get('home')
        if gf is None or ga is None:
            continue
        if gf == 0: fts += 1
        if ga == 0: cs += 1
        if gf > 0 and ga > 0: gg += 1
        rows.append({
            'date': (item.get('fixture', {}).get('date') or '')[:10],
            'opponent': ((teams.get('away') if is_home else teams.get('home')) or {}).get('name', 'Nepoznato'),
            'score': f'{goals.get("home", "-")} : {goals.get("away", "-")}',
            'venue': 'Domaćin' if is_home else 'Gost'
        })
    return {'played': len(rows), 'fts': fts, 'cs': cs, 'gg': gg, 'games': rows}


def perform_scan(scan_date=None):
    with lock:
        target = scan_date or datetime.now(ZoneInfo(TZ)).date().isoformat()
        fixture_payload = api_get('fixtures', {'date': target, 'timezone': TZ})
        upcoming = []
        for item in fixture_payload.get('response', []):
            status = (item.get('fixture', {}).get('status', {}).get('short') or '')
            if status in {'NS', 'TBD', 'PST'}:
                upcoming.append(item)
        teams = {}
        for item in upcoming:
            for side in ('home', 'away'):
                t = item.get('teams', {}).get(side) or {}
                if t.get('id'):
                    teams[t['id']] = t.get('name', f'Team {t["id"]}')
        # The free plan has a daily request limit. Reserve one call for today's fixtures
        # and cap team-history calls conservatively to avoid exhausting the allowance.
        max_team_calls = int(os.getenv('MAX_TEAM_CALLS_PER_SCAN', '85'))
        results, errors = [], []
        used = 1
        for team_id, team_name in list(teams.items())[:max_team_calls]:
            try:
                stats = team_stats(team_id)
                used += 1
                if stats['played'] >= 10 and stats['fts'] >= 2 and stats['cs'] >= 2 and stats['gg'] >= 2:
                    fixtures_today = []
                    for f in upcoming:
                        h, a = f.get('teams', {}).get('home', {}), f.get('teams', {}).get('away', {})
                        if team_id in (h.get('id'), a.get('id')):
                            fixtures_today.append({
                                'time': (f.get('fixture', {}).get('date') or '')[11:16],
                                'home': h.get('name', ''), 'away': a.get('name', ''),
                                'league': (f.get('league') or {}).get('name', '')
                            })
                    results.append({'id': team_id, 'name': team_name, **stats, 'today': fixtures_today})
            except Exception as e:
                errors.append(f'{team_name}: {e}')
        results.sort(key=lambda x: (x['fts'] + x['cs'] + x['gg']), reverse=True)
        report = {
            'date': target, 'created_at': datetime.now(ZoneInfo(TZ)).isoformat(),
            'fixtures_count': len(upcoming), 'teams_found': len(teams),
            'teams_checked': min(len(teams), max_team_calls), 'requests_estimate': used,
            'truncated': len(teams) > max_team_calls, 'results': results, 'errors': errors[:10]
        }
        CACHE_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        return report


@app.route('/')
def index():
    return render_template('index.html', timezone=TZ)

@app.route('/api/status')
def status():
    return jsonify({'configured': bool(API_KEY), 'timezone': TZ, 'cache_exists': CACHE_FILE.exists()})

@app.route('/api/scan', methods=['POST'])
def scan():
    body = request.get_json(silent=True) or {}
    target = body.get('date') or datetime.now(ZoneInfo(TZ)).date().isoformat()
    try:
        return jsonify(perform_scan(target))
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/latest')
def latest():
    if not CACHE_FILE.exists():
        return jsonify({'error': 'Još nema izveštaja. Pokreni prvo skeniranje.'}), 404
    return jsonify(json.loads(CACHE_FILE.read_text(encoding='utf-8')))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '5000')), debug=False)
