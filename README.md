# GoPhish Parser

## Table of Contents

- [About](#about)
- [Getting Started](#getting_started)
- [Usage](#usage)

## About <a name = "about"></a>

This project provides a parser for GoPhish campaign data, allowing users to
analyze email campaign results, track user interactions, and generate reports.

Features:

- Generate graphical reports of campaign results;
- Localized output in English, Portuguese, and Spanish;
- Timezone support for date/time display;
- Ability to filter out bot clicks using a blacklist;
- Inclusion of additional submitted data from external files (e.g., users who
  submitted data but did not complete MFA and ended up not being recorded in
  GoPhish as "Submitted Data");
- Support for position data to analyze results by user roles.

## Getting Started <a name = "getting_started"></a>

These instructions will get you a copy of the project up and running on your local machine for development and testing purposes. See [deployment](#deployment) for notes on how to deploy the project on a live system.

### Prerequisites

This script was tested with Python 3.14.

You need to export the CSV file containing the GoPhish campaign events data by
going to the GoPhish web interface, selecting the desired campaign, and
clicking on `"Export CSV" > "Raw Events"`.

### Installing

1. Clone the repository:

    ```bash
    git clone https://github.com/y0k4i-1337/gophish_parser.git
    ```

2. Navigate to the project directory:

    ```bash
    cd gophish_parser
    ```

3. Install the required packages:

    ```bash
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    ```

## Usage <a name = "usage"></a>

### Help

```
venv ❯ ./gophish_parser.py -h
usage: gophish_parser.py [-h] {timezones,parse} ...

Parse Gophish events CSV file

positional arguments:
  {timezones,parse}     sub-command help
    timezones           List available timezones
    parse               Parse events file

options:
  -h, --help            show this help message and exit
```

### List Available Timezones

```
venv ❯ ./gophish_parser.py timezones
```

### Parse Events File

```
venv ❯ ./gophish_parser.py parse -h
usage: gophish_parser.py parse [-h] [--lang {en,pt,es}] [--tz TZ] [-b BLACKLIST] [-a ADDITIONAL_DATA] [-p POSITIONS_FILE] [-o OUTPUT_PREFIX] events_file

positional arguments:
  events_file           Path to the events CSV file

options:
  -h, --help            show this help message and exit
  --lang {en,pt,es}     Language for localization (default: en)
  --tz TZ               Timezone for date/time display (default: UTC)
  -b, --blacklist BLACKLIST
                        Path to bot IP blacklist file
  -a, --additional-data ADDITIONAL_DATA
                        Path to additional data with emails to include as submitted data
  -p, --positions-file POSITIONS_FILE
                        Path to positions CSV file with email and position columns
  -o, --output-prefix OUTPUT_PREFIX
                        Output prefix for generated files
```

`--lang` is used to set the localization language when displaying the summary
report and generating graphics.

If you have a text file containing a list of bot IPs (one IP or CIDR per line),
you can use the `--blacklist` option to filter out clicks from those IPs.

The `--additional-data` option allows you to provide a CSV file with additional
emails to be considered as having submitted data, even if they are not
recorded. The file should contain a column named `email`.

The `--positions-file` option allows you to provide a CSV file with `email` and
`position` columns to analyze results by user roles. This will generate
additional graphic showing results by position.
