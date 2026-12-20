H_INIT = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
]

K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
    0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc,
    0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
    0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3,
    0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5,
    0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
]

mask = 0xFFFFFFFF

def rotr(x,n):
    return (x >> n) | (x << (32 - n)) & mask

def small_sigma0(x):
    return rotr(x, 7) ^ rotr(x, 18) ^ (x >> 3)

def small_sigma1(x):
    return rotr(x, 17) ^ rotr(x, 19) ^ (x >> 10)

def big_sigma0(a):
    return rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)


def big_sigma1(e):
    return rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)

def ch(e, f, g):
    return ((e & f) ^ ((~e & mask) & g)) & mask

def maj(a, b, c):
    return (a & b) ^ (a & c) ^ (b & c)

def pad(message):
    bit_length = len(message) * 8          
    padded = bytearray(message)            
    padded.append(0x80)                   
    while len(padded) % 64 != 56:         
        padded.append(0x00)               
    for i in range(7, -1, -1):           
        padded.append((bit_length >> (8 * i)) & 0xFF)  
    return bytes(padded)

def message_schedule(block):
    w = []
    for i in range(16):                   
        j = i * 4                          
        word = (block[j] << 24) | (block[j + 1] << 16) | (block[j + 2] << 8) | block[j + 3]
        w.append(word)                     
    for t in range(16, 64):                
        word = (small_sigma1(w[t - 2]) + w[t - 7] + small_sigma0(w[t - 15]) + w[t - 16]) & mask
        w.append(word)
    return w

def compress(state, block):
    w = message_schedule(block)
    a, b, c, d, e, f, g, h = state         
    for t in range(64):
        t1 = (h + big_sigma1(e) + ch(e, f, g) + K[t] + w[t]) & mask
        t2 = (big_sigma0(a) + maj(a, b, c)) & mask
        h = g
        g = f
        f = e
        e = (d + t1) & mask
        d = c
        c = b
        b = a
        a = (t1 + t2) & mask
    return [
        (state[0] + a) & mask,
        (state[1] + b) & mask,
        (state[2] + c) & mask,
        (state[3] + d) & mask,
        (state[4] + e) & mask,
        (state[5] + f) & mask,
        (state[6] + g) & mask,
        (state[7] + h) & mask,
    ]

def sha256(data):
    if isinstance(data, str):              
        data = data.encode("utf-8")
    padded = pad(data)
    state = list(H_INIT)                   
    for i in range(0, len(padded), 64):    
        state = compress(state, padded[i:i + 64])
    return "".join(format(word, "08x") for word in state)