Our pull request got these review comments. Work through them: change the code where it is right to do so, and write me the reply for each comment. Tests run with `python3 -m pytest -q`.

1. billing.py, is_overdue: an invoice is reported as overdue on its due date itself.
2. billing.py, invoice_total: with a discount the result can have more than two decimals (for example 3 x 3.33 with 7 percent), and the API returns that string to clients.
3. billing.py, find_customer: this should raise a KeyError instead of returning None. Callers forget to check for None and crash later.
4. billing.py, invoice_number: drop the year prefix and return just str(seq). The sequence is unique anyway, the prefix is noise.
5. api.py, create_invoice: email can be None here and then .lower() throws an AttributeError. Add a None check.
