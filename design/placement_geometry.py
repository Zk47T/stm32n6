"""Additional projected land envelopes from the MB1939 C-02 reference, in mm.
Local offsets are in the common top view, after applying A0 component rotation.
They reserve space only. The eight USB stake exits are in placement.csv.
"""
def land_boxes(ref):
    if ref == "J3":
        # microSD contacts 1–9, then hold-downs 10–14.
        for x in (2.6125, 1.5125, .4125, -.6875, -1.7875, -2.8875, -3.9875, -5.0875, -6.2375):
            yield x, 7.75, .8, 1.6
        yield from [(-7.1375, -2.45, 1.4, 1.95), (-7.3625, -5.4, 1.5, 3.5),
                    (7.5875, -5.4, 1.4, 3.5), (7.4875, 5.6, 1.6, 3.5),
                    (-7.5125, 6.1, 1.2, 3.1)]
    elif ref == "U7":
        yield 0, 0, 3.5, 2.55
    elif ref == "L1":
        yield 0, 0, 2.4, 1.8
    elif ref == "J5":
        for i in range(22):
            yield 5.25-i*.5, -2.2, .3, 1.1
        for x in (-6.92, 6.92):
            yield x, -.5, 2.3, 3.1
    elif ref in ("J1", "J2"):
        for i in range(12):
            for x, y in [(2.75-i*.5, 5.), (-2.5+i*.5, 3.3)]:
                yield (x, y, .3, .7) if ref == "J2" else (y, -x, .7, .3)
