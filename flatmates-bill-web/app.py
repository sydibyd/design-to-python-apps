"""Flatmates Bill as a Flask web app: Home Page -> Bill Form Page -> Results Page.

Bill, Flatmate and PdfReport come from the flatmates-bill app next to this folder.
"""

import re
import sys
import uuid
from pathlib import Path

from flask import Flask, abort, render_template, request, send_from_directory, url_for
from flask.views import MethodView

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "flatmates-bill"))

from flat import Bill, Flatmate  # noqa: E402
from reports import PdfReport  # noqa: E402

REPORTS_DIR = HERE / "reports"

app = Flask(__name__)


class HomePage(MethodView):
    def get(self):
        return render_template("index.html")


class BillFormPage(MethodView):
    def get(self):
        return render_template("bill_form.html", form={}, error=None)


class ResultsPage(MethodView):
    def post(self):
        form = request.form
        try:
            bill, flatmate1, flatmate2 = read_bill_form(form)
        except ValueError as error:
            return render_template("bill_form.html", form=form, error=str(error)), 400

        pays1 = flatmate1.pays(bill, flatmate2)
        pays2 = round(bill.amount - pays1, 2)  # the rest, so the shares add up exactly

        filename = f"{slug(bill.period)}-{uuid.uuid4().hex[:8]}.pdf"
        PdfReport(REPORTS_DIR / filename).generate(flatmate1, flatmate2, bill)

        total_days = flatmate1.days_in_house + flatmate2.days_in_house
        rows = [(flatmate1, pays1), (flatmate2, pays2)]
        return render_template("results.html", bill=bill, rows=rows, total_days=total_days,
                               pdf_url=url_for("report", filename=filename))


def read_bill_form(form):
    """Return (bill, flatmate1, flatmate2) from the form, or raise ValueError
    with a message the user can act on."""
    try:
        amount = float(form.get("amount", ""))
    except ValueError:
        raise ValueError("Enter the bill amount as a number, e.g. 120.") from None
    period = form.get("period", "").strip()
    if not period:
        raise ValueError("Enter the bill period, e.g. March 2026.")
    flatmates = []
    for n, label in (("1", "first"), ("2", "second")):
        name = form.get(f"name{n}", "").strip()
        if not name:
            raise ValueError(f"Enter the {label} flatmate's name.")
        try:
            days = int(form.get(f"days{n}", ""))
        except ValueError:
            raise ValueError(f"Days in the house for {name} must be a whole number.") from None
        flatmates.append(Flatmate(name, days))  # raises if days < 0
    bill = Bill(amount, period)  # raises if amount <= 0
    flatmates[0].pays(bill, flatmates[1])  # raises if both have zero days
    return bill, flatmates[0], flatmates[1]


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "report"


@app.route("/reports/<filename>")
def report(filename):
    if not re.fullmatch(r"[a-z0-9-]+\.pdf", filename):
        abort(404)
    return send_from_directory(REPORTS_DIR, filename, as_attachment=True,
                               download_name="flatmates-bill-" + filename.rsplit("-", 1)[0] + ".pdf")


app.add_url_rule("/", view_func=HomePage.as_view("home"))
app.add_url_rule("/bill", view_func=BillFormPage.as_view("bill_form"))
app.add_url_rule("/results", view_func=ResultsPage.as_view("results"))


if __name__ == "__main__":
    app.run(debug=True)
