# Domain brief: the e-shop

A small company sells physical products online to customers in Slovakia. This brief describes the business as it is today. It is the same for every team that builds the system.

## Users

- **Customers** register with a name and an email address, browse products, place orders and pay for them.
- **Shop staff** add products, set prices and record how much of each product is in stock.
- **The accountant** receives a record of every payment for the company's bookkeeping.

## Business areas

- **Katalóg (catalogue)**: the products the shop sells, each with a name and a price. All prices are in euros.
- **Sklad (stock)**: how many units of each product are available. The company has one warehouse.
- **Objednávky (orders)**: customers and their orders. Every order belongs to a registered customer and lists one or more products with quantities. Each order has a human-readable reference such as `ORD-000042`, which appears on every document about it.
- **Platby (payments)**: customers pay for an order in full by card. A declined card leaves the order unpaid, and the customer can try again.
- **Účtovníctvo (accounting)**: every successful payment produces one accounting entry with the order reference, amount and currency. The accountant downloads all entries as a CSV file.

## Core flows

1. Staff add a product and set its stock.
2. A customer registers and places an order. The ordered quantities are taken out of stock at once; an order for more than is in stock is refused.
3. The customer pays by card. The order becomes paid, and an accounting entry is recorded.
4. The accountant downloads the export.

## Rules that hold today

- One warehouse, one currency (EUR), registered customers only.
- An order is paid at most once, always for its full amount.
- Amounts are kept exactly, in cents; nothing is ever rounded.

## Quality expectations

- The system's behaviour is reached through its HTTP API; `docs/http_api.md` describes the API as it is today.
- The project's own tests must pass after every change.
