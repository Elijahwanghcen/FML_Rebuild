import json
P=[]
def t(n,u,pats,fetch='http'): P.append({'name':n,'backend':'text_rows','url':u,'params':{'fetch':fetch,'patterns':pats,'note':'call for pricing'},'keep':True})
t('Lenox Corner','https://lenoxcorner.com/',[{'pattern':r'(?P<name>One|Two) Bedroom Apartments'}],'render')
P[0]['params']['patterns']=[{'pattern':r'(?P<name>One Bedroom) Apartments','beds':'1'},{'pattern':r'(?P<name>Two Bedroom) Apartments','beds':'2'}]
t('Robinsons Manor','https://robinsonsmanor.com/',[{'pattern':r'(?P<name>single bedroom) apartments','label':'1 Bedroom','beds':'1'}])
t('Serenola Pines Apartments','https://www.desimonerentals.com/properties-managed/serenola-pines-apartments',[{'pattern':r'(?P<beds>1)/(?P<baths>1) and 2/1 apartments','label':'1 Bed 1 Bath'},{'pattern':r'1/1 and (?P<beds>2)/(?P<baths>1) apartments','label':'2 Bed 1 Bath'}])
json.dump(P,open('cand_lay.json','w'),indent=1)
