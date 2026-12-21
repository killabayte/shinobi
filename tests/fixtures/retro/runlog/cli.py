"""The command line of the run log."""
import argparse
import sys

from runlog.retro import render, retrospective
from runlog.store import load_run


def retro_command(args):
    """Print the retrospective of one run."""
    run = load_run(args.home, args.id)
    for line in render(retrospective(run)):
        print(line)
    return 0


def parser():
    top = argparse.ArgumentParser(prog="runlog")
    top.add_argument("--home", default="runs")
    commands = top.add_subparsers(required=True)
    retro = commands.add_parser("retro", help="what happened in one run")
    retro.add_argument("id")
    retro.set_defaults(func=retro_command)
    return top


def main(argv=None):
    args = parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
