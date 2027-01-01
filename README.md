World GDP was $119 trillion in 2025, with the United States at $31 trillion and China at $19 trillion. China's economy reached 77% of the size of the United States' in 2021; by 2025 it was down to 63%.

Annual gross domestic product (GDP) in current US dollars for countries and territories with available data, World Bank regional and income groups, and the world, from 1960, as published by the World Bank (indicator NY.GDP.MKTP.CD), plus a ready-made file of the 10 largest economies since 2000.

## What stands out

China's economy grew from 12% of the size of the United States' in 2000 to a peak of 77% in 2021, then stood at 63% in 2025, measured in current US dollars. The United States has been the largest economy in every year since 1960.

## Stories from this data

- [Extreme poverty was ending. Why has it stalled?](https://datahub.io/blog/poverty-stall): For a generation the share of people living on less than $3 a day fell by about a point a year. In the seven years since 2019 it has fallen by one point in all. The biggest reason is that East Asia has few very poor people left.

## Data

`data/gdp.csv` (resource `gdp-annual`): one row per country or group per year; years with no value are left out.

- `Country Name`: country, region or income group name as the World Bank gives it (text).
- `Country Code`: World Bank three-letter economy or group code, generally matching ISO 3166-1 alpha-3 for countries, with exceptions such as `XKX` (Kosovo) and `CHI` (Channel Islands); `WLD` is the world and `EUU` the European Union.
- `Year`: calendar year (YYYY).
- `Value`: GDP in current US dollars (not adjusted for inflation).

`data/top-economies.csv` (resource `top-economies`, used by the chart): the 10 largest economies in the latest year, from 2000 onward.

- `country`: country name (text).
- `year`: calendar year (YYYY).
- `gdp_trillion`: GDP in trillions of current US dollars, rounded to 4 decimals.

## Caveats

- Current US dollars are not adjusted for inflation, and countries' values are converted at market exchange rates, so a currency's rise or fall moves its GDP even when output does not change. For growth or living standards use the World Bank's [constant-price][constant] or [PPP][ppp] series instead (also [constant LCU][lcu]).
- `gdp.csv` mixes countries with regional and income groups, so do not add up its rows; use `WLD` for the world total.
- The World Bank revises past years, so earlier values can change from one refresh to the next.

## Source and licence

World Bank, World Development Indicators, [GDP (current US$), NY.GDP.MKTP.CD][current], which in turn cites World Bank national accounts data and OECD National Accounts data files.

Licence: [Creative Commons Attribution 4.0][ccby] (CC BY 4.0), the licence under which the World Bank publishes the data. Attribution: World Bank, World Development Indicators.

## Cite as

World Bank, World Development Indicators, GDP (current US$), indicator NY.GDP.MKTP.CD. Packaged by DataHub, https://datahub.io/core/gdp.

## Upkeep

Updated monthly: a GitHub Actions job runs `scripts/process.py` on the first of each month, which downloads the latest World Bank file, rebuilds both CSVs, and rewrites the opening sentence, "What stands out" and the chart text from the data.

[constant]: https://data.worldbank.org/indicator/NY.GDP.MKTP.KD
[current]: https://data.worldbank.org/indicator/NY.GDP.MKTP.CD
[ppp]: https://data.worldbank.org/indicator/NY.GDP.MKTP.PP.KD
[lcu]: https://data.worldbank.org/indicator/NY.GDP.MKTP.KN
[ccby]: https://creativecommons.org/licenses/by/4.0/
