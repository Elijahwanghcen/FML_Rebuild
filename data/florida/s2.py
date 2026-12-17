import sys,re,json; sys.path.insert(0,'../../aggregator')
import throttled_lib, listing_adapters as LA, unpriced as X
from webtext import to_text
h=LA.HX.fetch('https://www.alligator.org/r/de1d4ccd32'); t=re.sub(r'\s+',' ',to_text(h,keep_links=False))
for m in list(re.finditer('Grove|Hull',t))[:6]: print('..',t[max(0,m.start()-120):m.end()+160])
M=json.load(open('reddit_mentions.json'))
for m in M:
    if m['name'] in('The Grove','Orange and Blue apartments','Legacy Townhouses','Spyglass','Pine Forest','Pavilion','Celebration Pointe','University Place','Sunrise Apartments','Gator Nest','Magnolia Ridge','L3Apartments','Opus at Innovation','The Cottages','The Woods','2nd Ave','Hammocks','Third Place','Wind meadows','Pinewood Properties','The Zeta at Heights','Zeta','The Social','The Chapman','Treebecka','the viceroy','The Heights','Sommerset Village','the Palms downtown','Sweet Berries'): print(m['name'],m['threads'],list(m['variants'])[:3],[str(n.get('note') or n)[:110] for n in m['notes'][:2]])
