"""Optional checks of transfer assumptions against synthetic, unapproved examples."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from commons_engine import Engine, VERSION, parse

EXAMPLES = "cc2bf57333fb22e8fbce9ecf19bb65c72890cc9ce8f64aa66ca95afa973eef06"


def check(path):
    with Path(path).open("rb") as handle:
        raw = handle.read(2 * 1024 * 1024)
    if VERSION != "1.2.0" or sha256(raw).hexdigest() != EXAMPLES:
        raise ValueError("expected the Atlas examples pin and Commons Engine 1.2.0")
    count = 0
    with ZipFile(BytesIO(raw)) as archive:
        projects = parse(archive.read("inventory.json"))["projects"]

        def probe(op, inputs, expected, repo="integration-index"):
            nonlocal count
            key = projects[repo]["operations"][op]
            document = parse(archive.read(f"{repo}/{op}/knowledge.json"))
            engine = Engine(document, sha256=key["document"])
            answer = engine.run(op, id="premise", **inputs)
            if (answer["identity"]["approval"] is not None or answer["status"] == "qualified" or
                    answer["value"] is not expected):
                raise AssertionError(f"Unexpected synthetic result for {op}")
            count += 1

        transfer = dict(sender="book-2", receiver="ledger-3", operation="post",
                        permitted=True, preservesKey=True, count=20)
        for change, expected in [
            ({}, True), (dict(sender="ledger-3", receiver="book-2"), False),
            (dict(count=0), False), (dict(count=50), True), (dict(count=51), False),
            (dict(permitted=False), False), (dict(preservesKey=False), False),
        ]:
            probe("transfer", dict(transfer, **change), expected)
        signature = dict(destination="ledger-3", command="post", unboundRequired=0,
                         parameters=["order-id", "entries", "memo"], revision=4)
        for revision in (1, 2, 4, 5, 6):
            probe("bind-call-signature", dict(signature, revision=revision), 2 <= revision < 6)
        for change in (dict(destination="book-2"), dict(command="read"), dict(unboundRequired=1),
                       dict(parameters=["entries"]), dict(parameters=["order-id"])):
            probe("bind-call-signature", dict(signature, **change), False)
        for age in (40, 59, 60, 119, 120):
            probe("retry", dict(link="post-v1", sameKey=True, sameBody=True, age=age), age < 120)
            probe("duplicate-possible", dict(replyLost=True, delay=age, sameKey=True),
                  age >= 60, "failure-index")
        for revision in (3, 4, 6, 7, 8):
            probe("deployment-listed", dict(adapter="sync-2", host="abi-a", path="native",
                                            revision=revision), 4 <= revision <= 7)
        adapter = dict(adapter="sync-2", engine="vm-4", host="abi-a",
                       enabled=["jit"], modules=["stream"], build=9)
        for build in (6, 7, 9):
            probe("adapter-mode-enabled", dict(adapter, build=build), build >= 7)
        for change in (dict(enabled=["interpreter"]), dict(modules=["core"]), dict(host="abi-b")):
            probe("adapter-mode-enabled", dict(adapter, **change), False)
        for host in ("abi-a", "abi-b"):
            probe("execute", dict(engine="vm-4", host=host, mode="jit", edition="lang-2"),
                  host == "abi-a", "runtime-index")
    return count


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("examples", type=Path)
    print(check(parser.parse_args().examples), "unqualified fixture outcomes verified")
