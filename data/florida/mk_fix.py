"""Corrections after the first refresh: shared portals split per building, rent basis per row, deposit-as-rent."""
import json
C={p['property_name']:p for p in json.load(open('listing_config.json'))['properties']}
H=r'(?P<beds>\d|Studio)(?: Bedrooms?| Apartment)?(?:, (?P<baths>[\d.]+) Bath(?:room)?s?)?'
def circa(n,loc,extra=()):
    pr=[{'pattern':H+r' (?:(?!Location:|\$).){0,110}\$(?P<price>[\d,]+)/month \(\$[\d,]+/bedroom\) Location: '+loc,'label':'{beds} Bed {baths} Bath'}]+list(extra)
    pr.append({'pattern':H+r' (?:Sold Out|Full) for Fall 2027 Location: '+loc,'label':'{beds} Bed {baths} Bath','note':'sold out for Fall 2027'})
    return {'name':n,'backend':'text_rows','url':'https://circaproperties.com/floorplans/','params':{'fetch':'auto','need':'Location: ','patterns':pr,'basis_unit_match':'.'},'note':'One Circa page for seven buildings, split by its Location line; price is for the whole apartment'}
P=[circa('Centro','CENTRO'),circa('Stadium Central','STADIUM CENTRAL'),circa('The Quad','THE QUAD'),circa('Gator Park','GATOR PARK'),circa('The Craftsman','THE CRAFTSMAN'),
 circa('Looking Glass','LOOKING GLASS',[{'pattern':H+r' (?:(?!Location:).){0,200}Premier: \$(?P<price>[\d,]+)/month \(\$[\d,]+/bedroom\) Location: LOOKING GLASS','label':'{beds} Bed {baths} Bath Premier'}]),
 circa('Gator View','GATOR VIEW',[{'pattern':H+r' (?:(?!Location:|\$).){0,60}Without Washer/Dryer: \$(?P<price>[\d,]+)/month','label':'{beds} Bed {baths} Bath without washer/dryer'},{'pattern':H+r' (?:(?!Location:).){0,110}Including Washer/Dryer: \$(?P<price>[\d,]+)/month','label':'{beds} Bed {baths} Bath with washer/dryer'}])]
WU=r'whole unit|entire (?:unit|apartment)|full apartment|whole apartment'
CP='https://www.collegeparkatmidtown.com/gainesville/college-park-at-midtown/student/'; CM='https://www.collegemanor.org/gainesville/college-manor/student/'
for n,u,r in (('The Viceroy - College Park at Midtown',CP,'Viceroy'),('The Heights - College Park at Midtown',CP,'Heights'),('College Park at Midtown',CP,r'^(?!.*(?:Viceroy|Heights))'),('College Studios',CM,'College Studios'),('College View',CM,'College View'),('College Manor',CM,r'^(?!.*College (?:Studios|View))')):
    P.append({'name':n,'backend':'filtered_source','url':u,'params':{'backend':'entrata_pp','label_match':r,'basis_unit_match':WU}})
for n in C:      # every Entrata building that names whole units in its plans
    if C[n]['backend'] in('entrata_pp','entrata_fp_cards') and n not in [p['name'] for p in P] and not n.startswith(('Old Row','Haven at','Estates at Old','The Row','Hideaway')):
        q=dict(C[n].get('params') or {},basis_unit_match=WU)
        if n=='Spyglass Apartments' or C[n]['objectID']=='lux13': q['basis_bed_match']=r'\((?:private|shared)'
        P.append({'name':n,'backend':C[n]['backend'],'url':C[n]['url'],'params':q,'source_type':C[n].get('source_type') or 'first_party'})
for n,k in (('Woodbury Row','basis_unit_match'),('Wildflower','basis_unit_match'),('University Commons','basis_bed_match')): P.append({'name':n,'backend':C[n]['backend'],'url':C[n]['url'],'params':dict(C[n].get('params') or {},**{k:'.'})})
P.append({'name':'North Pointe Villas','backend':'text_rows','url':C['North Pointe Villas']['url'],'params':{'fetch':'auto','need':'Starting rent','patterns':[{'pattern':r'(?:a tour|Actions) (?P<name>[A-Z][\w ]{3,24}?) (?P<beds>Studio|\d bed) / (?P<baths>[\d.]+) bath (?P<sqft>\d{3,4}) \$(?P<price>[\d,]+)/mo'}]},'note':'the detected reader also took the $500 deposit as rent'})
json.dump(P,open('cand_fix.json','w'),indent=1); print(len(P)); import unpriced as X
R={b['canonical_name'] for b in X.R}; print([p['name'] for p in P if p['name'] not in R])
by={p['name']:p for p in P}
by['Gator Park']['keep']=by['The Craftsman']['keep']=by['College View']['keep']=True
by['College View']['params']['empty_label']='the shared College Manor portal lists no College View plan today'
N=[{'name':'Alma Gainesville','backend':'text_rows','url':'https://livealma.com/floor-plans/','params':{'fetch':'render','basis_bed_match':'.','note':'rent is per room','patterns':[{'pattern':r'(?P<beds>\d) bed (?P<baths>[\d.]+) bath (?P<name>Den )?(?P<sqft>[\d,]+) sq\. ft\. Starting at \$(?P<price>[\d,]+) per Room','label':'{beds} Bed {baths} Bath {name}- {sqft} sq ft'}]}},
 {'name':'Monarch Gainesville','backend':'filtered_source','url':C['Monarch Gainesville']['url'],'params':{'backend':'entrata_fp_cards','label_beds':{'^S':'0','^B':'2','^C':'3','^D':'4','^E':'5'}},'note':'bed counts from the plan images on the building\'s own home page'},
 {'name':'Sweetwater Gainesville','backend':'filtered_source','url':C['Sweetwater Gainesville']['url'],'params':{'backend':'entrata_pp','sold_out_label':'Sold-?Out','basis_unit_match':'Stoneleigh'},'note':'The Stoneleigh price is for 2 bed spaces'}]
names={p['name'] for p in N}; P=[p for p in P if p['name'] not in names]+N; json.dump(P,open('cand_fix.json','w'),indent=1)
W=names|{'Gator Park','The Craftsman','College View'}; json.dump([p for p in P if p['name'] in W],open('cand_fix2.json','w'),indent=1)
