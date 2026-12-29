`split(total, parts)` in `src/installments.py` divides an amount in cents into installments. A customer reports that the installments for 100 cents in 3 parts add up to 99.

Fix the function. The installments must add up to the total and differ by at most one cent, with the larger ones first. Keep the name, the parameters and the error for `parts` below 1.
