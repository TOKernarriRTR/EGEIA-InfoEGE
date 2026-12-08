for n in range(1,10000):
    b = bin(n)[2:]
    n1 = b + str(b.count('1') % 2)
    n2 = n1 + str(n1.count('1') % 2)
    r = int(n2,2)
    if r > 253:
        print(n)

# 64