"""cand_manual.json: rental parcels (Miami-Dade property layer) with the name a source supports. Coordinates = parcel points."""
import json
P={(p['TRUE_SITE_ADDR'] or '').strip():p for p in json.load(open('cache/parcels.json'))}
# county address | name ('' = address is the name) | type | website | extra source
T="""795 SW 110 AVE|Lapis|student_housing|https://www.livelapis.com/|own_site
740 SW 109 AVE|The One at University City|student_housing|https://www.theoneatuc.com/|own_site
737 SW 109 AVE|109 Tower|student_housing|https://www.109tower.com/|own_site
700 SW 107 AVE|Terrazul|student_housing|https://terrazulmiami.com/|own_site
10899 SW 4 ST|4th Street Commons|student_housing|https://www.4thstreetcommons.com/|own_site
400 SW 107 AVE|Identity Miami|student_housing|https://www.liveatidentity.com/|own_site
10491 SW 15 LN|Advenir at University Park|apartment|https://www.advenirliving.com/universitypark|google
10725 SW 3 ST||apartment||
10874 SW 2 ST||apartment||
11365 NW 7 ST|Legacy Palm Isle|apartment|http://legacypalmisle.com/|own_site
300 NW 111 PL|7 West|apartment|https://www.7westdoral.com/|own_site
1850 SW 122 AVE|International Club Apartments|apartment|https://internationalclubapt.prospectportal.com/|google
12245 SW 18 ST|Lago Club|apartment|https://lagoclubapartments.prospectportal.com/|google
12249 SW 14 LN|Vista Del Lago IV|apartment||google
11491 NW 2 ST||apartment||
10331 CORAL WAY|Summer Grove Apartments|apartment||google
10255 CORAL WAY|Coral Haven Apartments|apartment|https://www.coralhavenapts.com/|google
9952 SW 8 ST|Town Park Apartments|apartment||google
9854 SW 8 ST|Coral Park Apartments|apartment||google
9931 W FLAGLER ST|Paraiso at Fountain Square|apartment|http://www.paraisoatfountainsquare.com/|google
9615 SW 24 ST|Green Briar West Apartments|apartment|https://www.rentgreenbriarwest.com/|google
9755 SW 24 ST|Westbrooke Gardens|apartment||google
3801 SW 112 AVE|Westwood Apartments|apartment|https://pmiflorida.com/property/westwood/|manager_page
3500 SW 112 AVE|Concord Garden Apartments|apartment||name_search
3940 SW 102 AVE|Springtree Apartments|apartment||google
10300 BIRD RD|Casa Luna Apartments|apartment|http://casalunaapts.com/|google
3995 SW 108 AVE|Apartamentos Asturias Court|apartment||name_search
3870 SW 99 AVE|Apartamentos Las Palmas|apartment||name_search
161 NW 97 AVE|Blue Riviera Apartments|apartment||name_search
9501 FONTAINEBLEAU BLVD|Fontainebleau Milton Apartments|apartment|https://fontainebleaumiltonapartments.prospectportal.com/|google
913 NW 97 AVE|Doral View|apartment|https://www.doralviewapts.com/|google
8801 FONTAINEBLEAU BLVD|Art 88|apartment|https://art88.trionliving.com/|own_site
275 FONTAINEBLEAU BLVD|275 Fontaine Parc|apartment|https://www.harborgroupmanagement.com/apartments/fl/miami/275-fontaine-parc/|google
8920 NW 8 ST|The Birchwoods|apartment||google
8300 NW 7 ST|Midway Point Apartments|apartment||google
8300 PARK BLVD|Casero|apartment|https://caseroapartments.com/|own_site
1010 SW 69 AVE|The Trail Lofts|apartment|https://www.thetraillofts.com/|own_site_fiu
6970 SW 40 ST|MiLine Miami|apartment|https://www.milinemiami.com/|own_site_fiu""".split('\n')
FIX={'10331 CORAL WAY':'10331 SW 24th St','10255 CORAL WAY':'10255 SW 24th St','10300 BIRD RD':'10300 SW 40th St','8300 PARK BLVD':'8255 Park Blvd','300 NW 111 PL':'11325 NW 7th St'}
import re
def nice(a):
    a=FIX.get(a,a)
    if re.search(r'\d(st|nd|rd|th)\b',a): return a
    def o(m):
        n=int(m.group(1)); s='th' if 10<=n%100<=20 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th'); return f"{m.group(0)[:m.start(1)-m.start(0)]}{n}{s}"
    a=re.sub(r'(?<= )(\d+)(?= )',o,a).title()
    a=re.sub(r'\b(Nw|Sw|Ne|Se)\b',lambda m:m.group(1).upper(),a)
    return re.sub(r'(\d)(St|Nd|Rd|Th)\b',lambda m:m.group(1)+m.group(2).lower(),a)
out=[]
for l in T:
    a,n,t,w,s=l.split('|'); p=P[a]; ad=nice(a)
    out.append({'name':n or ad,'address':f"{ad}, Miami, FL {(p['TRUE_SITE_ZIP_CODE'] or '')[:5]}",'lat':p['lat'],'lng':p['lng'],'type':t,'url':w or None,'units':p['UNIT_COUNT'],'year_built':p['YEAR_BUILT'],'dist_m':p['dist_m'],'sources':['county_parcel']+([s] if s else [])})
X=[('Upland Park','1455 NW 121st Ave, Miami, FL 33182',25.789776,None,'https://www.uplandparkapts.com/'),('Atala Apartments','1556 NW 110th Ave, Doral, FL 33172',None,None,'https://atalamiami.com/'),
('Giovanna Apartments','8030 NW 8th St, Miami, FL 33126',None,None,None),('Iberia Plaza Apartments','525 NW 72nd Ave, Miami, FL 33126',None,None,'https://www.southmiamirentals.com/doral-and-brickell-west.html'),
('The Flagler','260 NW 71st Ave, Miami, FL 33126',None,None,None),('Royal Palms','7707 NW 7th St, Miami, FL 33126',None,None,'https://royalpalmsapt.prospectportal.com/'),
('AMLI 8800','8800 Doral Blvd, Doral, FL 33178',None,None,'https://www.amli.com/apartments/southeast-florida/doral-apartments/amli-8800'),
('Céntrico by Windsor','8425 NW 41st St, Doral, FL 33166',None,None,'https://www.windsorcommunities.com/properties/centrico-by-windsor/'),
('Doral West','5400 NW 114th Ave, Doral, FL 33178',None,None,'https://www.doralwestaptsfl.com/'),('Four Quarters','8337 SW 107th Ave, Miami, FL 33173',None,None,'https://www.fourquartersapts.com/'),
('Valencia at Doral','10000 NW 45th Ter, Miami, FL 33178',None,None,'http://www.valenciaatdoral.com/'),('Sweetwater House','11137 SW 3rd St, Miami, FL 33174',None,None,'https://sweetwaterhouse.com/')]
import sys; sys.path.insert(0,'../../aggregator'); import geo; from common import campus
cfg=campus('fiu'); pl=json.load(open('cand_places.json')); pl=pl if isinstance(pl,list) else list(pl.values())
for n,a,la,ln,u in X:
    num=a.split(' ')[0]; g=next(((x['lat'],x['lng']) for x in pl if (x['address'] or '').startswith(num+' ') and n.split()[0].lower()[:5] in x['name'].lower()),None) or geo.geocode(cfg,a)
    out.append({'name':n,'address':a,'lat':g and g[0],'lng':g and g[1],'type':'apartment','url':u,'sources':['own_site_fiu' if u else 'fiu_directory']})
# Named by FIU students on Reddit (threads 1ajxue0 and 1ddkw1q); address from own site / county parcel, never from the thread
for n,ad,la,ln,u,c,y in [('Waterford Point','8960 SW 122nd Ave, Miami, FL 33186',25.683655,-80.393815,'https://www.waterfordpoint.us/',244,1989),
                         ('Alameda West','6320 SW 8th St, West Miami, FL 33144',25.762803,-80.298314,'https://www.alameda-west.com/',306,2020)]:
    out.append({'name':n,'address':ad,'lat':la,'lng':ln,'type':'apartment','url':u,'units':c,'year_built':y,'sources':['reddit','county_parcel']})
json.dump(out,open('cand_manual.json','w'),indent=1); print(len(out))
for o in out: print(o['name'],'|',o['address'],o.get('units'))
