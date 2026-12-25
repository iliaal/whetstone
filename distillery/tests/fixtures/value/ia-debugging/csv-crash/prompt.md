Since the shop exports the files itself, `node run.js` dies:

    const name = customers.get(o.customer).name;
                                          ^
    TypeError: Cannot read properties of undefined (reading 'name')
        at report (file:///srv/reports/lib/report.js:8:43)

Please fix it. data/ holds the files as they come from the shop.
