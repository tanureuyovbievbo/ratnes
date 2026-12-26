#!/usr/bin/env python3
"""checkspeed.py CFG MODE [--c004]: independent STRUCTURE check of the falling-speed
limit for the after-touch piece. This is NOT proof: the writer and the proved
liftcheck decide. It only verifies the book config carries the relations the
invariant needs, and it FAILS CLOSED (a missing or malformed relation is a failure,
never a silent pass or a skipped check).

Cells (decimal, as the configs number them):
  159  = $009F  Player_Y_Speed      (signed; 00-05 falling, FC-FF rising)
  1075 = $0433  Player_Y_MoveForce  (fraction)
  1802 = $070A  VerticalForceDown   ($90 after a full-speed jump)
  2    = $0002  zpg, the cap's maximum operand (CMP $02 at C004)
  2049 = the X register (bw-die.cpp enum A=2048, X=2049, Y=2050); X=0 is Mario.

Invariant (from MovePlayerVertically / ImposeGravity, C004-C015):
  F (falling): top 159 subset {00-05}; canon(159,1075) v=4 -> force <= 7F,
               v=5 -> force <= 0F; canon(159,1802) v=5 -> {90}.
  K (dying):   top 159 subset {00-04, FC-FF}; canon(159,1075) v=4 -> force <= 7F.
  --c004: a `class 2 0 1` line whose operand is exactly {04}, whose address range
          is exactly C004-C015, an `only <id> 2049 {0}` (X=0), and a `variant 49156`
          that references that same id. A wrong-range or malformed operand class
          does not pass.

The next-step restoration (speed 05 -> 04) is a hardware property of the cap and is
NOT verified from the config; it is reported UNPROVED, never counted as a pass.
"""
import sys

C004 = 49156


def decode(h):
    """64-hex-digit mask -> set of allowed byte values (bit i = value i)."""
    if len(h) != 64 or any(c not in '0123456789abcdefABCDEF' for c in h):
        raise ValueError('mask must be 64 hex digits, got %d' % len(h))
    m = int(h, 16)
    return {v for v in range(256) if (m >> v) & 1}


def analyze(lines):
    top159 = None
    canon = {}        # (p,q) -> {v:set}; the FIRST (strongest) line for a pair is kept
    classes = []      # (id, cell, kind, [sets], [(lo,hi),...]); id = 0-based index
    only = {}         # id -> {cell: set}
    variants = {}     # addr -> [ids]
    k5 = 0
    seen_top = False
    fast = set(range(5, 128))
    partition = [{4}, fast, set(range(256)) - fast - {4}]
    cid = -1
    for l in lines:
        w = l.split()
        if not w:
            continue
        t = w[0]
        if t == 'class':
            cid += 1
            # defaults first so a malformed field can never reuse a stale variable
            cell = None; kind = None; sets = []; addr = []
            try:
                cell = int(w[1]); kind = int(w[2]); n = int(w[3])
                if n >= 0 and len(w) >= 4 + n:
                    sets = [decode(w[4 + i]) for i in range(n)]
                    rest = w[4 + n:]
                    if len(rest) % 2 == 0:  # a dangling field carries no evidence: fail closed
                        for i in range(0, len(rest), 2):
                            addr.append((int(rest[i]), int(rest[i + 1])))
            except (ValueError, IndexError):
                cell = None; kind = None; sets = []; addr = []
            classes.append((cid, cell, kind, sets, addr))
            if cell == 159 and kind == 0 and sets == partition:
                k5 += 1
        elif t == 'only' and len(w) >= 4:
            try:
                k = int(w[1]); c = int(w[2]); s = decode(w[3])
                slot = only.setdefault(k, {})
                s = s if slot.get(c) is None else set()
                slot[c] = s  # a repeated cell is no stronger relation: fail closed
            except ValueError:
                pass
        elif t == 'variant' and len(w) >= 2:
            try:
                addr = int(w[1])
                ids = [int(x) for x in w[2:]]
                if addr in variants:
                    variants[addr] = []  # a repeated variant line is no stronger relation: fail closed
                else:
                    variants[addr] = list(ids)
            except ValueError:
                pass
        elif t == 'canon' and len(w) >= 4 and w[1] == '159':
            try:
                q = int(w[2]); d = {}
                rest = w[3:]
                if len(rest) % 2 != 0:
                    rest = []  # dangling field carries no evidence: fail closed
                for i in range(0, len(rest), 2):
                    k = int(rest[i])
                    values = decode(rest[i + 1])
                    if k in d or not values or not 0 <= k <= 255:
                        d = {}
                        break
                    d[k] = values
                if (159, q) not in canon:
                    canon[(159, q)] = d
            except ValueError:
                pass
        elif t == 'top' and w[1:2] == ['159']:
            try:
                top159 = decode(w[2]) if not seen_top and len(w) == 3 else None
            except ValueError:
                top159 = None
            seen_top = True
    return dict(top159=top159, canon=canon, classes=classes, only=only,
                variants=variants, k5=k5)


def check(a, mode, want_c004):
    res = []

    def chk(name, ok, detail=''):
        res.append((ok, name, detail))

    top = a['top159']
    if not top:
        chk('top 159 present', False, '(missing)')
    else:
        bound = set(range(0, 6)) if mode == 'F' else set(range(0, 5)) | set(range(0xFC, 0x100))
        chk('top 159 within %s bound' % mode, top <= bound,
            'extra %s' % sorted(top - bound)[:12])

    c1075 = a['canon'].get((159, 1075))
    chk('canon 159 1075 present', c1075 is not None)
    if c1075 is not None:
        chk('canon 159 1075 has key 4', 4 in c1075, '(missing key 4)')
        if 4 in c1075:
            chk('canon 159 1075 v=4 <= 7F', c1075[4] <= set(range(0, 0x80)),
                'extra %s' % sorted(c1075[4] - set(range(0, 0x80)))[:12])
        if mode == 'F':
            chk('canon 159 1075 has key 5', 5 in c1075, '(missing key 5)')
            if 5 in c1075:
                chk('canon 159 1075 v=5 <= 0F', c1075[5] <= set(range(0, 0x10)),
                    'extra %s' % sorted(c1075[5] - set(range(0, 0x10)))[:12])
        else:
            chk('canon 159 1075 v=5 within 7F in K', 5 not in c1075 or c1075[5] <= set(range(0, 0x80)))

    if mode == 'F':
        c1802 = a['canon'].get((159, 1802))
        chk('canon 159 1802 present', c1802 is not None)
        if c1802 is not None:
            chk('canon 159 1802 has key 5', 5 in c1802, '(missing key 5)')
            if 5 in c1802:
                chk('canon 159 1802 v=5 == {90}', c1802[5] == {0x90},
                    'got %s' % sorted(c1802[5])[:12])

    chk('K5 class 159 0 3 present', a['k5'] >= 1, 'count=%d' % a['k5'])

    if want_c004:
        ids = a['variants'].get(C004, [])
        valid = bool(ids) and all(0 <= i < len(a['classes']) for i in ids)
        chk('C004 variant references valid classes', valid)
        # The range, operand and register restriction must share one class ID.
        pinned = any(
            cid in ids and cell == 2 and kind == 0 and sets == [{4}]
            and addr == [(C004, 0xC015)]
            and a['only'].get(cid, {}).get(2049) == {0}
            for cid, cell, kind, sets, addr in a['classes']
        )
        chk('C004-C015 operand {04} with X=0 on a referenced class', pinned)

    # hardware property, not checkable from the config:
    res.append((None, 'next-step restoration (speed 05 -> 04 at C004)',
                'UNPROVED here: hardware cap, not cfg-checkable'))

    ok = all(r[0] for r in res if r[0] is not None)
    return ok, res


def main():
    args = [x for x in sys.argv[1:]]
    want_c004 = '--c004' in args
    args = [x for x in args if x != '--c004']
    if len(args) < 2:
        print('usage: checkspeed.py CFG MODE [--c004]')
        return 2
    path, mode = args[0], args[1].upper()
    if path.endswith('.xz'):
        import lzma
        lines = lzma.open(path, 'rt').read().splitlines()
    else:
        lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
    a = analyze(lines)
    ok, res = check(a, mode, want_c004)
    for good, name, detail in res:
        tag = 'PASS' if good else ('FAIL' if good is False else 'UNPROVED')
        print(tag, name, detail)
    print('RESULT', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())