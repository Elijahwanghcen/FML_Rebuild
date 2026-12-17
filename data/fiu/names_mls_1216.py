"""35 county (plat) names -> names used in MLS rental records, approved by Elijah 2026-12-16. Adds them to condo_names.json (old names stay as aliases) and
writes the old -> new map that remap_renamed.py reads. Run once."""
import json
N={
'Port Subdivision (800 SW 104th Ct)':('Trail Heights Gardens Condominium',['Trail Heights Gardens']),
'International Gardens Section 5 Part 2 (11790 SW 16th St A)':('Twin Chalets at International Gardens',['Twin Chalets']),
'Caserta (11765 SW 18th St)':('International Princess Condominium (11765 SW 18th St)',[]),
'Caserta (11789 SW 18th St)':('International Princess Condominium (11789 SW 18th St)',[]),
'Caserta (11841 SW 18th St)':('International Princess Condominium (11841 SW 18th St)',[]),
'Caserta (1615 SW 122nd Ave)':('International Princess Condominium (1615 SW 122nd Ave)',[]),
'Sweetwater Groves (11570 SW 2nd St)':('Los Patios of Snapper Creek',['Los Patios Snapper Creek','Los Patios']),
'Flagler Lake Apartments Section 4 (355 NW 109th Ave)':('Villas del Alhambra Condominium',['Villas del Alhambra']),
'Sweetwater Groves (11400 NW 4th Ter)':('International Villas Condominium',[]),
'Sweetwater Groves (610 NW 109th Ave)':('Patio Grande II-B Townhomes',['Patio Grande II-B']),
'Sweetwater Groves (10904 NW 7th St)':('Patio Grande Townhomes',['Patio Grande']),
'International Townhomes Tract (2200 SW 122nd Ave)':('Lake Village at International Lake',['Lake Village at International Lake Townhomes']),
'Fontainebleau Park West Section 15 (515 W Park Dr)':('Indian Summer Village II',[]),
'Los Paseos (3402 SW 112th Ave)':('The Park Townhomes',['Park Townhomes Condo']),
'Fontainebleau Park West Section 2 (9915 NW 6th Ln)':('Spring Lakes Village I',['Spring Lakes Village','Spring Lakes Village Phase I']),
'Rage Subdivision (3901 SW 112th Ave)':('Villas of West Bird Condominium',['Villas of West Bird']),
'Fontainebleau Park Subdivision Section 9 (9678 Fontainebleau Blvd)':('Golfview Club at Fontainebleau 2',[]),
'Lake Pointe Section 5 (1020 NW 123rd Ct)':('Marina Real Condo No. 3',['Marina Real','Marina Real 3']),
'Lake Pointe Section 5 (12330 NW 11th Ln)':('Marina Real Condo No. 1',['Marina Real','Marina Real 1']),
'Villas Of Bonanza (3859 SW 99th Ave)':('The Courts of Birdwood',[]),
'Imperial Shores (12400 NW 11th Ln)':('Puerto Bello Condo No. 1',['Puerto Bello 1']),
'Imperial Shores (12500 NW 11th Trl)':('Villa Real Condo No. 4',['Villa Real','Villa Real 4']),
'Imperial Shores (1110 NW 125th Path)':('Villa Real Condo No. 7',['Villa Real','Villa Real 7']),
'Tamiami Lakes Plaza (13229 SW 17th Ln)':('Playa Lago Condominium',['Playa Lago']),
'Oakside Subdivision (9187 Fontainebleau Blvd)':('Oakview Condo No. 5',['The Oakview Condo No. 5','Oakview 5']),
'Oakside Subdivision (9167 Fontainebleau Blvd)':('Oakview Condo No. 4',['The Oakview Condo No. 4','Oakview 4']),
'Fontainebleau Park Subdivision Section 6 (8775 Park Blvd)':('Fernwoods Condo 1',['Fernwoods Condo No. 1']),
'The Pecanwoods Subdivision (506 NW 87th Ave)':('Fernwoods Condo 2',['Fernwoods Condo No. 2','Pecanwoods']),
'Galloway Lakes Section.1 (8631 NW 4th Ter)':('The Riviera at Coral Lakes',['Riviera at Coral Lakes']),
'Galloway Lakes Section.1 (365 NW 85th Ct)':('Gables I Townhomes',[]),
'Sunset Villas At Midway (8517 NW 7th St)':('Visions at Fountainbleau Park I',['Visions at Fountainbleau']),
'Sunset Villas At Midway (8401 NW 8th St)':('Visions at Fountainbleau Park II',['Visions at Fountainbleau']),
'Midway Point Subdivision (8245 NW 6th Ter)':('Mira Villas Condominium',['Mira Villas']),
'Flagler Park Plaza (351 NW 82nd Ave)':('Chateaubleau Villas at Midway South',[]),
'Goro Subdivision (8209 NW 7th St)':('Midway Gardens Condominium',['Midway Gardens']),
}
c=json.load(open('condo_names.json')); B={b['canonical_name'] for b in json.load(open('out/buildings.json'))}
assert len(N)==35 and len({v[0] for v in N.values()})==35 and not set(N)-B and not {v[0] for v in N.values()}&B,(set(N)-B)
back={v['name']:k for k,v in c['renames'].items()}
for old,(new,al) in N.items():
    assert old not in back,old
    al=[a for a in dict.fromkeys(al+c['aliases_only'].pop(old,[])) if a.lower()!=new.lower()]
    c['renames'][old]={'name':new,'alias':al,'sources':['MLS subdivision field on rental records, contactplatinum.com (approved by Elijah 2026-12-16)']}
json.dump(c,open('condo_names.json','w'),indent=1,ensure_ascii=False)
M={o:v[0] for o,v in N.items()}; json.dump(M,open('renames_1216_mls.json','w'),indent=1)
for f in('condo_pages.json','past_links.json'):
    d=json.load(open(f)); d={M.get(k,k):v for k,v in d.items()}; json.dump(d,open(f,'w'),indent=1)
d=json.load(open('condo_photo_candidates.json')); d['photos']={M.get(k,k):v for k,v in d['photos'].items()}; json.dump(d,open('condo_photo_candidates.json','w'),indent=1)
print('ok')
