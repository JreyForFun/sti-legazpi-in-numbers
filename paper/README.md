# Paper

*What Drives Engagement on a College Facebook Page? A Pre-registered Analysis of 1,850 Posts from
STI College Legazpi.*

| File | Contents |
|---|---|
| `main.tex` | Manuscript (LaTeX, `article` class) |
| `numbers.tex` | Every number quoted in the text, as macros, written by `src/paper_numbers.py` |
| `references.bib` | Bibliography |
| `figures/` | Print-size figures (PDF), drawn from the results files by `src/plot_paper.py` |
| `main.pdf` | Compiled manuscript |
| `Quizon_2026_STI_Legazpi_Facebook_engagement.tex` | Distribution copy: the same manuscript without the sentence on the college's permission |
| `Quizon_2026_STI_Legazpi_Facebook_engagement.pdf` | Compiled distribution copy |

The text contains no typed result: every number is a macro from `numbers.tex`, so the paper
follows the results files.

## Building

With [Tectonic](https://tectonic-typesetting.github.io/) 0.17.0 (a single executable that fetches
the LaTeX packages it needs), from this folder:

```
tectonic main.tex
tectonic Quizon_2026_STI_Legazpi_Facebook_engagement.tex
```

Tectonic runs BibTeX and repeats the compilation as needed. Before building after a change to the
results, regenerate the numbers and figures, and afterwards run the paper checks (both from the
project root):

```
venv\Scripts\python src\paper_numbers.py
venv\Scripts\python src\plot_paper.py
venv\Scripts\python src\check_paper.py
```

`src/check_paper.py` verifies that `numbers.tex` and the figures match a fresh run on the results
files, that the text contains no typed decimal or percentage, that every macro, citation and
figure is defined and used, that `CITATION.cff` gives the paper's title, author and affiliation,
that every number in the README's write-up is a paper number, and that both versions of the
paper compile without undefined references or overfull lines. It looks for Tectonic in
`tools/tectonic/` (not in Git) or on the PATH and skips the compilation check if it is missing.

The manuscript also compiles with pdfLaTeX and BibTeX (for example on Overleaf): upload
`main.tex`, `numbers.tex`, `references.bib` and the `figures/` folder.
