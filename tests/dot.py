"""Compare ARM and publisher dot products with identical Q8_K sums, including extreme bytes."""
import ctypes as c
import random
import struct
import sys

lib = c.CDLL(sys.argv[1])
def dot(fn, w, a):
    result = c.c_float()
    fn(len(w)//58*256, c.byref(result), 0, w, 0, a, 0, 1)
    return result.value

rng = random.Random(123)
errors = []
for i in range(1024):
    n = (1, 2, 16, 32)[i % 4]
    weights = rng.randbytes(58*n)
    activation = bytearray()
    for j in range(n):
        q = rng.randbytes(256)
        v = memoryview(q).cast('b')
        activation.extend(struct.pack('<f256s16h', rng.uniform(-1,1), q,
                                      *(sum(v[k:k+16]) for k in range(0,256,16))))
    a = bytes(activation)
    ref = dot(lib.ggml_vec_dot_tq1_g_q8_K_generic, weights, a)
    arm = dot(lib.ggml_vec_dot_tq1_g_q8_K, weights, a)
    errors.append(abs(ref-arm))
print(f'{errors.count(0)}/{len(errors)} exact, max abs error {max(errors)}')
sys.exit(any(errors))
