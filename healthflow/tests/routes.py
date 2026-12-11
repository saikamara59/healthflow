"""Every route the app serves, for tests that check all of them.

FastAPI 0.165 stopped flattening included routers into `app.routes`: each
`include_router` call now adds one lazy `_IncludedRouter` entry, so iterating
`app.routes` finds almost none of the API. A test that walks `app.routes`
directly passes without checking anything. This walks included routers on
any FastAPI version: older ones never have `effective_route_contexts`.
"""
from collections.abc import Iterator

from starlette.routing import BaseRoute


def registered_routes(routes) -> Iterator[BaseRoute]:
    for route in routes:
        contexts = getattr(route, "effective_route_contexts", None)
        if contexts is None:
            yield route
        else:
            for context in contexts():
                yield context.original_route
