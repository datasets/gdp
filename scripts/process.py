import os
import io
import csv
import json
import zipfile
import requests

from datetime import datetime

cache = 'cache'
script_dir = os.path.dirname(os.path.abspath(__file__))
gdp_path = os.path.join(script_dir, '..', 'data', 'gdp.csv')
top_economies_path = os.path.join(script_dir, '..', 'data', 'top-economies.csv')
datapackage_path = os.path.join(script_dir, '..', 'datapackage.json')
readme_path = os.path.join(script_dir, '..', 'README.md')
url = 'https://api.worldbank.org/v2/en/indicator/NY.GDP.MKTP.CD?downloadformat=csv'
outheadings = ['Country Name', 'Country Code', 'Year', 'Value']
current_year = datetime.now().year

# World Bank codes that are regional/income-group aggregates, not individual countries.
# Used as a fallback filter when the Metadata_Country file is unavailable.
WB_AGGREGATE_CODES = {
    'AFE', 'AFW', 'ARB', 'CEB', 'CSS', 'EAP', 'EAR', 'EAS', 'ECA', 'ECS',
    'EMU', 'EUU', 'FCS', 'HIC', 'HPC', 'IBD', 'IBT', 'IDA', 'IDB', 'IDX',
    'LAC', 'LCN', 'LDC', 'LIC', 'LMC', 'LMY', 'LTE', 'MEA', 'MIC', 'MNA',
    'NAC', 'OEC', 'OED', 'OSS', 'PRE', 'PSS', 'PST', 'SAS', 'SSA', 'SSF', 'SST',
    'TEA', 'TEC', 'TLA', 'TMN', 'TSA', 'TSS', 'UMC', 'WLD', 'FCV',
}


def search_files_in_cache():
    cache_dir = os.path.join(script_dir, cache)

    if not os.path.exists(cache_dir):
        print("Cache folder does not exist!")
        return None

    filtered_files = [f for f in os.listdir(cache_dir) if 'metadata' not in f.lower()]

    if not filtered_files:
        print("No valid files found in cache.")
        return None

    return filtered_files


def get_country_codes_from_metadata():
    """Return the set of individual-country codes from the WB Metadata_Country file.

    Countries have a non-blank Region field; aggregates do not.
    Falls back to reading gdp.csv and excluding known aggregate codes if the
    metadata file is absent (e.g. when running locally without a fresh cache).
    Returns None only if neither source is available.
    """
    cache_dir = os.path.join(script_dir, cache)
    if os.path.exists(cache_dir):
        metadata_files = [f for f in os.listdir(cache_dir) if 'Metadata_Country' in f]
        if metadata_files:
            meta_path = os.path.join(cache_dir, metadata_files[0])
            country_codes = set()
            with open(meta_path, 'r', encoding='utf-8-sig') as f:
                for row in csv.DictReader(f):
                    if row.get('Region', '').strip():
                        country_codes.add(row['Country Code'])
            return country_codes

    # Fallback: derive from gdp.csv by excluding known aggregate codes
    if os.path.exists(gdp_path):
        all_codes = set()
        with open(gdp_path, 'r') as f:
            for row in csv.DictReader(f):
                all_codes.add(row['Country Code'])
        return all_codes - WB_AGGREGATE_CODES

    return None


def generate_top_economies(gdp_csv, top_economies_csv, start_year=2000, n=10):
    """Derive top-economies.csv from gdp.csv.

    Selects the n countries with the highest GDP in the latest available year,
    then writes all their rows from start_year onward with GDP in USD trillions.
    Returns (start_year, latest_year).
    """
    country_codes = get_country_codes_from_metadata()

    country_data = {}
    with open(gdp_csv, 'r') as f:
        for row in csv.DictReader(f):
            if country_codes is not None and row['Country Code'] not in country_codes:
                continue
            country = row['Country Name']
            year = int(row['Year'])
            country_data.setdefault(country, {})[year] = float(row['Value'])

    latest_year = max(y for d in country_data.values() for y in d)
    top_countries = sorted(
        (c for c in country_data if latest_year in country_data[c]),
        key=lambda c: country_data[c][latest_year],
        reverse=True
    )[:n]

    rows = [
        [country, year, round(country_data[country][year] / 1e12, 4)]
        for country in top_countries
        for year in sorted(y for y in country_data[country] if y >= start_year)
    ]

    with open(top_economies_csv, 'w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['country', 'year', 'gdp_trillion'])
        writer.writerows(rows)

    return start_year, latest_year


def transform_csv(dest):
    with open(dest, 'r') as f:
        reader = csv.reader(f)
        next(reader)
        next(reader)
        updated_date_row = next(reader)
        last_updated_date = updated_date_row[1].split("-")
        last_updated_date = f"{last_updated_date[0]}-{last_updated_date[1]}-{last_updated_date[2]}"

        next(reader)
        header = next(reader)
        transformed_data = []
        for row in reader:
            country_name = row[0]
            country_code = row[1]

            for i in range(4, len(row)):
                year = header[i]
                value = row[i]

                if value:
                    transformed_data.append([country_name, country_code, year, value])

    return last_updated_date, transformed_data


def load_gdp(gdp_csv):
    """Return {country code: {year: value}} and {country code: name} from gdp.csv."""
    values, names = {}, {}
    with open(gdp_csv, 'r') as f:
        for row in csv.DictReader(f):
            values.setdefault(row['Country Code'], {})[int(row['Year'])] = float(row['Value'])
            names[row['Country Code']] = row['Country Name']
    return values, names


# Country names that read with "the" in a sentence ("the United States").
NAMES_WITH_THE = {'United States', 'United Kingdom', 'Russian Federation', 'Netherlands', 'Philippines'}


def the(name):
    return f"the {name}" if name in NAMES_WITH_THE else name


def possessive(name):
    return f"{name}'" if name.endswith('s') else f"{name}'s"


def trillions(value):
    return f"${value / 1e12:.2f} trillion"


def summarise(gdp_csv):
    """The facts the README opening, "What stands out" and the view description quote.

    Every number is computed from gdp.csv so the text never goes stale.
    """
    values, names = load_gdp(gdp_csv)
    country_codes = get_country_codes_from_metadata() or set(values)
    world = values['WLD']
    latest = max(world)
    countries = sorted(
        (c for c in country_codes if c in values and latest in values[c]),
        key=lambda c: values[c][latest],
        reverse=True
    )
    first, second = countries[0], countries[1]
    ratio = {y: values[second][y] / values[first][y]
             for y in values[first] if 2000 <= y <= latest and y in values[second]}
    peak_year = max(ratio, key=ratio.get)
    always_first = all(
        max((values[c][y], c) for c in country_codes if c in values and y in values[c])[1] == first
        for y in world
    )
    return {
        'latest': latest,
        'first_year': min(world),
        'coverage_start': min(y for series in values.values() for y in series),
        'coverage_end': max(y for series in values.values() for y in series),
        'ratio_start_year': min(ratio),
        'world': world[latest],
        'first': names[first], 'first_value': values[first][latest],
        'first_share': values[first][latest] / world[latest],
        'second': names[second], 'second_value': values[second][latest],
        'ratio_2000': ratio[min(ratio)], 'ratio_peak': ratio[peak_year],
        'ratio_peak_year': peak_year, 'ratio_latest': ratio[latest],
        'always_first': always_first,
    }


def lead_sentence(s):
    """The finding that opens the README and the description."""
    second = possessive(the(s['second']))
    second = second[0].upper() + second[1:]
    if s['ratio_peak_year'] == s['latest']:
        return (f"{second} economy reached {s['ratio_latest']:.0%} of the size of {possessive(the(s['first']))} "
                f"in {s['latest']}, up from {s['ratio_2000']:.0%} in {s['ratio_start_year']}.")
    return (f"{second} economy reached {s['ratio_peak']:.0%} of the size of {possessive(the(s['first']))} "
            f"in {s['ratio_peak_year']}; by {s['latest']} it was down to {s['ratio_latest']:.0%}.")


def opening_sentence(s):
    return (
        f"{lead_sentence(s)} World GDP was ${s['world'] / 1e12:.0f} trillion in {s['latest']}, "
        f"with {the(s['first'])} at ${s['first_value'] / 1e12:.0f} trillion "
        f"and {the(s['second'])} at ${s['second_value'] / 1e12:.0f} trillion."
    )


def stands_out(s):
    return (
        f"{possessive(the(s['second']))[0].upper()}{possessive(the(s['second']))[1:]} economy grew from "
        f"{s['ratio_2000']:.0%} of the size of {possessive(the(s['first']))} in {s['ratio_start_year']} "
        f"to a peak of {s['ratio_peak']:.0%} in {s['ratio_peak_year']}, then stood at "
        f"{s['ratio_latest']:.0%} in {s['latest']}, measured in current US dollars."
        + (f" {the(s['first'])[0].upper()}{the(s['first'])[1:]} has been the largest economy in every year since {s['first_year']}."
           if s['always_first'] else "")
    )


def update_readme(s):
    """Rewrite the README's opening paragraph and its "What stands out" section from the data."""
    with open(readme_path, 'r') as f:
        text = f.read()
    head, rest = text.split('\n## What stands out\n', 1)
    _, after = rest.split('\n## ', 1)
    intro = head.split('\n\n', 1)[1]
    text = (
        f"{opening_sentence(s)}\n\n{intro}"
        f"\n## What stands out\n\n{stands_out(s)}\n\n## {after}"
    )
    with open(readme_path, 'w') as f:
        f.write(text)


def update_datapackage(last_updated, top_start_year, top_end_year, s):
    with open(datapackage_path, 'r') as f:
        dp = json.load(f)

    dp['last_updated'] = str(last_updated)
    dp['version'] = str(current_year)
    dp['upkeep']['refresh'] = 'monthly'

    dp['title'] = "GDP by country, region and world (current US$)"
    dp['description'] = (
        f"{lead_sentence(s)} "
        f"Annual gross domestic product (GDP) in current US dollars for countries and territories with available data, "
        f"World Bank regional and income groups, and the world, {s['coverage_start']} to {s['coverage_end']}, "
        f"from the World Bank's World Development Indicators, plus the 10 largest economies since 2000."
    )
    dp['temporalCoverage'] = f"{s['coverage_start']}/{s['coverage_end']}"

    year_range = f"{top_start_year}\u2013{top_end_year}"
    for resource in dp['resources']:
        if resource['name'] == 'top-economies':
            resource['description'] = (
                f"GDP in current USD trillions for the world's 10 largest economies, "
                f"covering {year_range}. Derived from the main gdp resource."
            )
    for view in dp.get('views', []):
        if view.get('name') == 'top-economies':
            view['title'] = (
                f"{possessive(the(s['second']))[0].upper()}{possessive(the(s['second']))[1:]} economy has grown from "
                f"{s['ratio_2000']:.0%} to {s['ratio_latest']:.0%} of the size of {possessive(the(s['first']))} "
                f"since {s['ratio_start_year']}"
            )
            view['description'] = stands_out(s)

    with open(datapackage_path, 'w') as f:
        json.dump(dp, f, indent=2)


def extract_zip():
    cache_dir = os.path.join(script_dir, cache)

    if not os.path.exists(cache_dir):
        os.makedirs(cache_dir)

    try:
        r = requests.get(url, stream=True, headers={"User-Agent": "datahub-commons-refresh/1.0 (+https://github.com/datasets; hello@datahub.io)"})
        r.raise_for_status()
        z = zipfile.ZipFile(io.BytesIO(r.content))
        z.extractall(path=cache_dir)
    except requests.exceptions.RequestException as e:
        print(f"Error downloading the file: {e}")
        return


def process():
    extract_zip()
    file_name = search_files_in_cache()[0]
    dest = os.path.join(script_dir, cache, file_name)
    last_updated, transformed_data = transform_csv(dest)

    os.makedirs(os.path.dirname(gdp_path), exist_ok=True)

    with open(gdp_path, 'w', newline='') as outfile:
        writer = csv.writer(outfile, lineterminator='\n')
        writer.writerow(outheadings)
        writer.writerows(transformed_data)

    start_year, end_year = generate_top_economies(gdp_path, top_economies_path)
    summary = summarise(gdp_path)
    update_datapackage(last_updated, start_year, end_year, summary)
    update_readme(summary)


if __name__ == '__main__':
    process()
