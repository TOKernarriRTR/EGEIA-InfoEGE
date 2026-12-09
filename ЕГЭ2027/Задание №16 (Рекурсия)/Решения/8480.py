from functools import *

def f(n):
    if n >= 19: return f(n-4) + 3580
    return 6*(g(n-7)-36)

@lru_cache(None)
def g(n):
    if n >= 248045: return n//20+28
    return g(n+9) - 4
for x in range(300000,1,-1): g(x)

print(f(673))


# 44