#!/usr/bin/env python3
"""Estimate DC contact drop for Rev 1. Run check_placement.py for geometry."""
from argparse import ArgumentParser
from math import isfinite


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--amps', type=float, default=2.0, help='hypothetical total DC load')
    parser.add_argument('--feeds', type=int, choices=(1, 2, 3), default=3)
    parser.add_argument('--returns', type=int, choices=(1, 2, 3), default=3)
    args = parser.parse_args()
    if not isfinite(args.amps) or args.amps < 0:
        parser.error('Expected a finite nonnegative current')
    print(f'{args.amps:g} A load, {args.feeds} feed(s), {args.returns} return(s)')
    print(f'Equal sharing gives {args.amps/args.feeds:.3f} A per feed'
          f' and {args.amps/args.returns:.3f} A per return.')
    for label, mates, resistance_mohm in [('Gecko direct', 1, 25), ('Gecko harness', 2, 25),
                                         ('GH harness', 2, 50)]:
        loop_mohm = mates * resistance_mohm * (1/args.feeds + 1/args.returns)
        print(f'{label}: {args.amps * loop_mohm:.1f} mV')
    print('Contact drop only. Excludes wire, crimps, copper, protection and temperature.')
    print('Check all ratings separately before selecting the connector and wire.')


if __name__ == '__main__':
    main()
