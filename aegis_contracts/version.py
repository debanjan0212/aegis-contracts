"""The contract version. It changes only when a shape changes in a way old code cannot read."""

CONTRACT = 1

# A service accepts the current version and the one before it. There is no version before 1.
SUPPORTED = (1,)


def supported(version: int) -> bool:
    return version in SUPPORTED
