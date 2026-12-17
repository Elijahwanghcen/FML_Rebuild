# source before EVERY nyu step that opens websites: stops at any bot check (guard/sitecustomize.py; brief 2 "Bot checks")
export FML_STOP_AT_CHALLENGE=1 FML_ALLOW_HEADED=0 PYTHONUNBUFFERED=1 PYTHONPATH=/Users/elijahwangchen/FML_rebuild/data/nyu/guard NODE_PATH=$(npm root -g)
