"""One-off test: can GitHub's servers read PriceCharting / SportsCardsPro card pages?
Reads 25 card pages from each site plus one set page each, 3 s apart.
Reports HTTP status, Cloudflare challenge headers and whether the sales tables parse.
Stops a site at its first 403/429 or challenge (never retries around one). Writes nothing to the site data."""
import json, random, re, sys, time, urllib.request, urllib.error
random.seed(1)
def hrefs(files):
    out = []
    for f in files:
        d = json.load(open(f)); cards = d['cards'] if isinstance(d, dict) else d
        out += [c['href'] for c in cards if c.get('href')]
    return out
SITES = {
  'www.pricecharting.com': (hrefs(['data-0.json','data-2.json','op.json','pkjp.json']), '/console/pokemon-surging-sparks'),
  'www.sportscardspro.com': (hrefs(['fb.json','bb.json','bk.json']), None),
}
UA = 'Mozilla/5.0 (compatible; grading-picks-refresh-test/1.0; +https://grading.wackymclovin.com)'
rows = []
for host, (hs, setpage) in SITES.items():
    pick = random.sample(hs, 25)
    if setpage is None:
        setpage = '/console/' + pick[0].split('/')[2]
    for path in [setpage] + pick:
        url = 'https://' + host + path
        r = {'url': url}
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html'})
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read().decode('utf-8', 'replace'); r['status'] = resp.status
                r['cf'] = resp.headers.get('cf-mitigated')
        except urllib.error.HTTPError as e:
            r['status'] = e.code; r['cf'] = e.headers.get('cf-mitigated'); body = ''
        except Exception as e:
            r['status'] = 'ERR ' + type(e).__name__; r['cf'] = None; body = ''
        r['bytes'] = len(body)
        r['sales_tables'] = len(re.findall(r'completed-auctions-', body))
        r['psa10_table'] = 'completed-auctions-manual-only' in body
        rows.append(r); print(json.dumps(r), flush=True)
        if r['status'] in (403, 429) or r['cf']:
            print('STOP', host, 'blocked or challenged; not retrying', flush=True); break
        time.sleep(3)
ok = [r for r in rows if r['status'] == 200 and r['sales_tables']]
summ = {h: {'tried': sum(1 for r in rows if h in r['url']),
            'ok_with_sales': sum(1 for r in ok if h in r['url']),
            'statuses': sorted({str(r['status']) for r in rows if h in r['url']})} for h in SITES}
print('SUMMARY', json.dumps(summ))
with open('cloud_test_result.json', 'w') as f: json.dump({'summary': summ, 'rows': rows}, f, indent=1)
