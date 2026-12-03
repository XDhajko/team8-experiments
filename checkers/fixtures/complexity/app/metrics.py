"""Fixture module.

This documentation does not add code lines.
"""

# Comments are excluded.
def complex_if(x):
    if x:
        return 1


def complex_for(items):
    for item in items:
        print(item)


def complex_while(x):
    while x:
        x -= 1


def complex_boolean(x, y):
    return x and y


def complex_try():
    try:
        risky()
    except ValueError:
        pass


def complex_conditional(x):
    return 1 if x else 0


def complex_comprehension(xs):
    return [x for x in xs if x]


def complex_assert(x):
    assert x


async def complex_async(xs):
    async for x in xs:
        print(x)


class Metrics:
    def complex_method(self, x):
        if x:
            return

    def clean_method(self):
        return 0


def clean_nested():
    def clean_inner():
        return 0
    return clean_inner


def clean_docstring():
    """Function documentation."""
    return 0


def clean_comment():
    return 0  # inline comment


def clean_string():
    return """Two lines of
assigned data."""


def clean_expression():
    return 1 + 1


def clean_generator():
    yield 1


async def clean_async():
    return await work()


def clean_multiple_statements():
    x = 1; return x
