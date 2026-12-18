"""The owner's order desk.

    python -m orders draft             # today's draft orders, with supplier messages
    python -m orders list              # every order and its status
    python -m orders show PO-…         # one order in full
    python -m orders approve PO-…
    python -m orders reject PO-… --reason "enough in the store room"
    python -m orders send PO-…         # marks it sent; prints the message to paste into WhatsApp

Nothing is sent automatically: "send" is the owner saying they've sent it.
"""

import argparse
from pathlib import Path

from agent.plan import make_plan
from data_center.generate import DEFAULT_OUT
from sources import DataCenterSource

from .drafts import PurchaseOrder, draft_orders
from .messages import write_message
from .store import APPROVED, DEFAULT_PATH, REJECTED, SENT, OrderBook


def _summary(po: PurchaseOrder) -> str:
    flags = " (below minimum)" if po.below_minimum else ""
    return f"{po.number}  {po.status:<8}  ₦{po.total:>11,.0f}  {po.supplier}{flags}"


def _detail(po: PurchaseOrder) -> str:
    out = [_summary(po), f"Deliver by {po.expected_date:%A %d %B}", ""]
    for line in po.lines:
        flags = (" URGENT" if line.urgent else "") + (" (top-up)" if line.top_up else "")
        out.append(f"  {line.cases:>3} × {line.name}: ₦{line.value:,.0f}{flags}")
        out.append(f"        {line.reason}")
    out += ["", f"Message ({po.message_source}):", po.message or ""]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m orders", description="The order desk.")
    parser.add_argument("--data", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--book", type=Path, default=DEFAULT_PATH)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("draft", help="draft today's orders")
    commands.add_parser("list", help="every order")
    for name in ("show", "approve", "send"):
        commands.add_parser(name).add_argument("number")
    reject = commands.add_parser("reject")
    reject.add_argument("number")
    reject.add_argument("--reason")
    args = parser.parse_args(argv)
    book = OrderBook(args.book)

    try:
        if args.command == "draft":
            source = DataCenterSource(args.data)
            drafts = draft_orders(make_plan(source), source.suppliers())
            for po in drafts:
                po.message, po.message_source = write_message(po)
            added = book.add(drafts)
            print(f"{len(added)} draft orders for {source.today()}:\n")
            for po in added:
                print(_summary(po))
            print("\nRead one with: python -m orders show <number>")
        elif args.command == "list":
            orders = book.all()
            print("\n".join(_summary(po) for po in orders) if orders else "No orders yet.")
        elif args.command == "show":
            print(_detail(book.get(args.number)))
        elif args.command == "approve":
            print(_summary(book.move(args.number, APPROVED)))
        elif args.command == "reject":
            print(_summary(book.move(args.number, REJECTED, args.reason)))
        elif args.command == "send":
            po = book.move(args.number, SENT)
            print(f"Marked sent. Paste this to {po.supplier} on WhatsApp:\n\n{po.message}")
    except (KeyError, ValueError) as error:
        parser.exit(1, f"{error.args[0]}\n")


if __name__ == "__main__":
    main()
