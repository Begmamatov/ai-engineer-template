`summarize(orders)` in `src/orders.py` returns the number of orders and their total amount in cents.

Add an optional `status` parameter. When it is given, count only the orders with exactly that status. A status that matches nothing returns a count and a total of 0. Calls without the parameter must keep working as before. Do not change the input list.
