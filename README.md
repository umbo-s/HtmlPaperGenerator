# HTML Generator - Paper Entry Tool

HTML Generator is an **offline application** built with **TTK** that allows you to easily create HTML entries for papers. Each entry is generated with incremented elements and can include a screenshot at the end.

## Features

- Generate HTML entries for papers with automatically incremented elements
- Read an **Excel file** containing paper data and populate HTML entries automatically
- Save output in a `.txt` file
- Option to add a screenshot for each entry
- Fully offline, no internet connection required

## Excel Input

The application reads an Excel file where each row represents a paper. The expected columns (or aliases) are:

| Field    | Possible Column Names                           |
|----------|------------------------------------------------|
| index    | `index`, `id`, `ref`                           |
| authors  | `authors`, `author`                            |
| title    | `title`                                        |
| venue    | `venue`, `conference`, `proceedings`          |
| abbrev   | `abbrev`, `venue_abbrev`, `short`             |
| location | `location`, `city`, `place`                   |
| date     | `date`, `when`                                |
| doi      | `doi`                                         |
| ranking  | `ranking`, `score`                            |

The tool will automatically map the available columns to the required fields and populate the HTML entries accordingly.

## Installation

> ⚠️ **Currently, this release is available for Linux only.**  
> Windows version will be available soon.

1. Download the Linux executable from the [releases page](https://github.com/umbo-s/HtmlPaperGenerator/releases).
2. Make the file executable:
   ```bash
   chmod +x PaperHTMLGenerator
    ```
   ## Run the application
   ```bash
   ./PaperHTMLGenerator
    ```
## Usage

1. Launch the application.
2. Select the Excel file containing your paper data.
3. The application will create HTML entries and save them to an output `.txt` file.
4. Optionally, add a screenshot in the designated section.

## Upcoming Features

- Windows version
- Support for additional output formats

## Releases

Download the latest Linux release [here](#).