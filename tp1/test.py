import re
from collections import Counter

from tp1 import donnees

ID = "67a30988eaef5a22b443b3b9"

ref = donnees.decision(ID)
m = re.search(r"(FS|FD|F)-?(B)?\+?(R)?", ref.texte)
if m:
    print("found something")
    print(m.groups())
