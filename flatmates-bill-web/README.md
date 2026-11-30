# Flatmates Bill (web)

The [Flatmates Bill](../flatmates-bill) app as a website, built with [Flask](https://flask.palletsprojects.com/). You fill in a form, see how much each flatmate pays, and download the PDF report.

![Home page, bill form page and results page](examples/pages.png)

## Design

Three pages, from the sketches in [`sketches/`](sketches) and [`design.txt`](design.txt):

| Page | Sketch | Class | URL | What's on it |
|------|--------|-------|-----|--------------|
| Home page | [home-page.png](sketches/home-page.png) | `HomePage` | `/` | Page title, website description, link to the bill form |
| Bill form page | [bill-form-page.png](sketches/bill-form-page.png) | `BillFormPage` | `/bill` | Page title, description, bill amount and period, both flatmates' names and days, **Calculate** |
| Results page | [results-page.png](sketches/results-page.png) | `ResultsPage` | `/results` | What each flatmate pays, link to download the PDF |

Each page is a Flask class-based view (`MethodView`): `HomePage.get()` and `BillFormPage.get()` show their page, and the form sends its data to `ResultsPage.post()`.

The calculation and the PDF reuse the code from [`flatmates-bill`](../flatmates-bill): `Bill`, `Flatmate` and `PdfReport` are imported from that folder, not copied. Fixing them there fixes both apps.

## How it works

1. **Calculate** sends the form to `/results`.
2. `ResultsPage.post()` checks the form. If something is wrong, you go back to the form with a message saying what to fix, and what you typed is kept.
3. It works out the split: the first flatmate pays `Flatmate.pays()`, and the second pays the rest, so the two always add up to the bill.
4. `PdfReport.generate()` writes the PDF to `reports/`, and the page links to it.

## Files

| File | Purpose |
|------|---------|
| `app.py` | The Flask app and the `HomePage`, `BillFormPage` and `ResultsPage` classes |
| `templates/` | HTML for each page (`index.html`, `bill_form.html`, `results.html`) plus the shared layout (`base.html`) |
| `static/style.css` | Styles |
| `tests/` | Tests for all three pages, form errors and the PDF download |
| `sketches/` | Your page sketches |

## Run it on Ubuntu

This app needs the `flatmates-bill` folder next to it, which it has when you clone the whole repository.

Set up once, from this folder:

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

Start the website:

```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser. The site runs only on your computer. Press `Ctrl+C` in the terminal to stop it.

**Tests:**

```bash
pip install pytest
```

```bash
python -m pytest tests
```
