m = []
def C3(n):
    s = ''
    while n > 0:
        s = str(n%3) + s
        n = n//3
    return s
for x in range(1,10000):
    b = C3(x)
    if x % 3 == 0:
        b = b + b[-2:]
    else:
        b = b + C3((b.count('2')*2 + b.count('1'))*3)
    r = int(b,3)
    if r > 208 and r%2 != 0:
        m.append(r)
print(min(m))

# 243