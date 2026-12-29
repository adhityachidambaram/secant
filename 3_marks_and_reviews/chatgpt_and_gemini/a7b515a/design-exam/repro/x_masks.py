"""Faults that hide behind each other: the smallest single effect at which the pair is still found; and three that only act together."""
from x_worlds import *
for one in (0,2,5,9,10,12):
    c,w=world(['A','B'],lambda o:1000. if o>={'A','B'} else 900.+(one if o else 0),1000.); show(f'pair, each alone moves {one/10:.1f}%',c,w)
c,w=world(['A','B','C'],lambda o:1000. if len(o)==3 else 900.+12*len(o),1000.); show('three needed together, 1.2% each',c,w)
c,w=world(['A','B','X'],lambda o:(1000. if o>={'A','B'} else 900.)+(40 if 'X' in o else 0),1000.); show('masked pair beside an innocent change of 4%',c,w)
c,w=world(['A','B','X'],lambda o:(1000. if o>={'A','B'} else 900.)+(100.3 if 'X' in o else 0),1000.); show('masked pair beside an innocent change of 10%',c,w)
