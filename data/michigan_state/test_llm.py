import sys; sys.path.insert(0,'/Users/elijahwangchen/FML_rebuild/aggregator')
import llm,time; t=time.time(); print(llm.ask_json('Return the JSON array ["ok"] and nothing else.'), round(time.time()-t,1))
