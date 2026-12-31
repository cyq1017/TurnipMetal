# SPDX-License-Identifier: BSD-2-Clause-Patent
"""64-bit signed and unsigned mad_sat, including 128-bit overflow and exact boundary recovery."""
import struct
import unittest

import air
import lab

U64_MAX = (1 << 64) - 1
I64_MAX = (1 << 63) - 1
I64_MIN = -(1 << 63)


def compile_mad_sat64():
    source = '''declare i64 @air.mad_sat.u.i64(i64, i64, i64)
declare i64 @air.mad_sat.s.i64(i64, i64, i64)
define void @test(ptr addrspace(1) %in, ptr addrspace(1) %out, i32 %tid) {
%base = zext i32 %tid to i64
%i0 = mul i64 %base, 3
%i1 = add i64 %i0, 1
%i2 = add i64 %i0, 2
%pa = getelementptr i64, ptr addrspace(1) %in, i64 %i0
%pb = getelementptr i64, ptr addrspace(1) %in, i64 %i1
%pc = getelementptr i64, ptr addrspace(1) %in, i64 %i2
%a = load i64, ptr addrspace(1) %pa
%b = load i64, ptr addrspace(1) %pb
%c = load i64, ptr addrspace(1) %pc
%u = call i64 @air.mad_sat.u.i64(i64 %a, i64 %b, i64 %c)
%s = call i64 @air.mad_sat.s.i64(i64 %a, i64 %b, i64 %c)
%o0 = mul i64 %base, 2
%o1 = add i64 %o0, 1
%pu = getelementptr i64, ptr addrspace(1) %out, i64 %o0
%ps = getelementptr i64, ptr addrspace(1) %out, i64 %o1
store i64 %u, ptr addrspace(1) %pu
store i64 %s, ptr addrspace(1) %ps
ret void
}
!air.kernel = !{!0}
!0 = !{ptr @test, !{}, !{!1, !2, !3}}
!1 = !{i32 0, !"air.buffer", !"air.location_index", i32 0, i32 1, !"air.read"}
!2 = !{i32 1, !"air.buffer", !"air.location_index", i32 1, i32 1, !"air.write"}
!3 = !{i32 2, !"air.thread_position_in_grid"}
'''
    return lab.compile(air.assemble(source), lab.COMPUTE)


def to_s64(x):
    x &= U64_MAX
    return x - (1 << 64) if x >= (1 << 63) else x


class MadSat64(unittest.TestCase):
    def test_signed_and_unsigned_edges(self):
        cases = [
            (0, 0, 0),
            (U64_MAX, 0, U64_MAX),
            (U64_MAX, 1, 0),
            (U64_MAX, 1, 1),
            (U64_MAX, 2, 0),
            (1 << 32, 1 << 32, 0),
            (I64_MIN & U64_MAX, (-1) & U64_MAX, 0),
            (I64_MIN & U64_MAX, (-1) & U64_MAX, (-1) & U64_MAX),
            (I64_MIN & U64_MAX, 1, 0),
            (I64_MIN & U64_MAX, 1, (-1) & U64_MAX),
            (I64_MAX, 2, (-I64_MAX) & U64_MAX),
            (I64_MAX, 2, (-I64_MAX + 1) & U64_MAX),
            (I64_MIN & U64_MAX, 2, I64_MAX),
            (I64_MIN & U64_MAX, 2, I64_MAX + 1),
            (0x123456789abcdef0, 7, 13),
            (0xfedcba9876543210, 0x100000001, 0x55),
            ((-123456789012345) & U64_MAX, 17, (-99) & U64_MAX),
            ((-123456789012345) & U64_MAX, (-17) & U64_MAX, 99),
        ]
        nir, header = compile_mad_sat64()
        inputs = lab.Buffer(b''.join(struct.pack('<3Q', *row) for row in cases))
        outputs = lab.Buffer(bytes(len(cases) * 16))
        lab.dispatch(nir, header, lab.record(header, lab.Heap(), {0: inputs.address, 1: outputs.address}), (len(cases), 1, 1), (1, 1, 1))
        got = list(struct.iter_unpack('<2Q', outputs.bytes()))
        for (a, b, c), (got_u, got_s) in zip(cases, got, strict=True):
            want_u = min(a * b + c, U64_MAX)
            want_s = max(I64_MIN, min(I64_MAX, to_s64(a) * to_s64(b) + to_s64(c))) & U64_MAX
            self.assertEqual((got_u, got_s), (want_u, want_s), (hex(a), hex(b), hex(c)))


if __name__ == '__main__':
    unittest.main()
