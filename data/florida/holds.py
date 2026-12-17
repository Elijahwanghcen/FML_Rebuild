"""publish_hold reasons -> resolutions.json. Runs after make_resolutions/geo_adds (rebuild_roster.sh). Buildings whose rent is waiting on Elijah or that publish nothing."""
import json,re,sys
import unpriced as X
D='2026-12-15'
DP={}
WHY={'Holly Heights':'address near-miss open (QUESTIONS 3); layouts only from a locator','Colony 33':'manager Cross Keys Realty publishes rentals only on Zillow; address near-miss open (QUESTIONS 3)','Williamsburg Village Apartments':'own site says no floor plans are set up; no rent anywhere first-party','Skyglass Apartments':'possibly senior housing (Lakeshore Towers), QUESTIONS 4','Fairmont Oaks':'possibly income-restricted, rent only on a locator, QUESTIONS 5',
'Gertner Apartments':'Trimark has no page or rent for it','Residences at Oakview':'calls itself affordable housing, address differs (1515 NW 10th St), QUESTIONS 8','Towne Parc Apartments':'plans sit behind a move-in chooser on a Cloudflare site; recheck by hand','The Carson Apartments':'own site is unpublished (404)','Oak Glade Apartments':'manager Saul Silber has no page for it',
'The Seaboard Apartments':'rent found ($1,199 to $1,299) but the listing card says 814 SE Fifth Ave, QUESTIONS 3','Chelsea Lane Apartments':'rent found ($1,100) at 3555 SW 20th Ave, address near-miss, QUESTIONS 3','Woodland Villas':'rent found (from $1,234) but the site address is 700 SW 62nd Blvd, QUESTIONS 3',
'Magnolia Manor':'no website or first-party rent','The Oasis Apartments':'no website or manager found','Linton Oaks':'no website or manager found','Bailey Village':'individually owned condos, no unit in the feeds','Fairview Apartments':'manager Saul Silber has no page for it','Harbor Cove':'likely income-restricted, QUESTIONS 8',
'Bel Air Apartments':'no website or manager found','Hickory Hills Apartments':'no website or manager found','Tower Oaks Glen Apartments':'no website or manager found','Millhopper Pines':'55+ community by its own site, QUESTIONS 8','Cottages at Depot Park':'fully leased and offered for sale, QUESTIONS 8'}
R403='its own site refuses automated visits (403), so its rents are not read'
WHY.pop('The Carson Apartments',None); WHY.pop('Gertner Apartments',None)
WHY.update({'Park Avenue':R403,'Chelsea Apartments':R403,'Towne Parc Apartments':R403+'; plans also sit behind a move-in chooser','The Mayfair':'the floor plan and availability pages of its own site return 404','The Grande at Gainesville':'no own site; the manager feed (Atrium) lists no unit there today; not searched further yet',
'Asbury Park Apartments':'no own site found yet, only an old locator page','Park 16th Apartments':'searched; listing sites call the address The Retreat, no site of its own found','Hayes House Apartments':'searched; 10 units, only listing sites carry it','Oak Ridge Apartments':'searched; 64 units, no manager or own site found',
'Linton Oaks':'its own site (hollyheightsapartments.com) gives only a building-wide range, $950 to $1,500, and lists no unit','Holly Heights':'address near-miss open (QUESTIONS 3); layouts only from an old locator page',
'Gertner Apartments':'rent found ($1,250) for a one-bedroom house at 1111 SW 4th Ave, roster address 1103, QUESTIONS 3','Cottages at Depot Park':'rent found ($875) at 737 SE 5th Ave, roster address 717, QUESTIONS 3 and 8','Harbor Cove':'income-restricted by its own plan names (50% and 60% AMI), QUESTIONS 8','Residences at Oakview':'own site: affordable housing community, no rent shown; address differs, QUESTIONS 8',
'Treehouse Village Condominiums':'rents appear only on an MLS search page (savvygainesville.com) whose robots.txt blocks AI crawlers','Kensington North Condominiums':'rents appear only on an MLS search page (savvygainesville.com) whose robots.txt blocks AI crawlers','Roberts Stadium Club':'own site shows layouts without rents; rents appear only on an MLS search page (savvygainesville.com) whose robots.txt blocks AI crawlers',
'Grantwood Condominiums':'rent seen only on a Florida-wide portal and one leased unit without a date'})
SLUG={X.slugify(b['canonical_name']):b['canonical_name'] for b in X.R}; HARD=set(WHY)
for f in 'ab':
    for x in json.load(open(f'deep_pass_{f}.json')):
        n=SLUG.get(x['objectID']); 
        if not n: continue
        if x['verdict']=='not_searched': WHY[n]='searched; no first-party rent found'; HARD.discard(n)
        elif n not in HARD and x['verdict'] in('manager_known_no_rent','not_found'): DP[n]=('manager '+re.split(r' [(;]|;|,| per ',x['manager'])[0]+' publishes no rent for it today' if x['manager'] and not x['manager'].startswith('not named') else 'no first-party or manager page with a rent found')
for n,w in {'Magnolia Manor':'manager BHHS Florida Realty; its last unit was for June 2026, none is listed today','Regents Park Condominiums':'association run by AMJ Group; no unit in the manager feeds today',
 'Hickory Hills Apartments':'searched; no page of its own or of a manager found','Tower Oaks Glen Apartments':'searched; only listing sites carry it','Brick House Villas':'searched; only listing sites carry it','Bailey Village':'searched; only single units on brokerage (MLS) pages',
 'Bel Air Apartments':'searched; only listing sites carry it, not confirmed as part of Bel Air/Village West','Williamsburg Village Apartments':'searched; no site of its own, its locator page shows no rent','Asbury Park Apartments':'searched; only listing sites and an old locator page carry it','Deerwood Apartments':'searched; only listing sites carry it'}.items():
    WHY[n]=w; HARD.discard(n)
for n in('Midtown Apartments','Legacy at The Standard','Ufora Gainesville'): WHY.pop(n,None); HARD.discard(n)      # searched 12-15, own sites show layouts
for n in('Legacy at The Standard','Park Avenue','Chelsea Apartments','Towne Parc Apartments','Millhopper Pines','Harbor Cove','Residences at Oakview'): WHY.pop(n,None); DP.pop(n,None); HARD.discard(n)      # Elijah's answers 12-15
for n in('Pointe 23','Villas of Mill Run'): WHY[n]='rent only on a local locator, needs a phone check'; HARD.add(n)      # QUESTIONS 9
for n in('Centerpoint Apartments','Madison Manor Apartments','Southern Pines Apartments'): WHY[n]='no current source'
for n in('Asbury Park Apartments','Madison Manor Apartments'): WHY.pop(n,None); HARD.discard(n)      # 12-16 night 4: first-party rents pinned (Goldelm own page; BHHS rental-division AppFolio feed); hold released. Pointe 23 / Villas of Mill Run stay held.
WHY['Holly Heights']='address near-miss open (QUESTIONS 3); no current source'; HARD.add('Holly Heights')
WHY['Williamsburg Village Apartments']='searched; no site of its own, no current source'
WHY['Fairmont Oaks']='possibly income-restricted, no current source, QUESTIONS 5'; HARD.add('Fairmont Oaks')
for n in('Treehouse Village Condominiums','Grantwood Condominiums','The Grande at Gainesville'): WHY.pop(n,None); HARD.discard(n)      # 12-16: rents now from Dawn Realty's public rental report (Elijah's rule change), not savvygainesville
pr={b['canonical_name'] for b in X.pr}
for b in X.un:
    n=b['canonical_name']; s=X.slugify(n); r=[x for x in X.by.get(s,[]) if not str(x.get('name','')).startswith('(')]
    if not r and n not in WHY: WHY[n]=DP.get(n) or 'no unit listed today in the manager feeds checked; recheck on the next refresh'
J=json.load(open('resolutions.json')); R=J['resolutions']; by={}
for r in R:
    if r['status'] in('KEEP','ADD','REVIEW'): by[r.get('canonical_name') or r['original_name']]=r; r.pop('publish_hold',None)
orig={b['canonical_name']:b for b in X.R}
for n in [n for n in WHY if n not in HARD and n in pr]: WHY.pop(n)
for n in {r['original_name'] for r in R if r['status']=='REJECT_PROPERTY_ROW'}&set(WHY): WHY.pop(n)      # a rejected building needs no hold row
for n,w in WHY.items():
    r=by.get(n)
    if not r: r=dict(original_name=n,status='KEEP',reason='hold only'); R.append(r); by[n]=r
    r['publish_hold']=f'Not displayed yet: {w} (checked {D})'
json.dump(J,open('resolutions.json','w'),indent=1,ensure_ascii=False); json.dump(sorted(WHY),open('held.json','w'),indent=1); print('held',len(WHY),'not in roster',[n for n in WHY if n not in orig])
