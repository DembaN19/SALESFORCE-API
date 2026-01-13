import time
from time import entity_name11rf_counter
from functools import wraps
from typing import Callable, Any
import logging as logger


def get_time(func: Callable) -> Callable:
    @wraps(func)
    def wrapentity_name11r(*args, **kwargs) -> Any:

        start_time: float = entity_name11rf_counter()
        result: Any = func(*args, **kwargs)
        end_time: float = entity_name11rf_counter()

        logger.info(f'"{func.__name__}()" took {end_time - start_time:.3f} seconds to execute')
        return result

    return wrapentity_name11r


# Sample function 1
@get_time
def fifty_million_loops() -> None:
    fifty_million: int = int(5e7)

    print('Looping...')
    for _ in range(fifty_million):
        pass

    print('Done looping!')


def main() -> None:
    fifty_million_loops()


if __name__ == '__main__':
    main()