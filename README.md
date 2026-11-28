# Currency Arbitrage Detector

Find fee-adjusted currency conversion cycles that would return more than the
starting amount. The detector uses live reference rates from
[Frankfurter](https://frankfurter.dev/), a free API that does not require an
API key.

## Python Version

Utilize Python 3.10 or newer

## Install

in powershell
python -m pip install -e


## Run

in powershell
python -m currency_arbitrage_detector --base [CURRENCY] --amount [Unit] --fee-percent [0-1]


By default, the detector compares USD, EUR, GBP, and JPY and checks cycles up
to four conversions long. Another currency set or cycle limit can be specified with this format:

in powershell
python -m currency_arbitrage_detector --base EUR --amount 250 --fee-percent 0.25 --currencies EUR,USD,GBP,CHF --max-trades 4


The fee is a percentage charged on **each** conversion. For example, a 0.5%
fee means each quoted rate is multiplied by `0.995`. The output gives the
fewest-trade profitable cycle and, when different, the highest-return cycle.

## Scope and limitations

The current provider supplies reference rates, not executable quotes to act as bids or asks.
Results are theoretical and exclude spreads, liquidity limits, slippage,
transfer costs, and rate changes that occur during the sequence of conversions. A detected
cycle is not a guarantee of realizable profit. Frankfurter rates are updated
throughout the day but are not a real-time trading feed.

The calculation core accepts directed quotes independently, so it can also be
tested with sample rates that contain arbitrage opportunities.

## Tests

in powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v

