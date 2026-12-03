def cross_join():
    return "SELECT * FROM products JOIN orders ON true"


def cross_separate_literals():
    return "SELECT * FROM products", "SELECT * FROM orders"


def cross_multiple_statements():
    return "SELECT * FROM products; SELECT * FROM orders"


def cross_later_tables():
    return "SELECT * FROM product_reviews JOIN warehouses ON true"


def cross_write():
    return "INSERT INTO payments SELECT * FROM orders"


def cross_postgres():
    return 'SELECT DISTINCT ON (id) id FROM public."ORDERS" JOIN stock_levels USING (id) WHERE id = %(id)s'


async def cross_async():
    return "DELETE FROM orders WHERE id IN (SELECT id FROM payments)"


class Queries:
    def cross_method(self):
        return "UPDATE products SET id = orders.id FROM orders"


def plain_nested():
    def cross_closure():
        return "SELECT * FROM payments JOIN ledger ON true"
    return cross_closure


def clean_single():
    return "SELECT * FROM products"


def clean_same_domain():
    return "SELECT * FROM customers JOIN order_items USING (id)"


def clean_keyword_overlap_within_domain():
    return "SELECT * FROM product_categories JOIN products USING (id)"


def clean_cte():
    return "WITH orders AS (SELECT * FROM products) SELECT * FROM orders"


def clean_unmapped():
    return "SELECT * FROM oddities JOIN stock_orders ON true JOIN products ON true"


def clean_outer():
    def clean_inner():
        return "SELECT * FROM payments"
    return "SELECT * FROM orders", clean_inner


def clean_orm():
    return models.Order.select().join(models.Stock)


def clean_dynamic(table):
    return f"SELECT * FROM {table}"


def clean_default(query="SELECT * FROM products JOIN payments ON true"):
    return "Writing Python strings is fun."
