#!/usr/bin/env python3
"""checkspeed_tests.py: runnable adversarial regression tests for checkspeed.py.

Pure Python, no builder, no Docker, no ROM. It loads the real accepted F4/K4 configs
(valid positives) and reproduces the three isolated false-accepts confirmed against
them, requiring each to be REJECTED, plus synthetic c004 positive/negative cases and
the three later Astra regressions (wrong pin range, truncated K5 class line, and
malformed class lines that must not crash the checker).

Run:  python3 checkspeed_tests.py
Exit 0 if every case behaves as expected.
"""
import lzma
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import checkspeed

F4 = os.path.join(HERE, '..', 'dying', 'F4.cfg.xz')
K4 = os.path.join(HERE, '..', 'dying', 'K4.cfg.xz')
FULL = 'f' * 64


def mask(vals):
    m = 0
    for v in vals:
        m |= 1 << v
    return '%064x' % m


def load(p):
    if p.endswith('.xz'):
        return lzma.open(p, 'rt').read().splitlines()
    return open(p, encoding='utf-8', errors='replace').read().splitlines()


def first_canon_modify(lines, q, key, action):
    """Modify the FIRST `canon 159 <q>` line: delete `key`, or set its mask to FULL."""
    out = []
    done = False
    for l in lines:
        w = l.split()
        if not done and len(w) >= 4 and w[0] == 'canon' and w[1] == '159' and w[2] == str(q):
            nw = w[:3]
            i = 3
            while i + 1 < len(w):
                v, s = w[i], w[i + 1]
                if v == str(key):
                    if action == 'delete':
                        pass
                    elif action == 'full':
                        nw += [v, FULL]
                    else:
                        nw += [v, s]
                else:
                    nw += [v, s]
                i += 2
            l = ' '.join(nw)
            done = True
        out.append(l)
    return out


def run(name, lines, mode, want_c004, expect):
    a = checkspeed.analyze(lines)
    ok, _ = checkspeed.check(a, mode, want_c004)
    got = 'PASS' if ok else 'FAIL'
    status = 'OK' if got == expect else 'BAD'
    print('%-4s %-46s mode=%s c004=%-5s -> %-4s (expected %s)'
          % (status, name, mode, want_c004, got, expect))
    return status == 'OK'


def synthetic_c004(variant_id, pin_range='49156 49173', extra_classes=()):
    # class lines in order: id 0 = K5 speed class, id 1 = the c004 operand pin.
    rest = [v for v in range(256) if v != 4 and not (5 <= v < 0x80)]
    lines = [
        'top 159 ' + mask([0, 1, 2, 3, 4] + list(range(0xFC, 0x100))),
        'canon 159 1075 0 ' + FULL + ' 1 ' + FULL + ' 2 ' + FULL + ' 3 ' + FULL
        + ' 4 ' + mask(range(0, 0x80)),
        'class 159 0 3 ' + mask([4]) + ' ' + mask(range(5, 0x80)) + ' ' + mask(rest),
        'class 2 0 1 ' + mask([4]) + ' ' + pin_range,
        'only 1 2049 ' + mask([0]),
        'variant 49156 ' + str(variant_id),
    ]
    return lines + list(extra_classes)


def synthetic_c004_truncated_k5():
    """The K5 class line declares n=3 but supplies only one mask (truncated)."""
    lines = synthetic_c004(1)
    lines[2] = 'class 159 0 3 ' + mask([4])
    return lines


def main():
    ok = True
    f4 = load(F4)
    k4 = load(K4)

    # valid positives (real accepted configs)
    ok &= run('F4 valid (positive)', f4, 'F', False, 'PASS')
    ok &= run('K4 valid (positive)', k4, 'K', False, 'PASS')

    # the three confirmed false-accepts, each must now be REJECTED
    ok &= run('F4 delete canon 159 1075 key 4',
              first_canon_modify(f4, 1075, 4, 'delete'), 'F', False, 'FAIL')
    ok &= run('F4 canon 159 1075 key 4 mask = FULL',
              first_canon_modify(f4, 1075, 4, 'full'), 'F', False, 'FAIL')
    ok &= run('K4 + variant 49156 999999 --c004',
              k4 + ['variant 49156 999999'], 'K', True, 'FAIL')

    # synthetic c004 positive and negative
    ok &= run('synthetic c004 positive (variant -> pin id 1)',
              synthetic_c004(1), 'K', True, 'PASS')
    ok &= run('synthetic c004 wrong variant id (-> 0)',
              synthetic_c004(0), 'K', True, 'FAIL')

    # Astra regressions (folded in after the probe artifact was resolved)
    ok &= run('synthetic c004 wrong pin range (1 2)',
              synthetic_c004(1, pin_range='1 2'), 'K', True, 'FAIL')
    ok &= run('synthetic c004 truncated K5 class (n=3, 1 mask)',
              synthetic_c004_truncated_k5(), 'K', True, 'FAIL')
    ok &= run('synthetic c004 + malformed class lines (no crash)',
              synthetic_c004(1, extra_classes=[
                  'class bad 0 3 ' + FULL,
                  'class invalid 0 1 10 49156 49173']),
              'K', True, 'PASS')

    for span in ('49156 49173 49174', '49155 49174', '49156 49156', '49155 49156'):
        ok &= run('reject bad pin ' + span, synthetic_c004(1, span), 'K', True, 'FAIL')
    later = synthetic_c004(2, '49157 49173')
    later.insert(5, synthetic_c004(1)[3])
    later.insert(6, 'only 2 2049 ' + mask([0]))
    ok &= run('later complete pin', later, 'K', True, 'PASS')
    fake = synthetic_c004(1)
    fake[2] = 'class 159 0 3 ' + ' '.join([mask([4])] * 3)
    ok &= run('counterfeit partition', fake, 'K', True, 'FAIL')
    top = next(line for line in f4 if line.startswith('top 159 '))
    ok &= run('triple top', [top, top] + f4, 'F', False, 'FAIL')
    empty = ['top 159 ' + mask([]) if line == top else line for line in f4]
    ok &= run('empty top', empty, 'F', False, 'FAIL')

    print('ALL', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())