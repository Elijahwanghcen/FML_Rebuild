import sys,json; sys.path.insert(0,'../../aggregator')
import listing_adapters as LA, listing_adapters_extra as X
exec(compile(open('es_reader.txt').read(),'es','exec'),X.__dict__)
for u in('https://www.oldrowateastwood.com/gainesville/old-row-at-eastwood/student/','https://www.oldrowatansleysway.com/gainesville/old-row-at-ansleys-way/student/','https://www.oldrowon12th.com/gainesville/old-row-on-12th/student/','https://www.oldrowativyhouse.com/gainesville/old-row-at-ivy-house/student/'):
    try:
        r=X.entrata_space_cards(u,{}); print(u[12:30],len(r),[(x['unit_or_floorplan_label'],x['beds'],x['baths'],x['sqft'],x['base_rent'],bool(x['layout_image_url'])) for x in r],r[0]['availability'] if r else '')
    except Exception as e: print(u[12:30],'ERR',repr(e)[:150])
