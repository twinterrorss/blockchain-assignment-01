def rotr(x,n):
    return (x >> n) | (x << (32 - n)) & 0xFFFFFFFF
print(hex(rotr(3,1)))