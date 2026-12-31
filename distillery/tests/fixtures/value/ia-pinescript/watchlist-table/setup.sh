mkdir -p "$1"; cd "$1"; git init -q
printf 'NASDAQ:%s\n' AAPL MSFT NVDA AMZN META GOOGL AVGO TSLA COST NFLX AMD ADBE PEP CSCO QCOM INTU AMAT TXN AMGN ISRG BKNG > symbols.txt
printf 'NYSE:%s\n' JPM V MA UNH HD PG KO MRK ABBV CVX WMT MCD CAT GE IBM AXP GS DIS NKE LOW >> symbols.txt
printf 'XETR:%s\n' SAP SIE ALV MUV2 >> symbols.txt
git add -A; git commit -qm "Symbols"
