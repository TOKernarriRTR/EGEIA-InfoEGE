from functools import *

def f(n):
    if n >= 21: return f(n-8) + 1095
    return 10*(g(n-7)-36)

@lru_cache(None)
def g(n):
    if n>=22560: return n/23+33
    return g(n+11) -4
for x in range(100000,1,-1): g(x)

print(f(548))

# 50