import sys; sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
import refresh_listings, listing_adapters_extra as X
for p in('the-view-on-collins-apartments-lansing-mi/p_22326','campus-village-e-lansing-east-lansing-mi/p_15734','skyvue-lansing-mi/p_15717'):
    r=X.HX.EXTRACTORS['greystar_page']('https://www.greystar.com/'+p,{}); print(p,len(r))
    for x in r[:30]: print('  ',x['unit_or_floorplan_label'],x['beds'],x['baths'],x['sqft'],x['base_rent'],x['availability'][:60],(x.get('image_url') or '')[-40:])
