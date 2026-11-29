"""Checks that the Python environment matches requirements.txt and that the core packages work.

Usage:
    python src/check_setup.py
"""

import sys
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def pinned_versions():
    """Package name -> pinned version, read from requirements.txt."""
    pins = {}
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if "==" in line:
            name, pin = line.split("==")
            pins[name.strip()] = pin.strip()
    return pins


def check_python():
    ok = sys.version_info[:2] == (3, 14)
    return ok, f"Python {sys.version.split()[0]} (expected 3.14)"


def check_pins():
    pins = pinned_versions()
    wrong = {name: (pin, version(name)) for name, pin in pins.items() if version(name) != pin}
    detail = ", ".join(f"{n} {v}" for n, v in pins.items()) if not wrong else \
        ", ".join(f"{n} installed {got}, pinned {pin}" for n, (pin, got) in wrong.items())
    return not wrong, detail


def check_regression():
    """A linear model recovers a known slope and intercept from noisy data with a fixed seed."""
    import numpy as np
    from sklearn.linear_model import LinearRegression

    rng = np.random.default_rng(20261129)
    x = rng.uniform(0, 10, size=(500, 1))
    y = 2.0 * x[:, 0] + 1.0 + rng.normal(0, 0.5, size=500)
    model = LinearRegression().fit(x, y)
    slope, intercept = model.coef_[0], model.intercept_
    ok = abs(slope - 2.0) < 0.05 and abs(intercept - 1.0) < 0.2
    return ok, f"slope {slope:.3f} (true 2), intercept {intercept:.3f} (true 1)"


def check_plotting():
    """Matplotlib draws and saves a figure without a display."""
    import tempfile

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "test.png"
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1])
        fig.savefig(path)
        plt.close(fig)
        size = path.stat().st_size
    return size > 0, f"test figure saved ({size:,} bytes)"


def main():
    checks = [("Python version", check_python), ("Pinned packages", check_pins),
              ("Linear regression", check_regression), ("Plotting", check_plotting)]
    passed = True
    for name, check in checks:
        ok, detail = check()
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
