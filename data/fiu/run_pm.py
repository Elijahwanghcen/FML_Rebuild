"""FIU wrapper around discover_pm_sites: Miami has hundreds of single-agent realtor sites; read only the hand-picked managers/brokerages."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"aggregator"))
import discover_pm_sites as d
KEEP="""acetopmgmt adlergroup bonafidemanagement coralmanagement crmanagementinc cpgmiami dienerproperties dmgrealty epicmgmts exclusivepmg
flahomesolutions goldpropertymanagement interinvestments jordanrealtymiami kwpmc la-realty lcroyal leonrealtygroup lindacourt miamihal
miamipropertymanagement miamirealtyteam onestoprealty panfloridarealty pars-realty pmiflorida pmlenterprises precedentmgmt renovationspm southmiamirentals
spartanrealtyinc studentluxuryliving thevalenzuelagroup unitepm universitybridge zenithgroup zionrealtycorp doralgardensii doralwestaptsfl
fourquartersapts canariasdowntowndoral costadelsolassociation costalindahoa internationalgroup citylivingre colonyinc jandmcondo universitytrail villa-venezia
""".split()
o=d.pick_sites
d.pick_sites=lambda cfg:{k:v for k,v in o(cfg).items() if any(x in k for x in KEEP)}
d.main("fiu")
